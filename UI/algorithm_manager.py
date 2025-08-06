"""Algorithm management and business logic - separated from UI"""

import os
import pathlib
import threading
import time
from collections import deque
from datetime import datetime
from typing import Dict, Any, Optional, List
import numpy as np
import pandas as pd
import ximu3
import imufusion


class BaseAlgorithm:
    """Base class for IMU algorithms"""

    def __init__(self, name: str):
        self.name = name
        self.running = False
        self.connection = None

        # Configuration (must be set before reset_state)
        self.G = 9.80665
        self.DEBUG = False
        self.OUTPUT_FREQ_HZ = 5
        self.sample_rate = 400
        self.DECIMATE_STEP = int(self.sample_rate / self.OUTPUT_FREQ_HZ)

        # Data storage
        self.position_data = deque(maxlen=1000)  # Recent positions for live plotting
        self.csv_data = []  # All positions for CSV export

        # File output
        self.csv_file_path = None

        # Algorithm state (must be called after sample_rate is set)
        self.reset_state()

    def reset_state(self):
        """Reset algorithm internal state"""
        self.first_msg_flag = True
        self.prev_time = 0.0
        self.is_moving_flag = False
        self.counter = 0
        self.prev_position = np.zeros(3)

        # Clear data
        self.position_data.clear()
        self.csv_data.clear()

        # Initialize AHRS
        self.offset = imufusion.Offset(self.sample_rate)
        self.ahrs = imufusion.Ahrs()
        self.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.sample_rate  # rejection timeout = 5 seconds
        )

        # Pre-allocated buffer
        self._row_buf = np.empty(8, dtype=float)

    def setup_csv_output(self):
        """Setup CSV file for output"""
        output_dir = pathlib.Path("IMU_positions_exp")
        output_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%d_%m_%Y-%H_%M_%S")
        self.csv_file_path = output_dir / f"{self.name}_IMU_positions_{timestamp}.csv"

        # Write header
        with open(self.csv_file_path, 'w') as f:
            f.write("Time from start[s],X[m],Y[m],Z[m]\n")

    def start(self):
        """Start the algorithm"""
        if self.running:
            return False

        print(f"[{self.name}] Starting algorithm...")

        # Reset state
        self.reset_state()

        # Setup CSV output
        self.setup_csv_output()

        # Connect to IMU
        if not self.connect_imu():
            return False

        self.running = True
        print(f"[{self.name}] Algorithm started successfully")
        return True

    def stop(self):
        """Stop the algorithm"""
        if not self.running:
            return

        print(f"[{self.name}] Stopping algorithm...")
        self.running = False

        # Close IMU connection
        if self.connection:
            try:
                self.connection.close()
                self.connection = None
            except Exception as e:
                print(f"[{self.name}] Error closing connection: {e}")

        # Save any remaining data to CSV
        self.flush_csv()
        print(f"[{self.name}] Algorithm stopped")

    def connect_imu(self):
        """Connect to X-IMU3 device"""
        print(f"[{self.name}] Searching for devices...")

        # Try USB first
        devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_USB)
        if devices:
            dev = devices[0]
            print(f"[{self.name}] USB device found: {dev.device_name} {dev.serial_number}")
            self.connection = ximu3.Connection(dev.connection_info)
        else:
            # Try Bluetooth
            bt_devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_BLUETOOTH)
            if bt_devices:
                dev = bt_devices[0]
                print(f"[{self.name}] Bluetooth device found: {dev.device_name} {dev.serial_number}")
                self.connection = ximu3.Connection(dev.connection_info)
            else:
                print(f"[{self.name}] No X-IMU3 devices found")
                return False

        # Register callbacks
        self.connection.add_inertial_callback(self.inertial_callback)
        self.connection.add_quaternion_callback(self.quaternion_callback)

        # Open connection
        if self.connection.open() != ximu3.RESULT_OK:
            print(f"[{self.name}] Unable to open connection")
            return False

        return True

    def get_recent_data(self) -> Optional[pd.DataFrame]:
        """Get recent position data for plotting"""
        if not self.position_data:
            return None

        data_list = list(self.position_data)
        if not data_list:
            return None

        df = pd.DataFrame(data_list, columns=["Time from start[s]", "X[m]", "Y[m]", "Z[m]"])
        return df

    def flush_csv(self):
        """Write any pending data to CSV"""
        if not self.csv_data or not self.csv_file_path:
            return

        with open(self.csv_file_path, 'a') as f:
            for row in self.csv_data:
                line = ','.join(map(str, row))
                f.write(line + '\n')

        self.csv_data.clear()

    def calc_position(self, data):
        """Override in subclasses"""
        raise NotImplementedError

    def inertial_callback(self, message):
        """Override in subclasses"""
        raise NotImplementedError

    def quaternion_callback(self, message):
        """Flush data to CSV periodically"""
        if self.csv_data:
            self.flush_csv()


