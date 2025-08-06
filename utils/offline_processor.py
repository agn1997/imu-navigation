#!/usr/bin/env python3
"""
Offline IMU Data Processor

This script processes raw IMU data (from microSD recordings) through the existing
real-time algorithms in device_listener/ to generate position tracking results.

It elegantly reuses the existing algorithm code by creating mock message objects
and feeding them through the same processing pipeline.
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from collections import deque
import imufusion

# Add device_listener to path for importing algorithms
sys.path.append(str(Path(__file__).parent.parent / "device_listener"))


class MockInertialMessage:
    """Mock ximu3 inertial message object for offline processing"""
    
    def __init__(self, timestamp_us, gyro_x, gyro_y, gyro_z, acc_x, acc_y, acc_z):
        self.timestamp = timestamp_us  # Keep in microseconds (algorithms convert to seconds)
        self.gyroscope_x = gyro_x
        self.gyroscope_y = gyro_y
        self.gyroscope_z = gyro_z
        self.accelerometer_x = acc_x
        self.accelerometer_y = acc_y
        self.accelerometer_z = acc_z


class MockQuaternionMessage:
    """Mock quaternion message for CSV writing triggers"""
    pass


class OfflineAlgorithmProcessor:
    """Base class for offline algorithm processing"""
    
    def __init__(self, algorithm_name, sample_rate=400):
        self.algorithm_name = algorithm_name
        self.sample_rate = sample_rate
        self.position_data = []
        
    def setup_algorithm_globals(self):
        """Setup algorithm-specific global variables"""
        raise NotImplementedError
        
    def get_inertial_callback(self):
        """Get the algorithm's inertial callback function"""
        raise NotImplementedError
        
    def get_quaternion_callback(self):
        """Get the algorithm's quaternion callback function"""
        raise NotImplementedError
        
    def process_csv_data(self, inertial_csv_path, output_csv_path):
        """Process raw CSV data through the algorithm"""
        print(f"[{self.algorithm_name}] Processing {inertial_csv_path}")
        
        # Setup algorithm environment
        self.setup_algorithm_globals(output_csv_path)
        
        # Get callbacks
        inertial_callback = self.get_inertial_callback()
        quaternion_callback = self.get_quaternion_callback()
        
        # Read raw data
        print(f"[{self.algorithm_name}] Loading raw data...")
        df = pd.read_csv(inertial_csv_path)
        
        print(f"[{self.algorithm_name}] Processing {len(df)} samples...")
        
        # Process each row through the algorithm
        for idx, row in df.iterrows():
            # Create mock message
            msg = MockInertialMessage(
                timestamp_us=row['Timestamp (us)'],
                gyro_x=row['Gyroscope X (deg/s)'],
                gyro_y=row['Gyroscope Y (deg/s)'],
                gyro_z=row['Gyroscope Z (deg/s)'],
                acc_x=row['Accelerometer X (g)'],
                acc_y=row['Accelerometer Y (g)'],
                acc_z=row['Accelerometer Z (g)']
            )
            
            # Feed through algorithm
            inertial_callback(msg)
            
            # Trigger position output periodically (every ~80 samples like quaternion rate)
            if idx % 80 == 0:
                quaternion_callback(MockQuaternionMessage())
        
        # Final flush
        quaternion_callback(MockQuaternionMessage())
        
        print(f"[{self.algorithm_name}] Saved results to {output_csv_path}")


class RealTimeProcessor(OfflineAlgorithmProcessor):
    """Offline processor for real_time.py algorithm"""
    
    def setup_algorithm_globals(self, output_csv_path=None):
        """Setup real_time.py global variables"""
        # Import the algorithm module
        import real_time
        
        # Reset global state
        real_time.sample_rate = self.sample_rate
        real_time.DECIMATE_STEP = int(self.sample_rate / real_time.OUTPUT_FREQ_HZ)
        real_time.queue40 = deque(maxlen=40)
        real_time.main_queue = deque(maxlen=2000)
        real_time.first_msg_flag = True
        real_time.prev_time = 0.0
        real_time.is_moving_flag = False
        real_time.counter = 0
        real_time.position_queue = deque(maxlen=400)
        real_time.prev_position = np.zeros(3)
        
        # Override output file path if provided
        if output_csv_path:
            real_time.OFFLINE_OUTPUT_PATH = str(output_csv_path)
            real_time.file_path = str(output_csv_path)  # Set the global file_path variable
            # Initialize CSV file with header
            real_time.write_headline_to_csv(real_time.file_path, 
                                          ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])
        
        # Setup AHRS
        real_time.offset = imufusion.Offset(self.sample_rate)
        real_time.ahrs = imufusion.Ahrs()
        real_time.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.sample_rate  # rejection timeout
        )
        real_time.acceleration = np.empty((1, 3))
        
        # CSV output will be handled by the algorithm's own initialization
        # when it reads the OFFLINE_OUTPUT_PATH variable
        
        # Store reference for later access
        self.module = real_time
        
    def get_inertial_callback(self):
        return self.module.inertial_callback
        
    def get_quaternion_callback(self):
        return self.module.quaternion_callback


