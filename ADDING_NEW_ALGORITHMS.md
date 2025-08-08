# Adding New Algorithms to Air Navigator

This guide explains how to add a new IMU processing algorithm to the Air Navigator project. Follow these steps to ensure full integration across all components.

## 📋 Overview

Adding a new algorithm requires updates to **4 core components** (simplified with configuration system):
1. **Algorithm Implementation** (`device_listener/`)
2. **Configuration Update** (`UI/config/config.py`) 
3. **Offline Processor** (`utils/offline_processor.py`)
4. **Offline Visualizer** (`offline_ui/offline_visualizer.py`)

**✨ NEW: The configuration system automatically handles UI integration!**

---

## 🔧 Step 1: Create the Algorithm Implementation

### Location: `device_listener/your_algorithm_name.py`

**Template Structure:**
```python
import time
import ximu3
import numpy
from collections import deque
import imufusion
from datetime import datetime
import signal, sys, threading
import os

# Active x-IMU3 connection object
current_connection = None

# Global variable for offline processing output path override
OFFLINE_OUTPUT_PATH = None

# Thread-safe flag for pause/resume control
pause_event = threading.Event()
pause_event.set()  # start in RUNNING state

# Configuration constants
DEBUG = False
G = 9.80665  # gravity [m/s^2]
OUTPUT_FREQ_HZ = 5  # position output frequency

# Your algorithm-specific constants
YOUR_THRESHOLD_SQ = 4.0  # Example threshold
YOUR_GRACE_SAMPLES = 60  # Example grace period

# Global variables
your_queue = deque(maxlen=100)  # Algorithm-specific queue
main_queue = deque(maxlen=2000)
first_msg_flag = True
prev_time = 0.0
is_moving_flag = False
counter = 0
position_queue = deque(maxlen=400)
prev_position = numpy.zeros(3)

# Sensor fusion setup
sample_rate = 400
offset = None
ahrs = None
acceleration = numpy.empty((1, 3))

def inertial_callback(message):
    """Process inertial sensor data - IMPLEMENT YOUR LOGIC HERE"""
    global first_msg_flag, prev_time, is_moving_flag, counter
    global position_queue, prev_position, DECIMATE_STEP

    # Handle first message
    if first_msg_flag:
        first_msg_flag = False
        prev_time = message.timestamp / 1e6
        return

    # Calculate time delta
    current_time = message.timestamp / 1e6
    delta_time = current_time - prev_time
    prev_time = current_time

    if delta_time <= 0:
        return

    # Create data row
    row = numpy.array([delta_time, current_time, 
                      message.gyroscope_x, message.gyroscope_y, message.gyroscope_z,
                      message.accelerometer_x, message.accelerometer_y, message.accelerometer_z])

    # Process sensor fusion
    gyro = row[2:5] * (numpy.pi / 180)  # convert to rad/s
    acc = row[5:8]
    gyro = offset.update(gyro)
    ahrs.update_no_magnetometer(gyro, acc, row[0])
    acceleration = G * ahrs.earth_acceleration

    # YOUR ALGORITHM LOGIC HERE
    # Example motion detection:
    acc_mag_sq = acceleration.dot(acceleration)
    sub_row = row[0:2]
    new_row = numpy.hstack((sub_row, acceleration))
    
    if is_moving_flag:
        if acc_mag_sq > YOUR_THRESHOLD_SQ:
            main_queue.append(new_row)
            counter = 0
        elif counter < YOUR_GRACE_SAMPLES:
            main_queue.append(new_row)
            counter += 1
        else:
            # Process step data
            if len(main_queue) > 0:
                step_data = numpy.vstack(main_queue)
                main_queue.clear()
                calc_position(step_data)
            your_queue.append(new_row)
            is_moving_flag = False
    else:
        if acc_mag_sq < YOUR_THRESHOLD_SQ:
            your_queue.append(new_row)
        else:
            main_queue.extend(your_queue)
            main_queue.append(new_row)
            your_queue.clear()
            is_moving_flag = True

def quaternion_callback(message):
    """Handle quaternion data and trigger CSV output"""
    global position_queue, file_path
    if position_queue:
        positions_data = numpy.vstack(position_queue)
        append_to_csv(file_path, positions_data)
        position_queue.clear()

def calc_position(data):
    """Calculate position from acceleration data"""
    global prev_position, position_queue
    
    # Integration: acc -> velocity -> position
    times = data[:, 0]
    accel_data = data[:, 2:5]
    
    # Double integration
    velocities = numpy.cumsum(accel_data * times[:, numpy.newaxis], axis=0)
    positions = numpy.cumsum(velocities * times[:, numpy.newaxis], axis=0)
    positions += prev_position
    prev_position = positions[-1].copy()
    
    # Add to output queue
    position_data = numpy.column_stack((data[:, 1], positions))
    position_queue.extend(position_data[::DECIMATE_STEP])

# Include standard connection management, CSV helpers, and main() function
# (Copy from existing algorithms: error_callback, switch_to_bluetooth, 
#  write_headline_to_csv, append_to_csv, signal_handler, main)
```