class RealTimeAlgorithm(BaseAlgorithm):
    """Original real-time algorithm"""

    def __init__(self):
        super().__init__("real_time")
        self.MOTION_THRESHOLD_SQ = 9.0  # 3 m/s^2 magnitude squared
        self.queue40 = deque(maxlen=40)
        self.main_queue = deque(maxlen=2000)

    def reset_state(self):
        super().reset_state()
        self.queue40 = deque(maxlen=40)
        self.main_queue = deque(maxlen=2000)

    def calc_position(self, data):
        """Double-integrate linear acceleration segment → position (vectorised)"""
        if data.size == 0:
            return

        delta_t = data[:, 0]
        real_time = data[:, 1]
        acc = data[:, 2:5]

        # Velocity (Euler integration)
        velocity = np.cumsum(delta_t[:, None] * acc, axis=0)

        # Linear drift removal
        alpha = (real_time - real_time[0]) / (real_time[-1] - real_time[0])
        velocity -= velocity[0] + alpha[:, None] * (velocity[-1] - velocity[0])

        # Position
        position = self.prev_position + np.cumsum(delta_t[:, None] * velocity, axis=0)
        self.prev_position[:] = position[-1]

        # Enqueue down-sampled data
        position_data = np.column_stack((real_time, position))
        decimated_data = position_data[::self.DECIMATE_STEP]

        # Add to both live data and CSV data
        for row in decimated_data:
            self.position_data.append(row)
            self.csv_data.append(row)

        if self.DEBUG:
            print(position_data[-1])

    def inertial_callback(self, message):
        if not self.running:
            return

        # Reuse pre-allocated buffer
        row = self._row_buf
        row[1] = message.timestamp * 1e-6  # real time [s]
        row[2] = message.gyroscope_x
        row[3] = message.gyroscope_y
        row[4] = message.gyroscope_z
        row[5] = message.accelerometer_x
        row[6] = message.accelerometer_y
        row[7] = message.accelerometer_z
        gyro = row[2:5]
        acc = row[5:8]

        if self.first_msg_flag:
            row[0] = 0.0
            self.first_msg_flag = False
            self.prev_time = row[1]
        else:
            row[0] = row[1] - self.prev_time
            self.prev_time = row[1]

        gyro = self.offset.update(gyro)
        self.ahrs.update_no_magnetometer(gyro, acc, row[0])
        acceleration = self.G * self.ahrs.earth_acceleration

        # new_row contains delta_time,real_time,acceleration(x,y,z)
        sub_row = row[0:2]
        new_row = np.hstack((sub_row, acceleration))

        if self.is_moving_flag:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq > self.MOTION_THRESHOLD_SQ:
                self.main_queue.append(new_row)
                self.counter = 0
            elif self.counter < 40:
                self.main_queue.append(new_row)
                self.counter = self.counter + 1
            else:
                step_data = np.vstack(self.main_queue)
                self.main_queue.clear()
                self.calc_position(step_data)
                self.queue40.append(new_row)
                self.is_moving_flag = False
        else:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq < self.MOTION_THRESHOLD_SQ:
                self.queue40.append(new_row)
            else:
                self.main_queue.extend(self.queue40)
                self.main_queue.append(new_row)
                self.queue40.clear()
                self.is_moving_flag = True