class RealTimeNewAlgProcessor(OfflineAlgorithmProcessor):
    """Offline processor for real_time_new_alg.py algorithm"""
    
    def setup_algorithm_globals(self, output_csv_path=None):
        """Setup real_time_new_alg.py global variables"""
        # Import the algorithm module
        import real_time_new_alg
        
        # Reset global state
        real_time_new_alg.sample_rate = self.sample_rate
        real_time_new_alg.DECIMATE_STEP = int(self.sample_rate / real_time_new_alg.OUTPUT_FREQ_HZ)
        real_time_new_alg.rest_queue = deque(maxlen=120)
        real_time_new_alg.main_queue = deque(maxlen=2000)
        real_time_new_alg.first_msg_flag = True
        real_time_new_alg.prev_time = 0.0
        real_time_new_alg.is_moving_flag = False
        real_time_new_alg.counter = 0
        real_time_new_alg.position_queue = deque(maxlen=400)
        real_time_new_alg.prev_position = np.zeros(3)
        
        # Override output file path if provided
        if output_csv_path:
            real_time_new_alg.OFFLINE_OUTPUT_PATH = str(output_csv_path)
            real_time_new_alg.file_path = str(output_csv_path)  # Set the global file_path variable
            # Initialize CSV file with header
            real_time_new_alg.write_headline_to_csv(real_time_new_alg.file_path, 
                                                   ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])
        
        # Setup AHRS
        real_time_new_alg.offset = imufusion.Offset(self.sample_rate)
        real_time_new_alg.ahrs = imufusion.Ahrs()
        real_time_new_alg.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.sample_rate  # rejection timeout
        )
        real_time_new_alg.acceleration = np.empty((1, 3))
        
        # CSV output will be handled by the algorithm's own initialization
        # when it reads the OFFLINE_OUTPUT_PATH variable
        
        # Store reference for later access
        self.module = real_time_new_alg
        
    def get_inertial_callback(self):
        return self.module.inertial_callback
        
    def get_quaternion_callback(self):
        return self.module.quaternion_callback


class RealTimeV2Processor(OfflineAlgorithmProcessor):
    """Offline processor for real_time_v2.py algorithm"""
    
    def setup_algorithm_globals(self, output_csv_path=None):
        """Setup real_time_v2.py global variables"""
        # Import the algorithm module
        import real_time_v2
        
        # Reset global state
        real_time_v2.sample_rate = self.sample_rate
        real_time_v2.DECIMATE_STEP = int(self.sample_rate / real_time_v2.OUTPUT_FREQ_HZ)
        real_time_v2.main_queue = deque(maxlen=2000)
        real_time_v2.first_msg_flag = True
        real_time_v2.prev_time = 0.0
        real_time_v2.is_moving_flag = False
        real_time_v2.counter = 0
        real_time_v2.first_rest_counter = 0
        real_time_v2.position_queue = deque(maxlen=400)
        real_time_v2.prev_position = np.zeros(3)
        
        # Override output file path if provided
        if output_csv_path:
            real_time_v2.OFFLINE_OUTPUT_PATH = str(output_csv_path)
            real_time_v2.file_path = str(output_csv_path)  # Set the global file_path variable
            # Initialize CSV file with header
            real_time_v2.write_headline_to_csv(real_time_v2.file_path, 
                                               ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])
        
        # Setup AHRS
        real_time_v2.offset = imufusion.Offset(self.sample_rate)
        real_time_v2.ahrs = imufusion.Ahrs()
        real_time_v2.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.sample_rate  # rejection timeout
        )
        real_time_v2.acceleration = np.empty((1, 3))
        
        # Store reference for later access
        self.module = real_time_v2
        
    def get_inertial_callback(self):
        return self.module.inertial_callback
        
    def get_quaternion_callback(self):
        return self.module.quaternion_callback


class RealTimeV3Processor(OfflineAlgorithmProcessor):
    """Offline processor for real_time_v3.py algorithm"""
    
    def setup_algorithm_globals(self, output_csv_path=None):
        """Setup real_time_v3.py global variables"""
        # Import the algorithm module
        import real_time_v3
        
        # Reset global state
        real_time_v3.sample_rate = self.sample_rate
        real_time_v3.DECIMATE_STEP = int(self.sample_rate / real_time_v3.OUTPUT_FREQ_HZ)
        real_time_v3.rest_queue = deque(maxlen=120)  # V3 has rest_queue like new_alg
        real_time_v3.main_queue = deque(maxlen=2000)
        real_time_v3.first_msg_flag = True
        real_time_v3.prev_time = 0.0
        real_time_v3.is_moving_flag = False
        real_time_v3.counter = 0
        real_time_v3.first_rest_counter = 0  # V3 has first_rest_counter like v2
        real_time_v3.position_queue = deque(maxlen=400)
        real_time_v3.prev_position = np.zeros(3)
        
        # Override output file path if provided
        if output_csv_path:
            real_time_v3.OFFLINE_OUTPUT_PATH = str(output_csv_path)
            real_time_v3.file_path = str(output_csv_path)  # Set the global file_path variable
            # Initialize CSV file with header
            real_time_v3.write_headline_to_csv(real_time_v3.file_path, 
                                               ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])
        
        # Setup AHRS
        real_time_v3.offset = imufusion.Offset(self.sample_rate)
        real_time_v3.ahrs = imufusion.Ahrs()
        real_time_v3.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.sample_rate  # rejection timeout
        )
        real_time_v3.acceleration = np.empty((1, 3))
        
        # Store reference for later access
        self.module = real_time_v3
        
    def get_inertial_callback(self):
        return self.module.inertial_callback
        
    def get_quaternion_callback(self):
        return self.module.quaternion_callback


