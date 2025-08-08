"""Algorithm management and business logic - separated from UI"""

import os
import pathlib
import sys
import threading
import time
from collections import deque
from datetime import datetime
from typing import Dict, Any, Optional, List
import numpy as np
import pandas as pd

# Import configuration
from config import CONFIG, algorithms, paths, device, data_processing, logging as log_config, DemoMode
import logging

# Set up logger for algorithm manager
logger = logging.getLogger("algorithm_manager")

# Add device_listener to path using configuration
sys.path.append(str(paths.DEVICE_LISTENER_DIR))


class AlgorithmRunner:
    """Runs algorithm in the main thread to avoid threading issues"""
    
    def __init__(self, name: str, module_name: str):
        self.name = name
        self.module_name = module_name
        self.module = None
        self.running = False
        self.csv_file_path = None
        # Set up position data deque - None means unlimited, int means limited
        max_points = algorithms.MAX_LIVE_DATA_POINTS
        self.position_data = deque(maxlen=max_points)  # Recent positions for live plotting
        
    def start(self):
        """Start the algorithm"""
        if self.running:
            return False
            
        logger.info(f"[{self.name}] Starting algorithm...")
        
        try:
            # Skip module import for CSV playback mode
            if self.name != "demo_csv_playback":
                # Import the algorithm module with signal handling patch
                import signal as signal_module
                import importlib
                original_signal = signal_module.signal
                
                # Temporarily replace signal.signal to prevent errors
                def dummy_signal(sig, handler):
                    pass
                    
                signal_module.signal = dummy_signal
                
                try:
                    # Import and reload the algorithm module to ensure fresh state
                    # Skip reload for demo_algorithm to preserve running state
                    if self.module_name in sys.modules:
                        self.module = sys.modules[self.module_name]
                        if self.module_name != "demo_algorithm":
                            importlib.reload(self.module)
                    else:
                        self.module = __import__(self.module_name)
                finally:
                    # Restore original signal function
                    signal_module.signal = original_signal
            else:
                # CSV playback mode doesn't need a module
                self.module = None
            
            # Setup output directory from configuration
            output_dir = paths.IMU_POSITIONS_DIR
            output_dir.mkdir(exist_ok=True)
            
            # Setup CSV output path for all modes
            timestamp = datetime.now().strftime(algorithms.CSV_TIMESTAMP_FORMAT)
            filename = algorithms.CSV_FILENAME_PATTERN.format(algorithm=self.name, timestamp=timestamp)
            self.csv_file_path = paths.IMU_POSITIONS_DIR / filename
            
            # Initialize algorithm state (skip for CSV playback mode)
            if self.name != "demo_csv_playback":
                self._initialize_algorithm_state()
            
            # Start the algorithm
            if self.name == "demo_csv_playback":
                # Simple CSV playback mode 
                if self._start_csv_playback():
                    logger.info(f"[{self.name}] CSV playback started successfully")
                    return True
                else:
                    logger.error(f"[{self.name}] Failed to start CSV playback")
                    return False
            else:
                # Regular algorithms need device connection
                if self._connect_and_start():
                    self.running = True
                    logger.info(f"[{self.name}] Algorithm started successfully")
                    return True
                else:
                    logger.error(f"[{self.name}] Failed to connect to device")
                    return False
                
        except Exception as e:
            logger.error(f"[{self.name}] Error starting algorithm: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def stop(self):
        """Stop the algorithm"""
        if not self.running:
            return
            
        logger.info(f"[{self.name}] Stopping algorithm...")
        self.running = False
        
        # Handle different algorithm types
        if self.name == "demo_csv_playback":
            # Stop CSV playback mode - just set running flag
            pass
        else:
            # Close connection for real algorithms
            if self.module and hasattr(self.module, 'current_connection') and self.module.current_connection:
                try:
                    self.module.current_connection.close()
                    self.module.current_connection = None
                except:
                    pass
        
        logger.info(f"[{self.name}] Algorithm stopped")
    
    def _initialize_algorithm_state(self):
        """Initialize algorithm global state variables"""
        # Set common globals from configuration
        self.module.sample_rate = device.INERTIAL_SAMPLE_RATE
        self.module.DECIMATE_STEP = int(self.module.sample_rate / self.module.OUTPUT_FREQ_HZ)
        self.module.first_msg_flag = True
        self.module.prev_time = 0.0
        self.module.is_moving_flag = False
        self.module.counter = 0
        self.module.prev_position = np.zeros(3)
        
        # Initialize AHRS
        import imufusion
        self.module.offset = imufusion.Offset(self.module.sample_rate)
        self.module.ahrs = imufusion.Ahrs()
        self.module.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.module.sample_rate  # rejection timeout = 5 seconds
        )
        self.module.acceleration = np.empty((1, 3))
        
        # Algorithm-specific initialization from configuration
        algo_config = algorithms.AVAILABLE_ALGORITHMS.get(self.name, {})
        default_queues = algo_config.get("default_queues", {})
        
        if self.name == "real_time":
            self.module.queue40 = deque(maxlen=default_queues.get("queue40", 40))
            self.module.main_queue = deque(maxlen=default_queues.get("main_queue", 2000))
            self.module.position_queue = deque(maxlen=default_queues.get("position_queue", 400))
        elif self.name == "real_time_new_alg":
            self.module.rest_queue = deque(maxlen=default_queues.get("rest_queue", 120))
            self.module.main_queue = deque(maxlen=default_queues.get("main_queue", 2000))
            self.module.position_queue = deque(maxlen=default_queues.get("position_queue", 400))
        elif self.name == "real_time_v2":
            self.module.first_rest_counter = 0
            self.module.main_queue = deque(maxlen=default_queues.get("main_queue", 2000))
            self.module.position_queue = deque(maxlen=default_queues.get("position_queue", 400))
        elif self.name == "real_time_v3":
            # V3 combines features from v2 and new_alg
            self.module.first_rest_counter = 0  # From v2
            self.module.rest_queue = deque(maxlen=default_queues.get("rest_queue", 120))  # From new_alg
            self.module.main_queue = deque(maxlen=default_queues.get("main_queue", 2000))
            self.module.position_queue = deque(maxlen=default_queues.get("position_queue", 400))
        elif self.name == "demo_csv_playback":
            # Simple CSV playback mode - no complex queues needed
            pass
        
        # Setup CSV output for algorithm module
        self.module.file_path = str(self.csv_file_path)
        self.module.write_headline_to_csv(self.module.file_path, algorithms.CSV_HEADERS)
        
        # Set pause event to running
        if hasattr(self.module, 'pause_event'):
            self.module.pause_event.set()
    
    def _connect_and_start(self):
        """Connect to device and start recording"""
        try:
            import ximu3
            
            logger.info(f"[{self.name}] Searching for devices...")
            
            # Try USB first
            devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_USB)
            if devices:
                dev = devices[0]
                logger.info(f"[{self.name}] USB device found: {dev.device_name} {dev.serial_number}")
                connection_info = dev.connection_info
            else:
                # Try Bluetooth
                bt_devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_BLUETOOTH)
                if bt_devices:
                    dev = bt_devices[0]
                    logger.info(f"[{self.name}] Bluetooth device found: {dev.device_name} {dev.serial_number}")
                    connection_info = dev.connection_info
                else:
                    logger.warning(f"[{self.name}] No X-IMU3 devices found")
                    return False
            
            # Create connection
            connection = ximu3.Connection(connection_info)
            self.module.current_connection = connection
            
            # Add callbacks with data monitoring
            original_quaternion_callback = self.module.quaternion_callback
            
            def monitored_quaternion_callback(message):
                if self.running:
                    original_quaternion_callback(message)
                    # Update our position data for the UI
                    self._update_position_data()
            
            connection.add_inertial_callback(self.module.inertial_callback)
            connection.add_quaternion_callback(monitored_quaternion_callback)
            
            # Open connection
            if connection.open() != ximu3.RESULT_OK:
                logger.error(f"[{self.name}] Unable to open connection")
                return False
            
            logger.info(f"[{self.name}] Connected and recording...")
            return True
            
        except Exception as e:
            logger.error(f"[{self.name}] Error connecting to device: {e}")
            return False
    
    def _start_csv_playback(self):
        """Start simple CSV playback mode"""
        try:
            # Use the configured demo CSV path
            demo_csv_path = "/Users/lidorvol/PycharmProjects/air-navigator/demo_data/2025-08-05_13-34-11_RealTimeV2_positions.csv"
            
            if not os.path.exists(demo_csv_path):
                logger.error(f"[{self.name}] Demo CSV file not found: {demo_csv_path}")
                return False
            
            logger.info(f"[{self.name}] Starting CSV playback from: {demo_csv_path}")
            
            # Store the demo CSV path for playback
            self.demo_csv_path = demo_csv_path
            self.playback_start_time = time.time()
            self.playback_index = 0
            
            # Load the CSV data
            self.demo_data = pd.read_csv(demo_csv_path)
            logger.info(f"[{self.name}] Loaded {len(self.demo_data)} data points")
            
            # Set running to True BEFORE starting the thread
            self.running = True
            
            # Start the playback thread
            self._start_playback_thread()
            return True
                
        except Exception as e:
            logger.error(f"[{self.name}] Error starting CSV playback: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _start_playback_thread(self):
        """Start simple CSV playback thread"""
        def playback_worker():
            logger.debug(f"[{self.name}] Starting CSV playback thread...")
            logger.debug(f"[{self.name}] self.running = {self.running}")
            logger.debug(f"[{self.name}] Data points available: {len(self.demo_data)}")
            
            # Get the time column and normalize to start from 0
            time_column = self.demo_data['Time from start[s]']
            first_timestamp = time_column.iloc[0]
            logger.debug(f"[{self.name}] First timestamp: {first_timestamp}")
            
            while self.running and self.playback_index < len(self.demo_data):
                try:
                    # Calculate elapsed time
                    current_time = time.time()
                    elapsed_time = current_time - self.playback_start_time
                    
                    # Find current position in trajectory
                    # Convert elapsed real time to trajectory time
                    target_time = elapsed_time + first_timestamp
                    
                    # Advance playback index if needed
                    while (self.playback_index < len(self.demo_data) - 1 and 
                           time_column.iloc[self.playback_index] < target_time):
                        self.playback_index += 1
                    
                    # Get current data point
                    row = self.demo_data.iloc[self.playback_index]
                    
                    # Create progressive CSV output by writing up to current point
                    output_data = self.demo_data.iloc[:self.playback_index + 1].copy()
                    
                    # Normalize timestamps to start from 0
                    output_data['Time from start[s]'] = output_data['Time from start[s]'] - first_timestamp
                    
                    # Write to output CSV (overwrites each time with progressive data)
                    output_data.to_csv(self.csv_file_path, index=False)
                    
                    # Update position data for UI
                    self._update_position_data_from_memory()
                    
                    time.sleep(0.1)  # Update every 100ms
                    
                except Exception as e:
                    logger.error(f"[{self.name}] Playback error: {e}")
                    import traceback
                    traceback.print_exc()
                    break
            
            # Loop if reached end
            if self.running and self.playback_index >= len(self.demo_data) - 1:
                logger.info(f"[{self.name}] Trajectory complete, looping...")
                self.playback_index = 0
                self.playback_start_time = time.time()
                # Restart the thread
                threading.Thread(target=playback_worker, daemon=True).start()
            else:
                logger.info(f"[{self.name}] Playback thread finished")
        
        threading.Thread(target=playback_worker, daemon=True).start()
    
    def _update_position_data_from_memory(self):
        """Update position data from in-memory demo data (for CSV playback mode)"""
        if not hasattr(self, 'demo_data') or self.playback_index == 0:
            return
            
        try:
            # Only add new data points, don't clear existing ones
            current_position_count = len(self.position_data)
            
            # Check if we need to add new points
            if self.playback_index >= current_position_count:
                # Get the new points we need to add
                new_data = self.demo_data.iloc[current_position_count:self.playback_index + 1].copy()
                
                if not new_data.empty:
                    # Normalize timestamps
                    time_column = self.demo_data['Time from start[s]']
                    first_timestamp = time_column.iloc[0]
                    new_data['Time from start[s]'] = new_data['Time from start[s]'] - first_timestamp
                    
                    # Add only the new data points
                    for _, row in new_data.iterrows():
                        self.position_data.append([
                            row['Time from start[s]'],
                            row['X[m]'],
                            row['Y[m]'],
                            row['Z[m]']
                        ])
                    
                    # Debug: Log when we add new points to detect potential jumps
                    if len(new_data) > 0:
                        last_point = new_data.iloc[-1]
                        if log_config.DEBUG_ARROW_SIZING:  # Use debug setting for position tracking
                            logger.debug(f"[{self.name}] Added {len(new_data)} new points. Latest: ({last_point['X[m]']:.2f}, {last_point['Y[m]']:.2f})")
                    
                    # Apply memory limit by removing old points if needed
                    max_points = algorithms.MAX_LIVE_DATA_POINTS
                    if max_points is not None and len(self.position_data) > max_points:
                        # Remove oldest points to stay within limit
                        excess = len(self.position_data) - max_points
                        for _ in range(excess):
                            self.position_data.popleft()
                
        except Exception as e:
            logger.error(f"[{self.name}] Error updating position data: {e}")
    
    def _update_position_data(self):
        """Read latest data from CSV file and update position_data"""
        if not self.csv_file_path or not self.csv_file_path.exists():
            return
            
        try:
            # Read CSV file
            df = pd.read_csv(self.csv_file_path)
            
            if not df.empty:
                # Only update if we have more data than before
                current_count = len(self.position_data)
                new_count = len(df)
                
                if new_count > current_count:
                    # Add only new rows
                    new_rows = df.iloc[current_count:]
                    for _, row in new_rows.iterrows():
                        self.position_data.append([
                            row['Time from start[s]'],
                            row['X[m]'],
                            row['Y[m]'],
                            row['Z[m]']
                        ])
                    
                    # Apply memory limit by removing old points if needed
                    max_points = algorithms.MAX_LIVE_DATA_POINTS
                    if max_points is not None and len(self.position_data) > max_points:
                        # Remove oldest points to stay within limit
                        excess = len(self.position_data) - max_points
                        for _ in range(excess):
                            self.position_data.popleft()
                elif new_count < current_count:
                    # CSV was reset (new session), reload everything
                    self.position_data.clear()
                    for _, row in df.iterrows():
                        self.position_data.append([
                            row['Time from start[s]'],
                            row['X[m]'],
                            row['Y[m]'],
                            row['Z[m]']
                        ])
                    
        except Exception as e:
            # File might be being written to, ignore read errors
            pass
    
    def get_recent_data(self) -> Optional[pd.DataFrame]:
        """Get recent position data for plotting"""
        if not self.position_data:
            return None
            
        data_list = list(self.position_data)
        if not data_list:
            return None
            
        df = pd.DataFrame(data_list, columns=algorithms.CSV_HEADERS)
        return df


class AlgorithmManager:
    """Manages algorithm instances"""
    
    def __init__(self):
        # Create algorithm runners from configuration
        self.algorithms = {}
        for algo_name, algo_config in algorithms.AVAILABLE_ALGORITHMS.items():
            module_name = algo_config["module_name"]
            self.algorithms[algo_name] = AlgorithmRunner(algo_name, module_name)
        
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
        
        # Skip compass calibration for demo mode - not needed and can cause issues
        if self.current_algorithm.name == "demo_csv_playback":
            self.north_calibration_offset = 0.0
            self.is_calibrated = True
            logger.info("[Compass] Compass calibration disabled for demo mode")
            return True
        
        # First try to use current arrow heading
        if self.current_arrow_heading is not None:
            # Set this direction as north (0 degrees)
            self.north_calibration_offset = -self.current_arrow_heading
            self.is_calibrated = True
            logger.info(f"[Compass] Calibrated north to arrow direction: {self.current_arrow_heading:.1f}°")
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
                    logger.info(f"[Compass] Calibrated north to recent movement: {heading_deg:.1f}°")
                    return True
        
        # Last resort: calibrate to north (0°) if no movement at all
        self.north_calibration_offset = 0.0
        self.is_calibrated = True
        self.current_arrow_heading = 90.0  # Point north
        logger.info("[Compass] Calibrated to north (no movement detected)")
        return True
    
    def calculate_current_heading(self, df) -> Optional[float]:
        """Calculate current heading from recent movement (returns degrees from east, CCW)"""
        if df is None or len(df) < 2:
            return None
        
        # Use the same logic as the arrow to get current direction  
        min_segment_distance = 0.05  # 5cm minimum for responsive arrow tracking
        
        # Look backwards from the end to find recent movement segment  
        for lookback in range(2, min(len(df), 8)):  # Check fewer, more recent points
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