class RealTimeNewAlgorithm(BaseAlgorithm):
    """Enhanced real-time algorithm with improved motion detection"""

    def __init__(self):
        super().__init__("real_time_new_alg")
        self.MOTION_START_SQ = 6.25  # (2.5 m/s²)² – start moving
        self.MOTION_STOP_SQ = 1.0   # (1.0 m/s²)² – declare rest
        self.STOP_GRACE_SAMPLES = 80  # samples below stop threshold before rest
        self.rest_queue = deque(maxlen=120)
        self.main_queue = deque(maxlen=2000)

    def reset_state(self):
        super().reset_state()
        self.rest_queue = deque(maxlen=120)
        self.main_queue = deque(maxlen=2000)

    def calc_position(self, data):
        """Double-integrate linear acceleration segment → position (vectorised)"""
        if data.size == 0:
            return

        delta_t = data[:, 0]
        real_time = data[:, 1]
        acc = data[:, 2:5]

        # Velocity (Euler integration)
        velocity = np.cumsum(delta_t[:, None] * acc, axis=0)

        # Linear drift removal
        alpha = (real_time - real_time[0]) / (real_time[-1] - real_time[0])
        velocity -= velocity[0] + alpha[:, None] * (velocity[-1] - velocity[0])

        # Position
        position = self.prev_position + np.cumsum(delta_t[:, None] * velocity, axis=0)
        self.prev_position[:] = position[-1]

        # Enqueue down-sampled data
        position_data = np.column_stack((real_time, position))
        decimated_data = position_data[::self.DECIMATE_STEP]

        # Add to both live data and CSV data
        for row in decimated_data:
            self.position_data.append(row)
            self.csv_data.append(row)

        if self.DEBUG:
            print(position_data[-1])

    def inertial_callback(self, message):
        if not self.running:
            return

        # Reuse pre-allocated buffer
        row = self._row_buf
        row[1] = message.timestamp * 1e-6  # real time [s]
        row[2] = message.gyroscope_x
        row[3] = message.gyroscope_y
        row[4] = message.gyroscope_z
        row[5] = message.accelerometer_x
        row[6] = message.accelerometer_y
        row[7] = message.accelerometer_z
        gyro = row[2:5]
        acc = row[5:8]

        if self.first_msg_flag:
            row[0] = 0.0
            self.first_msg_flag = False
            self.prev_time = row[1]
        else:
            row[0] = row[1] - self.prev_time
            self.prev_time = row[1]

        gyro = self.offset.update(gyro)
        self.ahrs.update_no_magnetometer(gyro, acc, row[0])
        acceleration = self.G * self.ahrs.earth_acceleration

        # new_row contains delta_time,real_time,acceleration(x,y,z)
        sub_row = row[0:2]
        new_row = np.hstack((sub_row, acceleration))

        if self.is_moving_flag:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq > self.MOTION_START_SQ:
                self.main_queue.append(new_row)
                self.counter = 0
            elif acc_mag_sq < self.MOTION_STOP_SQ and self.counter < self.STOP_GRACE_SAMPLES:
                self.main_queue.append(new_row)
                self.counter += 1
            else:
                step_data = np.vstack(self.main_queue)
                self.main_queue.clear()
                self.calc_position(step_data)
                self.rest_queue.append(new_row)
                self.is_moving_flag = False
        else:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq < self.MOTION_STOP_SQ:
                self.rest_queue.append(new_row)
            else:
                self.main_queue.extend(self.rest_queue)
                self.main_queue.append(new_row)
                self.rest_queue.clear()
                self.is_moving_flag = True