### 📝 **Key Requirements:**
- ✅ **OFFLINE_OUTPUT_PATH support** for offline processing
- ✅ **Standard callback functions**: `inertial_callback`, `quaternion_callback`
- ✅ **Global variables** for state management
- ✅ **CSV output** with deterministic naming
- ✅ **Error handling** and connection management

---

## 🔧 Step 2: Update Configuration System

### Location: `UI/config/config.py`

**Add Algorithm to Configuration:**
```python
# In the Algorithms class, add to AVAILABLE_ALGORITHMS dictionary
"your_algorithm_name": {
    "module_name": "your_algorithm_name",
    "display_name": "Your Algorithm Name",
    "description": "Brief description of your algorithm approach",
    "file_path": "your_algorithm_name.py",
    "default_queues": {
        "main_queue": 2000,
        "position_queue": 400,
        # Add algorithm-specific queues as needed
        "your_specific_queue": 120
    }
}
```

**Set as Default (Optional):**
```python
# To make your algorithm the default startup choice
DEFAULT_ALGORITHM = "your_algorithm_name"
```

**✨ That's it! The UI will automatically:**
- ✅ Add your algorithm to the dropdown menu
- ✅ Use the configured display name  
- ✅ Apply the default queue sizes
- ✅ Handle CSV output with proper naming
- ✅ Manage algorithm state and execution

---

## 🔧 Step 3: Update Offline Processor

### Location: `utils/offline_processor.py`

**Add Processor Class:**
```python
class YourAlgorithmProcessor(OfflineAlgorithmProcessor):
    """Offline processor for your_algorithm_name.py"""
    
    def setup_algorithm_globals(self, output_csv_path=None):
        """Setup your_algorithm_name.py global variables"""
        # Import the algorithm module
        import your_algorithm_name
        
        # Reset global state
        your_algorithm_name.sample_rate = self.sample_rate
        your_algorithm_name.DECIMATE_STEP = int(self.sample_rate / your_algorithm_name.OUTPUT_FREQ_HZ)
        your_algorithm_name.your_queue = deque(maxlen=100)  # Your queue size
        your_algorithm_name.main_queue = deque(maxlen=2000)
        your_algorithm_name.first_msg_flag = True
        your_algorithm_name.prev_time = 0.0
        your_algorithm_name.is_moving_flag = False
        your_algorithm_name.counter = 0
        your_algorithm_name.position_queue = deque(maxlen=400)
        your_algorithm_name.prev_position = np.zeros(3)
        
        # Add any algorithm-specific state variables here
        
        # Override output file path if provided
        if output_csv_path:
            your_algorithm_name.OFFLINE_OUTPUT_PATH = str(output_csv_path)
            your_algorithm_name.file_path = str(output_csv_path)
            # Initialize CSV file with header
            your_algorithm_name.write_headline_to_csv(your_algorithm_name.file_path, 
                                                     ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])
        
        # Setup AHRS
        your_algorithm_name.offset = imufusion.Offset(self.sample_rate)
        your_algorithm_name.ahrs = imufusion.Ahrs()
        your_algorithm_name.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.sample_rate  # rejection timeout
        )
        your_algorithm_name.acceleration = np.empty((1, 3))
        
        # Store reference for later access
        self.module = your_algorithm_name
        
    def get_inertial_callback(self):
        return self.module.inertial_callback
        
    def get_quaternion_callback(self):
        return self.module.quaternion_callback
```

**Update Processor Lists:**
```python
# In process_all_raw_data() and main() functions:
processors = [
    RealTimeProcessor("RealTime"),
    RealTimeHybridProcessor("RealTimeHybrid"),
    RealTimeNewAlgProcessor("RealTimeNewAlg"),
    YourAlgorithmProcessor("YourAlgorithmName")  # Add this line
]
```

---

## 🔧 Step 4: Update Offline Visualizer

### Location: `offline_ui/offline_visualizer.py`

**Update Algorithm Parsing:**
```python
# Helper function to parse algorithm name
def parse_algorithm(filename):
    if "real_time_new_alg" in filename.lower() or "realtimenewalg" in filename.lower():
        return "RealTimeNewAlg"

    elif "your_algorithm_name" in filename.lower() or "youralgorithmname" in filename.lower():
        return "YourAlgorithmName"  # Add this section
    elif "real_time" in filename.lower() or "realtime" in filename.lower():
        return "RealTime"
    else:
        return "Unknown"
```

**Update Algorithm Priority:**
```python
# Sort by algorithm first, then by timestamp (newest first)
def sort_key(item):
    algo_priority = {
        "RealTime": 0, 
        "RealTimeNewAlg": 1, 
        "YourAlgorithmName": 2,  # Add this line
        "Unknown": 3  # Update Unknown priority
    }
    return (algo_priority.get(item["algorithm"], 4), -item["points"])
```

---

## 🔧 Step 5: Create Documentation

### Create: `device_listener/README_your_algorithm.md`

