#!/usr/bin/env python3
"""
Real-time IMU new algorithm (shared data source version)
Reads raw sensor data from the data broker instead of connecting directly to IMU.
"""

import time
import numpy
from collections import deque
import imufusion
from datetime import datetime
import signal, sys, threading
import os
import json

# Thread-safe flag for pause/resume control
pause_event = threading.Event()
pause_event.set()  # start in RUNNING state

# Configuration constants
DEBUG = False
G = 9.80665  # gravity [m/s^2]
MOTION_START_SQ = 6.25  # (2.5 m/s²)² – start moving
MOTION_STOP_SQ = 1.0   # (1.0 m/s²)² – declare rest
STOP_GRACE_SAMPLES = 80  # samples below stop threshold before rest
OUTPUT_FREQ_HZ = 5  # position output frequency

# Data processing variables
rest_queue = deque(maxlen=120)
main_queue = deque(maxlen=2000)
position_queue = deque(maxlen=400)
prev_position = numpy.zeros(3)
first_msg_flag = True
prev_time = 0.0
is_moving_flag = False
counter = 0

# ---------------------------------------------------------------------------
# Signal handlers (Ctrl-C to stop, Ctrl-Break / SIGUSR1 to pause/resume)
# ---------------------------------------------------------------------------

def _handle_sigint(signum, frame):
    print("\n[Real-time New] Stopping …")
    sys.exit(0)

def _handle_break(signum, frame):
    if pause_event.is_set():
        pause_event.clear()
        print("\n[Real-time New] ❚❚  Paused – send break again to resume")
    else:
        pause_event.set()
        print("[Real-time New] ► Resumed")

# Map signals with better macOS compatibility
signal.signal(signal.SIGINT, _handle_sigint)
signal.signal(signal.SIGTERM, _handle_sigint)  # Handle terminate signal

if hasattr(signal, "SIGBREAK"):
    signal.signal(signal.SIGBREAK, _handle_break)  # Windows Ctrl-Break
else:
    try:
        signal.signal(signal.SIGUSR1, _handle_break)   # POSIX kill -USR1 <pid>
    except OSError:
        # Skip if SIGUSR1 is not available
        pass

# ---------------------------------------------------------------------------
# CSV utilities
# ---------------------------------------------------------------------------

def write_headline_to_csv(file_path, data):
    with open(file_path, 'w') as file:
        line = ','.join(map(str, data))
        file.write(line + '\n')

def append_to_csv(file_path, newdata):
    with open(file_path, 'a') as file:
        for row in newdata:
            line = ','.join(map(str, row))
            file.write(line + '\n')

# ---------------------------------------------------------------------------
# Algorithm functions
# ---------------------------------------------------------------------------

def calc_position(data):
    """Double-integrate linear acceleration segment → position (vectorised)"""
    global position_queue, prev_position, DECIMATE_STEP

    if data.size == 0:
        return

    delta_t = data[:, 0]
    real_time = data[:, 1]
    acc = data[:, 2:5]

    # -------- Velocity (Euler integration) ---------------------------------
    velocity = numpy.cumsum(delta_t[:, None] * acc, axis=0)

    # Linear drift removal (no SciPy, fully vectorised)
    alpha = (real_time - real_time[0]) / (real_time[-1] - real_time[0])
    velocity -= velocity[0] + alpha[:, None] * (velocity[-1] - velocity[0])

    # -------- Position -----------------------------------------------------
    position = prev_position + numpy.cumsum(delta_t[:, None] * velocity, axis=0)
    prev_position[:] = position[-1]

    # -------- Enqueue down-sampled data ------------------------------------
    position_data = numpy.column_stack((real_time, position))
    position_queue.extend(position_data[::DECIMATE_STEP])

    if DEBUG:
        print(position_data[-1])

def process_sensor_data(row):
    """Process a single row of sensor data"""
    global rest_queue, main_queue, first_msg_flag, is_moving_flag, prev_time, ahrs, offset, acceleration, counter
    
    # Fast exit if recording is paused
    if not pause_event.is_set():
        return

    # Parse the row: [timestamp_us, delta_time_s, real_time_s, gyro_x, gyro_y, gyro_z, acc_x, acc_y, acc_z]
    delta_time = row[1]
    real_time = row[2]
    gyro = numpy.array([row[3], row[4], row[5]])
    acc = numpy.array([row[6], row[7], row[8]])

    # Update AHRS
    gyro = offset.update(gyro)
    ahrs.update_no_magnetometer(gyro, acc, delta_time)
    acceleration = G * ahrs.earth_acceleration  # convert g to m/s/s

    # new_row contains delta_time, real_time, acceleration(x,y,z)
    new_row = numpy.array([delta_time, real_time, acceleration[0], acceleration[1], acceleration[2]])
    
    if is_moving_flag:
        if DEBUG:
            print("is moving")
        acc_mag_sq = acceleration.dot(acceleration)
        if acc_mag_sq > MOTION_START_SQ:
            main_queue.append(new_row)
            counter = 0
        elif acc_mag_sq < MOTION_STOP_SQ and counter < STOP_GRACE_SAMPLES:
            main_queue.append(new_row)
            counter += 1
        else:
            step_data = numpy.vstack(main_queue)
            main_queue.clear()
            calc_position(step_data)
            rest_queue.append(new_row)
            is_moving_flag = False
    else:
        if DEBUG:
            print("in rest")
        acc_mag_sq = acceleration.dot(acceleration)
        if acc_mag_sq < MOTION_STOP_SQ:
            rest_queue.append(new_row)
        else:
            main_queue.extend(rest_queue)
            main_queue.append(new_row)
            rest_queue.clear()
            is_moving_flag = True