class AlgorithmManager:
    """Manages algorithm instances"""

    def __init__(self):
        self.algorithms = {
            "real_time": RealTimeAlgorithm(),
            "real_time_new_alg": RealTimeNewAlgorithm()
        }
        self.current_algorithm = None
        # Compass calibration
        self.north_calibration_offset = 0.0  # Degrees offset from movement direction to true north
        self.is_calibrated = False
        self.current_arrow_heading = None  # Current arrow direction for compass sync

    def get_available_algorithms(self):
        """Get list of available algorithms"""
        return list(self.algorithms.keys())

    def start_algorithm(self, name: str) -> bool:
        """Start an algorithm"""
        if self.current_algorithm:
            self.stop_current()

        if name not in self.algorithms:
            return False

        algorithm = self.algorithms[name]
        if algorithm.start():
            self.current_algorithm = algorithm
            return True
        return False

    def stop_current(self):
        """Stop current algorithm"""
        if self.current_algorithm:
            self.current_algorithm.stop()
            self.current_algorithm = None

    def get_current_data(self) -> Optional[pd.DataFrame]:
        """Get current algorithm data"""
        if not self.current_algorithm:
            return None
        return self.current_algorithm.get_recent_data()
    
    def has_angle_data(self) -> bool:
        """Check if current data includes angle/heading column"""
        df = self.get_current_data()
        if df is None or df.empty:
            return False
        # Check for common angle column names
        angle_columns = ['Angle[deg]', 'Heading[deg]', 'Bearing[deg]', 'Yaw[deg]', 'Angle', 'Heading']
        return any(col in df.columns for col in angle_columns)
    
    def get_sensor_heading(self) -> Optional[float]:
        """Get heading from sensor data (if available in CSV)"""
        df = self.get_current_data()
        if df is None or df.empty:
            return None
        
        # Find angle column
        angle_columns = ['Angle[deg]', 'Heading[deg]', 'Bearing[deg]', 'Yaw[deg]', 'Angle', 'Heading']
        angle_col = None
        for col in angle_columns:
            if col in df.columns:
                angle_col = col
                break
        
        if angle_col and len(df) > 0:
            # Return most recent angle value
            return df.iloc[-1][angle_col]
        
        return None

    def is_running(self) -> bool:
        """Check if an algorithm is running"""
        return self.current_algorithm is not None and self.current_algorithm.running

    def calibrate_north(self):
        """Calibrate north direction based on current arrow heading"""
        if not self.current_algorithm:
            return False
        
        # First try to use current arrow heading
        if self.current_arrow_heading is not None:
            # Set this direction as north (0 degrees)
            self.north_calibration_offset = -self.current_arrow_heading
            self.is_calibrated = True
            print(f"[Compass] Calibrated north to arrow direction: {self.current_arrow_heading:.1f}°")
            return True
        
        # If no current heading, try to get any recent movement
        df = self.get_current_data()
        if df is not None and len(df) >= 2:
            # Try with even smaller distance threshold for calibration
            for lookback in range(2, min(len(df), 20)):
                start_idx = len(df) - lookback
                end_idx = len(df) - 1
                
                start_x, start_y = df.iloc[start_idx]["X[m]"], df.iloc[start_idx]["Y[m]"]
                end_x, end_y = df.iloc[end_idx]["X[m]"], df.iloc[end_idx]["Y[m]"]
                
                dx, dy = end_x - start_x, end_y - start_y
                distance = np.sqrt(dx**2 + dy**2)
                
                if distance >= 0.01:  # Very small threshold for calibration
                    heading_rad = np.arctan2(dy, dx)
                    heading_deg = np.degrees(heading_rad)
                    
                    self.north_calibration_offset = -heading_deg
                    self.is_calibrated = True
                    self.current_arrow_heading = heading_deg  # Set it for consistency
                    print(f"[Compass] Calibrated north to recent movement: {heading_deg:.1f}°")
                    return True
        
        # Last resort: calibrate to north (0°) if no movement at all
        self.north_calibration_offset = 0.0
        self.is_calibrated = True
        self.current_arrow_heading = 90.0  # Point north
        print("[Compass] Calibrated to north (no movement detected)")
        return True
    
    def calculate_current_heading(self, df) -> Optional[float]:
        """Calculate current heading from recent movement (returns degrees from east, CCW)"""
        if df is None or len(df) < 2:
            return None
        
        # Use the same logic as the arrow to get current direction  
        min_segment_distance = 0.05  # Much smaller minimum distance
        
        # Look backwards from the end to find ANY movement segment
        for lookback in range(2, min(len(df), 15)):  # Check more points
            start_idx = len(df) - lookback
            end_idx = len(df) - 1
            
            start_x, start_y = df.iloc[start_idx]["X[m]"], df.iloc[start_idx]["Y[m]"]
            end_x, end_y = df.iloc[end_idx]["X[m]"], df.iloc[end_idx]["Y[m]"]
            
            dx, dy = end_x - start_x, end_y - start_y
            distance = np.sqrt(dx**2 + dy**2)
            
            if distance >= min_segment_distance:
                # Calculate heading (0° = East, 90° = North, CCW)
                heading_rad = np.arctan2(dy, dx)
                heading_deg = np.degrees(heading_rad)
                return heading_deg
        
        return None
    
    def update_current_arrow_heading(self):
        """Update the current arrow heading based on latest data"""
        df = self.get_current_data()
        self.current_arrow_heading = self.calculate_current_heading(df)
    
    def get_compass_heading(self) -> Optional[float]:
        """Get current compass heading (0° = North) after calibration"""
        if not self.is_calibrated:
            return None
        
        # Use the current arrow heading (same as what's displayed)
        if self.current_arrow_heading is not None:
            # Apply calibration offset to make calibrated direction = 0°
            # When we calibrated, we stored north_calibration_offset = -current_arrow_heading
            # So compass_heading = current_arrow_heading + (-current_arrow_heading) = 0° when pointing at calibrated direction
            compass_heading = (self.current_arrow_heading + self.north_calibration_offset) % 360
            return compass_heading
        
        return None