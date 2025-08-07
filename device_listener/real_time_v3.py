import copy
import time
import ximu3
import numpy
from collections import deque
import imufusion
from datetime import datetime
import signal, sys, threading
import os

from scipy.interpolate import interp1d

# Active x-IMU3 connection object – can switch from USB to Bluetooth at runtime
current_connection = None

# Global variable for offline processing output path override
OFFLINE_OUTPUT_PATH = None

# ---------------------------------------------------------------------------
# Configuration constants (tweak for your application)
# ---------------------------------------------------------------------------
# Thread-safe flag for pause/resume control
pause_event = threading.Event()
pause_event.set()  # start in RUNNING state
DEBUG = False  # master switch for verbose logging
G = 9.80665  # gravity [m/s^2]
MOTION_THRESHOLD_SQ = 2.5 * 2.5  # 2.5 m/s^2 magnitude squared
MOTION_STOP_SQ = 1.0  # (1.0 m/s²)² – declare rest (from real_time_new_alg)
STOP_GRACE_SAMPLES = 80  # samples below stop threshold before rest (from real_time_new_alg)
OUTPUT_FREQ_HZ = 5  # position output frequency
first_rest_counter = 0


# Pre-allocated buffer reused in the inertial callback

# ---------------------------------------------------------------------------
# Signal handlers (Ctrl-C to stop, Ctrl-Break / SIGUSR1 to pause/resume)
# ---------------------------------------------------------------------------

def _handle_sigint(signum, frame):
    print("\n[Ctrl-C] Stopping …")
    if current_connection is not None:
        try:
            current_connection.close()
        except Exception:
            pass
    sys.exit(0)


def _handle_break(signum, frame):
    if pause_event.is_set():
        pause_event.clear()
        print("\n[Break] ❚❚  Paused – send break again to resume")
    else:
        pause_event.set()
        print("[Break] ► Resumed")


# Map signals
signal.signal(signal.SIGINT, _handle_sigint)
if hasattr(signal, "SIGBREAK"):
    signal.signal(signal.SIGBREAK, _handle_break)  # Windows Ctrl-Break
else:
    signal.signal(signal.SIGUSR1, _handle_break)  # POSIX kill -USR1 <pid>

_row_buf = numpy.empty(8, dtype=float)


def write_headline_to_csv(file_path, data):
    with open(file_path, 'w') as file:
        line = ','.join(map(str, data))
        file.write(line + '\n')
        file.close()


def append_to_csv(file_path, newdata):
    with open(file_path, 'a') as file:
        for row in newdata:
            line = ','.join(map(str, row))
            file.write(line + '\n')
        file.close()


def calc_position(data):
    """Double-integrate linear acceleration segment → position (vectorised)"""
    global position_queue, prev_position
    velocity = numpy.zeros((len(data), 3))
    delta_time = data[:, 0]
    real_time = data[:, 1]
    acc = data[:, [2, 3, 4]]
    for index in range(len(data)):
        velocity[index] = velocity[index - 1] + delta_time[index] * acc[index]
    velocity_drift = numpy.zeros((len(data), 3))
    t = [real_time[0], real_time[-1]]
    x = [velocity[0, 0], velocity[-1, 0]]
    y = [velocity[0, 1], velocity[-1, 1]]
    z = [velocity[0, 2], velocity[-1, 2]]

    t_new = real_time[0::]
    velocity_drift[0::, 0] = interp1d(t, x)(t_new)
    velocity_drift[0::, 1] = interp1d(t, y)(t_new)
    velocity_drift[0::, 2] = interp1d(t, z)(t_new)

    velocity = velocity - velocity_drift

    # Calculate position
    position = numpy.zeros((len(data), 3))
    position[-1] = copy.deepcopy(prev_position)
    for index in range(len(data)):
        position[index] = position[index - 1] + delta_time[index] * velocity[index]
    position_data = numpy.column_stack((real_time, position))
    # print(position_data)
    # for i in range(0, len(data)):
    for i in range(0, len(data), 80):  # we take 5 samples per sec
        position_queue.append(position_data[i])
    if DEBUG:
        print(position_data[-1])
    xy_dis = numpy.sqrt((position[-1, 0] - position[0, 0]) ** 2 + (position[-1, 1] - position[0, 1]) ** 2)
    prev_position = copy.deepcopy(position[-1])
    if DEBUG:
        print(f"The step xy distance is" + str(xy_dis))