def save_positions():
    """Save accumulated positions to CSV"""
    global position_queue, file_path
    if position_queue:
        positions_data = numpy.vstack(position_queue)
        append_to_csv(file_path, positions_data)
        position_queue.clear()

# ---------------------------------------------------------------------------
# Data reading from broker
# ---------------------------------------------------------------------------

def get_broker_data_file():
    """Get the current data file from broker status"""
    import pathlib
    # Try multiple possible locations for the status file
    possible_paths = [
        pathlib.Path("IMU_positions_exp") / "broker_status.json",
        pathlib.Path("broker_status.json"),  # Fallback to current directory
    ]
    
    for status_file in possible_paths:
        try:
            with open(str(status_file), 'r') as f:
                status = json.load(f)
                data_file = status.get('data_file')
                if data_file and os.path.exists(data_file):
                    return data_file
        except (FileNotFoundError, json.JSONDecodeError):
            continue
    
    return None

def read_shared_data():
    """Read and process data from the shared broker file"""
    data_file = get_broker_data_file()
    if not data_file or not os.path.exists(data_file):
        print("[Real-time New] Waiting for data broker...")
        return

    # Track file position to read only new data
    if not hasattr(read_shared_data, 'file_pos'):
        read_shared_data.file_pos = 0
        read_shared_data.header_read = False

    try:
        with open(data_file, 'r') as f:
            # Skip header on first read
            if not read_shared_data.header_read:
                f.readline()  # Skip header
                read_shared_data.file_pos = f.tell()
                read_shared_data.header_read = True
            
            f.seek(read_shared_data.file_pos)
            new_lines = f.readlines()
            read_shared_data.file_pos = f.tell()

        # Process new data
        for line in new_lines:
            line = line.strip()
            if line:
                try:
                    row = [float(x) for x in line.split(',')]
                    process_sensor_data(row)
                except ValueError:
                    continue  # Skip malformed lines

    except (FileNotFoundError, PermissionError):
        pass

def data_processing_loop():
    """Main loop that reads from broker and processes data"""
    save_counter = 0
    
    try:
        while pause_event.is_set():
            try:
                read_shared_data()
                
                # Save positions periodically (every ~1 second)
                save_counter += 1
                if save_counter >= 10:  # 10 * 0.1s = 1s
                    save_positions()
                    save_counter = 0
                
                time.sleep(0.1)  # Check for new data every 100ms
                
            except Exception as e:
                print(f"[Real-time New] Loop error: {e}")
                time.sleep(0.5)  # Wait a bit before retrying
                
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"[Real-time New] Fatal error: {e}")
    finally:
        # Save any remaining positions before exit
        save_positions()

if __name__ == '__main__':
    sample_rate = 400
    DECIMATE_STEP = int(sample_rate / OUTPUT_FREQ_HZ)
    
    # Instantiate AHRS algorithms
    offset = imufusion.Offset(sample_rate)
    ahrs = imufusion.Ahrs()

    ahrs.settings = imufusion.Settings(imufusion.CONVENTION_NWU,
                                       0.5,  # gain
                                       2000,  # gyroscope range
                                       10,  # acceleration rejection
                                       0,  # magnetic rejection
                                       5 * sample_rate)  # rejection timeout = 5 seconds

    acceleration = numpy.empty((1, 3))
    
    # Create output file for positions with proper path handling
    import pathlib
    output_dir = pathlib.Path("IMU_positions_exp")
    try:
        output_dir.mkdir(exist_ok=True)
    except Exception as e:
        print(f"[Real-time New] Warning: Could not create {output_dir}: {e}")
        output_dir = pathlib.Path(".")  # Fallback to current directory
    
    timestamp = datetime.now().strftime("%d_%m_%Y-%H_%M_%S")
    tag = os.getenv("LOG_TAG", "real_time_new_alg")
    prefix = f"{tag}_" if tag else "real_time_new_alg_"
    file_path = output_dir / f"{prefix}IMU_positions_{timestamp}.csv"
    
    write_headline_to_csv(str(file_path), ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])
    
    # Convert to string for global use
    file_path = str(file_path)

    print(f"[Real-time New] Output file: {file_path}")
    print("[Real-time New] Processing shared IMU data … press Ctrl-C to stop")

    try:
        data_processing_loop()
    except KeyboardInterrupt:
        # Save any remaining positions before exit
        save_positions()
        print("\n[Real-time New] Stopped")