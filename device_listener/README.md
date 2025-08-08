# Air Navigator - Core IMU Algorithms

This directory contains the core IMU processing algorithms for real-time position estimation using x-IMU3 sensors.

## 🎯 Available Algorithms

### **`real_time.py`** - Original Algorithm
- **Motion Detection**: Single threshold (9.0 m/s²)
- **Approach**: Simple and reliable motion detection
- **Output**: Conservative position updates during clear motion
- **Best for**: Basic position tracking with minimal false positives

### **`real_time_new_alg.py`** - Enhanced Algorithm  
- **Motion Detection**: Dual thresholds (6.25/1.0 m/s²) with grace period
- **Approach**: More granular motion detection with start/stop thresholds
- **Grace Period**: 80 samples below stop threshold before declaring rest
- **Output**: More detailed position tracking with nuanced motion handling
- **Best for**: Improved accuracy in varying motion conditions

### **`real_time_v2.py`** - Algorithm Variant v2
- **Purpose**: Experimental algorithm variant
- **Status**: Development/testing version
- **Usage**: Research and algorithm development

### **`real_time_v3.py`** - Algorithm Variant v3  
- **Purpose**: Additional experimental variant
- **Status**: Development/testing version
- **Usage**: Algorithm research and performance comparison

### **`demo_csv_playback`** - Demo Algorithm ✨ **NEW**
- **Purpose**: CSV file playback simulation (no hardware required)
- **Data Source**: Pre-recorded trajectory from `demo_data/2025-08-05_13-34-11_RealTimeV2_positions.csv`
- **Features**: Real-time playback with timestamp synchronization
- **Best for**: Demos, testing, development without IMU hardware
- **Integration**: Available in UI dropdown, perfect for presentations

## 🏗️ Common Architecture

All algorithms share a common structure for consistency and maintainability:

### **Core Components**
```python
# Signal handling for graceful shutdown
def _handle_sigint(signum, frame)    # Ctrl-C handler
def _handle_break(signum, frame)     # Pause/resume handler

# Data processing pipeline  
def inertial_callback(message)       # Main 400Hz processing
def quaternion_callback(message)     # 50Hz CSV output trigger
def calc_position(data)              # Position integration

# CSV output functions
def write_headline_to_csv(path, data)
def append_to_csv(path, data)
```

### **Processing Pipeline**
1. **Raw IMU Data** → x-IMU3 sensor (gyro + accelerometer)
2. **AHRS Fusion** → `imufusion` library for orientation 
3. **Earth-frame Acceleration** → gravity compensation
4. **Motion Detection** → algorithm-specific thresholds
5. **Segmentation** → separate motion and rest periods
6. **Integration** → acceleration → velocity → position
7. **Drift Removal** → linear interpolation between segment endpoints
8. **CSV Output** → 5Hz decimated position data

### **Configuration Constants**
```python
DEBUG = False                    # Verbose logging flag
G = 9.80665                     # Gravity constant [m/s²]  
OUTPUT_FREQ_HZ = 5              # Position output frequency
# Algorithm-specific thresholds vary per implementation
```

## 🚀 Usage

### **Direct Execution**
```bash
# Run specific algorithm
python device_listener/real_time.py
python device_listener/real_time_new_alg.py
python device_listener/real_time_v2.py
python device_listener/real_time_v3.py

# Note: demo_csv_playback is only available through the UI
```

### **Via Real-time UI**
```bash
# Interactive algorithm selection
python UI/imu_visualizer.py
# → Select algorithm from dropdown (includes demo_csv_playback for hardware-free testing)
```

### **Offline Processing**  
```bash
# Batch process raw data through all algorithms
python utils/offline_processor.py
```

## 📊 Output Format

All algorithms generate CSV files with consistent format:

```csv
Time from start[s],X[m],Y[m],Z[m]
0.025,0.0031,-0.0022,0.0004
0.050,0.0060,-0.0039,0.0008
```

**File Naming Pattern**: `{algorithm}_IMU_positions_{timestamp}.csv`

**Output Location**: 
- **Real-time**: `../IMU_positions_exp/`
- **Offline**: `../offline_results/`

## 🔧 Technical Details

### **Motion Detection Comparison**

| Algorithm | Start Threshold | Stop Threshold | Grace Period | Behavior |
|-----------|----------------|----------------|--------------|----------|
| **real_time** | 9.0 m/s² | 9.0 m/s² | None | Simple on/off |
| **real_time_new_alg** | 6.25 m/s² | 1.0 m/s² | 80 samples | Graduated response |
| **real_time_v2** | *Varies* | *Varies* | *Varies* | Experimental |
| **real_time_v3** | *Varies* | *Varies* | *Varies* | Experimental |
| **demo_csv_playback** | N/A | N/A | N/A | CSV playback (no motion detection) |

### **Performance Optimizations**
- **Squared magnitude comparisons** (avoids sqrt operations)
- **Pre-allocated buffers** (reduces garbage collection)
- **Vectorized integration** (numpy operations)
- **Efficient drift removal** (broadcast operations)

### **Coordinate System**
- **Frame**: North-West-Up (NWU) earth frame
- **Units**: Meters for position, seconds for time
- **Reference**: Relative to algorithm start position

## 🧪 Algorithm Development

### **Adding New Algorithms**
See `../ADDING_NEW_ALGORITHMS.md` for comprehensive guide on:
- Creating new algorithm implementations
- Integration with UI and offline processing
- Testing and validation procedures

### **Key Requirements for New Algorithms**
- ✅ **Consistent callback structure** (`inertial_callback`, `quaternion_callback`)
- ✅ **Global state management** (queues, flags, counters)  
- ✅ **CSV output compatibility** (standard format and naming)
- ✅ **Offline processing support** (`OFFLINE_OUTPUT_PATH` override)
- ✅ **Signal handling** (pause/resume, graceful shutdown)

### **Development Workflow**
1. **Prototype** algorithm with core motion detection logic
2. **Test** standalone execution with real sensor data
3. **Integrate** with UI and offline processor  
4. **Validate** against existing algorithms
5. **Document** algorithm-specific README

## 📈 Performance Analysis

Use comparison tools to evaluate algorithm performance:

```bash
# Quick visual comparison
python utils/quick_compare.py

# Detailed statistical analysis  
python utils/compare_algorithms.py

# Interactive analysis with satellite overlay
python offline_ui/offline_visualizer.py
```

## 🔗 Integration Points

### **Real-time UI Integration**
- Algorithms automatically discovered by `UI/algorithm_manager.py`
- Dropdown selection in web interface
- Live switching between algorithms during sessions

### **Offline Processing Integration**  
- Batch processing through `utils/offline_processor.py`
- Consistent mock message objects for data pipeline
- Parallel algorithm comparison on same datasets

### **Visualization Integration**
- Real-time graphs in `UI/imu_visualizer.py`
- Advanced analysis in `offline_ui/offline_visualizer.py`
- Algorithm comparison tools in `utils/`

---

## 🎯 Algorithm Selection Guide

| Use Case | Recommended Algorithm | Rationale |
|----------|----------------------|-----------|
| **Basic position tracking** | `real_time.py` | Simple, reliable, minimal false positives |
| **Improved accuracy** | `real_time_new_alg.py` | Better motion detection, more granular tracking |
| **Research/Development** | `real_time_v2.py`, `real_time_v3.py` | Experimental features, algorithm testing |
| **Demo/Testing** | `demo_csv_playback` | No hardware required, perfect for presentations |
| **Algorithm comparison** | All algorithms | Use offline processor for side-by-side analysis |

---

**Need help?** Check the main project README for hardware setup and dependencies.