def inertial_callback(message):
    # Fast exit if recording is paused
    if not pause_event.is_set():
        return
    global rest_queue, main_queue, first_msg_flag, is_moving_flag, prev_time, ahrs, offset, acceleration, counter, first_rest_counter

    # Reuse pre-allocated buffer to avoid per-call allocations
    row = _row_buf
    row[1] = message.timestamp * 1e-6  # real time [s]
    row[2] = message.gyroscope_x
    row[3] = message.gyroscope_y
    row[4] = message.gyroscope_z
    row[5] = message.accelerometer_x
    row[6] = message.accelerometer_y
    row[7] = message.accelerometer_z
    gyro = row[2:5]
    acc = row[5:8]
    if first_msg_flag:
        row[0] = 0.0
        first_msg_flag = False
        prev_time = row[1]
    else:
        row[0] = row[1] - prev_time
        prev_time = row[1]
    gyro = offset.update(gyro)
    ahrs.update_no_magnetometer(gyro, acc, row[0])
    acceleration = G * ahrs.earth_acceleration  # convert g to m/s/s

    # new_row contains delta_time,real_time,acceleration(x,y,z)
    sub_row = row[0:2]
    new_row = numpy.hstack((sub_row, acceleration))
    
    if is_moving_flag:
        if DEBUG:
            print("is moving")
        acc_mag_sq = acceleration.dot(acceleration)
        # Enhanced motion detection from v2 (gyro check) + stop logic from new_alg
        if acc_mag_sq > MOTION_THRESHOLD_SQ or abs(gyro[1]) > 40:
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
        # Keep the first_rest_counter logic from v2
        if first_rest_counter < 400:
            first_rest_counter = first_rest_counter + 1
        
        acc_mag_sq = acceleration.dot(acceleration)
        # Use rest_queue logic from new_alg for better transition handling
        if acc_mag_sq < MOTION_STOP_SQ:
            rest_queue.append(new_row)
        elif first_rest_counter >= 400:  # Only start moving after initial rest period
            main_queue.extend(rest_queue)
            main_queue.append(new_row)
            rest_queue.clear()
            is_moving_flag = True


def quaternion_callback(message):
    global position_queue
    global file_path
    if position_queue:
        positions_data = numpy.vstack(position_queue)
        append_to_csv(file_path, positions_data)
        position_queue.clear()


# --- Connection management helpers ---------------------------------------

def error_callback(message):
    """Handle runtime device errors.

    When the USB connection reports an error (e.g. unplugged) we attempt
    to fall back to a Bluetooth link so that streaming can continue
    without restarting the script.
    """
    print(f"Device error received: {getattr(message, 'string', '')}. Switching to Bluetooth fallback…")
    switch_to_bluetooth()


def switch_to_bluetooth():
    """Close the current connection (if any) and reopen via Bluetooth."""
    global current_connection

    # Gracefully close current connection if it's still open
    try:
        if current_connection is not None:
            current_connection.close()
    except Exception as exc:
        print(f"While closing USB connection: {exc}")

    # Look for Bluetooth devices
    devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_BLUETOOTH)

    if not devices:
        print("No Bluetooth devices available – unable to fallback.")
        return

    device = devices[0]
    print(f"Connecting to Bluetooth device {device.device_name} {device.serial_number} …")
    run(device.connection_info)


def run(connection_info):
    """Open a connection (USB or Bluetooth) and register callbacks."""
    global current_connection

    current_connection = ximu3.Connection(connection_info)

    # Register data & error callbacks – always enabled, no interactive prompt
    current_connection.add_inertial_callback(inertial_callback)
    current_connection.add_quaternion_callback(quaternion_callback)
    current_connection.add_error_callback(error_callback)

    if current_connection.open() != ximu3.RESULT_OK:
        raise Exception(f"Unable to open {connection_info.to_string()}")


def start_recording():
    """Auto-discover an x-IMU3 device (USB preferred, fallback Bluetooth) and start streaming."""
    print("Searching for devices …")

    devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_USB)
    if devices:
        dev = devices[0]
        print(f"USB device found: {dev.device_name} {dev.serial_number}")
        run(dev.connection_info)
        return

    bt_devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_BLUETOOTH)
    if bt_devices:
        dev = bt_devices[0]
        print(f"Bluetooth device found: {dev.device_name} {dev.serial_number}")
        run(dev.connection_info)
        return

    print("No x-IMU3 devices found.")


if __name__ == '__main__':
    sample_rate = 400
    DECIMATE_STEP = int(sample_rate / OUTPUT_FREQ_HZ)
    rest_queue = deque(maxlen=120)  # Added rest_queue from new_alg
    main_queue = deque(maxlen=2000)
    first_msg_flag = True
    prev_time = 0.0
    is_moving_flag = False
    counter = 0
    position_queue = deque(maxlen=400)
    prev_position = numpy.zeros(3)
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
    # create file for positions with proper path handling
    import pathlib

    output_dir = pathlib.Path("IMU_positions_exp")
    try:
        output_dir.mkdir(exist_ok=True)
    except Exception as e:
        print(f"Warning: Could not create {output_dir}: {e}")
        output_dir = pathlib.Path(".")  # Fallback to current directory

    # Check for offline processing output path override
    if OFFLINE_OUTPUT_PATH is not None:
        file_path = OFFLINE_OUTPUT_PATH
    else:
        timestamp = datetime.now().strftime("%d_%m_%Y-%H_%M_%S")
        tag = os.getenv("LOG_TAG", "")
        prefix = f"{tag}_" if tag else ""
        file_path = str(output_dir / f"{prefix}IMU_positions_{timestamp}.csv")
    write_headline_to_csv(file_path, ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])

    start_recording()

    print("Recording … press Ctrl-C to stop (pause with Break/USR1)")
    # Keep main thread alive indefinitely; signal handlers handle exit
    threading.Event().wait()