**Template:**
```markdown
# Your Algorithm Name

## Overview
Brief description of what your algorithm does and how it differs from existing ones.

## Key Features
- Feature 1
- Feature 2
- Feature 3

## Algorithm Logic
Detailed explanation of your motion detection, thresholds, and processing approach.

## Parameters
| Parameter | Value | Description |
|-----------|-------|-------------|
| YOUR_THRESHOLD_SQ | 4.0 | Motion detection threshold |
| YOUR_GRACE_SAMPLES | 60 | Grace period samples |

## Usage

### Real-time
```bash
python device_listener/your_algorithm_name.py
```

### Offline Processing
```bash
python utils/offline_processor.py  # Includes your algorithm
```

### UI Selection
Available in both UIs with display name "Your Algorithm Name"

## Expected Output
Description of typical output characteristics and file naming.
```

---

## ✅ Step 5: Testing Checklist

### **🧪 Test Configuration Integration**
```bash
# Test configuration loading
cd UI && python -c "from config import algorithms; print(algorithms.AVAILABLE_ALGORITHMS.keys())"
# → Should show your algorithm in the list
```

### **🧪 Test Real-time Functionality**
```bash
# Test standalone algorithm
python device_listener/your_algorithm_name.py

# Test real-time UI with configuration
python UI/imu_visualizer.py
# → Your algorithm should appear in dropdown automatically
# → Select "Your Algorithm Name" from dropdown
```

### **🧪 Test Offline Processing**
```bash
# Test offline processor
python utils/offline_processor.py
# → Should process with YourAlgorithmName

# Check output files
ls offline_results/*YourAlgorithmName*
```

### **🧪 Test Visualization**
```bash
# Test offline visualizer
python offline_ui/offline_visualizer.py
# → Should show YourAlgorithmName files in dropdown
```

### **🧪 Test Integration**
- ✅ Algorithm appears in configuration system
- ✅ Algorithm appears in real-time UI dropdown automatically
- ✅ Display name matches configuration
- ✅ Queue sizes use configured values
- ✅ Offline processor includes your algorithm
- ✅ Offline visualizer recognizes your files
- ✅ CSV files use deterministic naming
- ✅ No import errors or runtime exceptions

---

## 📁 File Summary

When adding `your_algorithm_name`, you'll modify these files:

| File | Change Type | Description |
|------|-------------|-------------|
| `device_listener/your_algorithm_name.py` | **NEW** | Main algorithm implementation |
| `UI/config/config.py` | **MODIFY** | Add algorithm to configuration (automatic UI integration) |
| `utils/offline_processor.py` | **MODIFY** | Add processor class and update lists |
| `offline_ui/offline_visualizer.py` | **MODIFY** | Add parsing and priority rules |
| `device_listener/README_your_algorithm.md` | **NEW** | Algorithm documentation |

**✨ Simplified Process:** No more manual UI code changes needed!

---

## 🎯 Quick Reference

### **Essential Components:**
1. ✅ **`inertial_callback(message)`** - Main processing function
2. ✅ **`quaternion_callback(message)`** - CSV output trigger
3. ✅ **`OFFLINE_OUTPUT_PATH`** - Support for offline processing
4. ✅ **Global state variables** - Queues, flags, counters
5. ✅ **CSV output functions** - `write_headline_to_csv`, `append_to_csv`
6. ✅ **Configuration entry** - Algorithm definition in `config.py`

### **Common Patterns:**
- **Motion Detection**: Use acceleration magnitude thresholds
- **State Management**: `is_moving_flag`, `counter` for grace periods
- **Data Queues**: Separate queues for rest/motion data
- **Position Calculation**: Double integration from acceleration
- **Output Decimation**: Use `DECIMATE_STEP` for consistent output rate

### **Naming Conventions:**
- **Files**: `your_algorithm_name.py` (lowercase, underscores)
- **Classes**: `YourAlgorithmNameAlgorithm` (CamelCase + "Algorithm")
- **Display**: "Your Algorithm Name" (Title Case)
- **Output**: `{session}_YourAlgorithmName_positions.csv`

---

## 🎉 Benefits of Configuration System

### **Before (Manual Integration):**
- ❌ Edit 4+ files manually
- ❌ Risk of inconsistencies  
- ❌ Copy-paste algorithm manager code
- ❌ Manual UI dropdown updates

### **After (Configuration-Based):**
- ✅ Edit 1 config file
- ✅ Automatic UI integration
- ✅ Consistent naming and behavior
- ✅ Type-safe configuration
- ✅ Easy customization of all parameters

### **🔧 Configuration Benefits:**
```python
# Easy algorithm switching
algorithms.DEFAULT_ALGORITHM = "your_algorithm_name"

# Custom queue sizes
"default_queues": {
    "main_queue": 3000,      # Larger buffer
    "position_queue": 600,   # More live data
    "rest_queue": 150        # Algorithm-specific
}

# Custom display name
"display_name": "Advanced Motion Detector v2.1"
```

---

**🚀 Follow this streamlined guide to seamlessly integrate your new algorithm into the Air Navigator ecosystem with the power of centralized configuration!**