def find_raw_data_folders(base_path="raw_data"):
    """Find all raw data folders containing Inertial.csv"""
    base_path = Path(base_path)
    folders = []
    
    if not base_path.exists():
        print(f"Warning: {base_path} not found")
        return folders
    
    for session_folder in base_path.iterdir():
        if session_folder.is_dir():
            for device_folder in session_folder.iterdir():
                if device_folder.is_dir():
                    inertial_csv = device_folder / "Inertial.csv"
                    if inertial_csv.exists():
                        folders.append({
                            'session': session_folder.name,
                            'device': device_folder.name,
                            'path': inertial_csv
                        })
    
    return folders


def process_all_raw_data():
    """Process all available raw data through all algorithms"""
    print("🔍 Scanning for raw data folders...")
    
    raw_folders = find_raw_data_folders()
    
    if not raw_folders:
        print("❌ No raw data folders found!")
        print("   Expected structure: raw_data/session/device/Inertial.csv")
        return
    
    print(f"✅ Found {len(raw_folders)} raw data session(s)")
    
    # Create processors for each algorithm
    processors = [
        RealTimeProcessor("RealTime"),
        RealTimeNewAlgProcessor("RealTimeNewAlg"),
        RealTimeV2Processor("RealTimeV2"),
        RealTimeV3Processor("RealTimeV3")
    ]
    
    for folder_info in raw_folders:
        print(f"\n📁 Processing session: {folder_info['session']} / {folder_info['device']}")
        print(f"   Source: {folder_info['path']}")
        
        for processor in processors:
            try:
                # Create deterministic output path based on source data
                output_dir = Path("offline_results")
                output_dir.mkdir(exist_ok=True)
                
                # Use session name (which contains date) for consistent naming
                output_name = f"{folder_info['session']}_{processor.algorithm_name}_positions.csv"
                output_path = output_dir / output_name
                
                # Skip if file already exists to avoid duplicates
                if output_path.exists():
                    print(f"   ⏭️  Skipping {processor.algorithm_name} - file already exists")
                    continue
                
                # Process the data
                processor.process_csv_data(folder_info['path'], output_path)
                
            except Exception as e:
                print(f"❌ Error processing {processor.algorithm_name}: {e}")
                continue
    
    print(f"\n🎉 Offline processing complete!")
    print(f"📁 Results saved in: offline_results/")


def main():
    """Main entry point"""
    print("🚀 Air Navigator Offline Data Processor")
    print("=" * 40)
    print("This script processes raw IMU data through existing algorithms")
    print("to generate position tracking results offline.\n")
    
    # Ensure we're in the project root directory
    script_dir = Path(__file__).parent.parent  # Go up from utils/ to project root
    original_cwd = Path.cwd()
    
    if script_dir.resolve() != original_cwd.resolve():
        print(f"📁 Changing working directory to: {script_dir}")
        os.chdir(script_dir)
    
    if len(sys.argv) > 1:
        # Process specific file
        inertial_csv = sys.argv[1]
        if not Path(inertial_csv).exists():
            print(f"❌ File not found: {inertial_csv}")
            return
        
        print(f"📁 Processing single file: {inertial_csv}")
        
        # Process with all algorithms
        processors = [
            RealTimeProcessor("RealTime"),
            RealTimeNewAlgProcessor("RealTimeNewAlg"),
            RealTimeV2Processor("RealTimeV2"),
            RealTimeV3Processor("RealTimeV3")
        ]
        
        for processor in processors:
            try:
                output_dir = Path("offline_results")
                output_dir.mkdir(exist_ok=True)
                
                # Extract meaningful name from path (session date/time)
                file_path = Path(inertial_csv)
                if "raw_data" in file_path.parts:
                    # Extract session name from raw_data structure
                    session_name = file_path.parts[file_path.parts.index("raw_data") + 1]
                    output_name = f"{session_name}_{processor.algorithm_name}_positions.csv"
                else:
                    # Fallback to filename
                    filename = file_path.stem
                    output_name = f"{filename}_{processor.algorithm_name}_positions.csv"
                
                output_path = output_dir / output_name
                
                # Skip if file already exists to avoid duplicates
                if output_path.exists():
                    print(f"   ⏭️  Skipping {processor.algorithm_name} - file already exists")
                    continue
                
                processor.process_csv_data(inertial_csv, output_path)
                
            except Exception as e:
                print(f"❌ Error processing {processor.algorithm_name}: {e}")
    else:
        # Process all available raw data
        process_all_raw_data()


if __name__ == "__main__":
    main()