#!/usr/bin/env python3
"""
IMU Data Broker - Single connection to IMU device that shares data with multiple algorithms.

This script connects to the x-IMU3 device and writes raw sensor data to a shared file
that multiple algorithm processes can read from simultaneously.
"""

import time
import ximu3
import numpy as np
import threading
import signal
import sys
import os
from datetime import datetime
from collections import deque
import json

# Active x-IMU3 connection object
current_connection = None

# Thread-safe flag for pause/resume control
pause_event = threading.Event()
pause_event.set()  # start in RUNNING state

# Data sharing
raw_data_queue = deque(maxlen=1000)  # Buffer for raw sensor data
data_file_path = None
data_lock = threading.Lock()
shutdown_event = threading.Event()  # Signal for clean shutdown

# Pre-allocated buffer reused in the inertial callback
_row_buf = np.empty(9, dtype=float)  # Fixed size: 9 elements

# ---------------------------------------------------------------------------
# Signal handlers (Ctrl-C to stop, Ctrl-Break / SIGUSR1 to pause/resume)
# ---------------------------------------------------------------------------

def _handle_sigint(signum, frame):
    print("\n[Data Broker] Stopping …")
    shutdown_event.set()  # Signal threads to stop
    
    # Give threads time to stop gracefully
    time.sleep(0.1)
    
    if current_connection is not None:
        try:
            current_connection.close()
        except Exception:
            pass
    
    # Clean up status file
    status_file = "IMU_positions_exp/broker_status.json"
    try:
        if os.path.exists(status_file):
            os.remove(status_file)
    except Exception:
        pass
    
    sys.exit(0)

def _handle_break(signum, frame):
    if pause_event.is_set():
        pause_event.clear()
        print("\n[Data Broker] ❚❚  Paused – send break again to resume")
    else:
        pause_event.set()
        print("[Data Broker] ► Resumed")

def setup_signal_handlers():
    """Setup signal handlers with better macOS compatibility"""
    signal.signal(signal.SIGINT, _handle_sigint)
    signal.signal(signal.SIGTERM, _handle_sigint)  # Handle terminate signal
    
    # Use SIGUSR1 for pause/resume on POSIX systems (including macOS)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, _handle_break)  # Windows Ctrl-Break
    else:
        try:
            signal.signal(signal.SIGUSR1, _handle_break)   # POSIX kill -USR1 <pid>
        except OSError:
            # Skip if SIGUSR1 is not available
            pass

# ---------------------------------------------------------------------------
# Data broker functions
# ---------------------------------------------------------------------------

def write_raw_data_header(file_path):
    """Write header for raw sensor data CSV"""
    header = ['timestamp_us', 'delta_time_s', 'real_time_s', 'gyro_x', 'gyro_y', 'gyro_z', 'acc_x', 'acc_y', 'acc_z']
    with open(file_path, 'w') as f:
        f.write(','.join(header) + '\n')

def append_raw_data(file_path, data_rows):
    """Append raw sensor data to shared CSV file"""
    with open(file_path, 'a') as f:
        for row in data_rows:
            line = ','.join(map(str, row))
            f.write(line + '\n')

def inertial_callback(message):
    """Collect raw sensor data and write to shared file"""
    global raw_data_queue, data_file_path, first_msg_flag, prev_time
    
    try:
        # Fast exit if recording is paused or shutting down
        if not pause_event.is_set() or shutdown_event.is_set():
            return

        # Create a new row array for thread safety (don't reuse buffer)
        row = np.empty(9, dtype=float)
        row[0] = message.timestamp  # microseconds
        row[2] = message.timestamp * 1e-6  # real time [s]
        row[3] = message.gyroscope_x
        row[4] = message.gyroscope_y
        row[5] = message.gyroscope_z
        row[6] = message.accelerometer_x
        row[7] = message.accelerometer_y
        row[8] = message.accelerometer_z

        if first_msg_flag:
            row[1] = 0.0  # delta_time
            first_msg_flag = False
            prev_time = row[2]
        else:
            row[1] = row[2] - prev_time  # delta_time
            prev_time = row[2]

        # Add to queue for batch writing (use timeout to prevent blocking)
        try:
            with data_lock:
                if not shutdown_event.is_set():
                    raw_data_queue.append(row.copy())
        except Exception:
            # If we can't write, just skip this sample
            pass
            
    except Exception as e:
        if not shutdown_event.is_set():
            print(f"[Data Broker] Callback error: {e}")

def data_writer_thread():
    """Background thread that writes buffered data to file"""
    global raw_data_queue, data_file_path
    
    try:
        while not shutdown_event.is_set():
            time.sleep(0.1)  # Write every 100ms
            
            if shutdown_event.is_set():
                break
                
            if not raw_data_queue:
                continue
                
            # Get all buffered data
            try:
                with data_lock:
                    if not raw_data_queue:
                        continue
                    data_to_write = list(raw_data_queue)
                    raw_data_queue.clear()
            except Exception:
                continue
            
            if data_to_write and data_file_path:
                try:
                    append_raw_data(data_file_path, data_to_write)
                except Exception as e:
                    if not shutdown_event.is_set():
                        print(f"[Data Broker] Error writing data: {e}")
                        
        # Final flush on shutdown
        try:
            with data_lock:
                if raw_data_queue and data_file_path:
                    data_to_write = list(raw_data_queue)
                    raw_data_queue.clear()
                    append_raw_data(data_file_path, data_to_write)
        except Exception:
            pass
            
    except Exception as e:
        if not shutdown_event.is_set():
            print(f"[Data Broker] Writer thread error: {e}")
    
    print("[Data Broker] Writer thread stopped")

# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------

def error_callback(message):
    """Handle runtime device errors."""
    print(f"[Data Broker] Device error: {getattr(message, 'string', '')}. Switching to Bluetooth fallback…")
    switch_to_bluetooth()

def switch_to_bluetooth():
    """Close the current connection (if any) and reopen via Bluetooth."""
    global current_connection

    # Gracefully close current connection if it's still open
    try:
        if current_connection is not None:
            current_connection.close()
    except Exception as exc:
        print(f"[Data Broker] While closing USB connection: {exc}")

    # Look for Bluetooth devices
    devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_BLUETOOTH)

    if not devices:
        print("[Data Broker] No Bluetooth devices available – unable to fallback.")
        return

    device = devices[0]
    print(f"[Data Broker] Connecting to Bluetooth device {device.device_name} {device.serial_number} …")
    run(device.connection_info)

def run(connection_info):
    """Open a connection (USB or Bluetooth) and register callbacks."""
    global current_connection

    current_connection = ximu3.Connection(connection_info)

    # Register data & error callbacks
    current_connection.add_inertial_callback(inertial_callback)
    current_connection.add_error_callback(error_callback)

    if current_connection.open() != ximu3.RESULT_OK:
        raise Exception(f"[Data Broker] Unable to open {connection_info.to_string()}")

def start_recording():
    """Auto-discover an x-IMU3 device and start streaming."""
    print("[Data Broker] Searching for devices …")

    devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_USB)
    if devices:
        dev = devices[0]
        print(f"[Data Broker] USB device found: {dev.device_name} {dev.serial_number}")
        run(dev.connection_info)
        return

    bt_devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_BLUETOOTH)
    if bt_devices:
        dev = bt_devices[0]
        print(f"[Data Broker] Bluetooth device found: {dev.device_name} {dev.serial_number}")
        run(dev.connection_info)
        return

    print("[Data Broker] No x-IMU3 devices found.")

if __name__ == '__main__':
    # Setup signal handlers first
    setup_signal_handlers()
    
    # Initialize global variables
    first_msg_flag = True
    prev_time = 0.0
    status_file = None
    writer_thread = None
    
    try:
        # Ensure output directory exists
        import pathlib
        output_dir = pathlib.Path("IMU_positions_exp")
        try:
            output_dir.mkdir(exist_ok=True)
            print(f"[Data Broker] Output directory: {output_dir.resolve()}")
        except Exception as e:
            print(f"[Data Broker] ERROR creating output directory: {e}")
            # Fallback to current directory
            output_dir = pathlib.Path(".")
            print(f"[Data Broker] Using current directory as fallback: {output_dir.resolve()}")
        
        # Create raw data file with proper path handling
        timestamp = datetime.now().strftime("%d_%m_%Y-%H_%M_%S")
        data_file_path = output_dir / f"raw_imu_data_{timestamp}.csv"
        write_raw_data_header(str(data_file_path))
        
        # Create status file to indicate broker is running
        status_file = output_dir / "broker_status.json"
        status_data = {
            "running": True,
            "data_file": str(data_file_path),
            "timestamp": timestamp,
            "pid": os.getpid()
        }
        
        with open(str(status_file), 'w') as f:
            json.dump(status_data, f)
        
        print(f"[Data Broker] Raw data will be saved to: {data_file_path}")
        print(f"[Data Broker] Status file: {status_file}")
        
        # Convert to string for global use
        data_file_path = str(data_file_path)
        status_file = str(status_file)
        
        # Start background data writer thread
        writer_thread = threading.Thread(target=data_writer_thread, daemon=False)
        writer_thread.start()
        
        # Give thread time to start
        time.sleep(0.1)
        
        start_recording()
        print("[Data Broker] Recording … press Ctrl-C to stop (pause with Break/USR1)")
        
        # Keep main thread alive with periodic checks
        while not shutdown_event.is_set():
            try:
                shutdown_event.wait(timeout=1.0)
            except KeyboardInterrupt:
                break
        
    except Exception as e:
        print(f"[Data Broker] Main error: {e}")
        shutdown_event.set()
        
    finally:
        print("[Data Broker] Cleaning up...")
        shutdown_event.set()
        
        # Close connection
        if current_connection is not None:
            try:
                current_connection.close()
            except Exception:
                pass
        
        # Wait for writer thread to finish
        if writer_thread and writer_thread.is_alive():
            writer_thread.join(timeout=2.0)
        
        # Clean up status file
        try:
            if status_file and os.path.exists(status_file):
                os.remove(status_file)
                print(f"[Data Broker] Cleaned up status file: {status_file}")
        except Exception as e:
            print(f"[Data Broker] Error cleaning up status file: {e}")
                
        print("[Data Broker] Stopped")