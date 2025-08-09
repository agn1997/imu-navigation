# Air Navigator UI Configuration System

This directory contains the centralized configuration system for the Air Navigator UI components. All parameters, paths, and system settings are defined here for easy customization and maintenance.

## 🎯 Purpose

The configuration system provides:
- **Centralized settings** for all UI components
- **Easy customization** without modifying core code
- **Algorithm management** with configurable parameters
- **Path management** with automatic directory creation
- **Type safety** with clear parameter definitions

## 📁 Structure

```
UI/config/
├── config.py          # Main configuration file
├── __init__.py         # Module initialization and exports
└── README.md          # This documentation
```

## 🔧 Configuration Categories

### **1. Path Configuration (`Paths`)**
```python
from config import paths

# Example usage
output_dir = paths.IMU_POSITIONS_DIR  # /project/IMU_positions_exp/
algorithm_dir = paths.DEVICE_LISTENER_DIR  # /project/device_listener/
```

**Key Paths:**
- `PROJECT_ROOT` - Base project directory (auto-detected)
- `DEVICE_LISTENER_DIR` - Algorithm implementations 
- `IMU_POSITIONS_DIR` - Real-time data output
- `OFFLINE_RESULTS_DIR` - Batch processing output
- `UI_DIR`, `TEMPLATES_DIR`, `COMPONENTS_DIR` - UI structure

### **2. Algorithm Configuration (`Algorithms`)**
```python
from config import algorithms, get_algorithm_config

# Get available algorithms
algos = algorithms.AVAILABLE_ALGORITHMS
default = algorithms.DEFAULT_ALGORITHM  # "real_time_v2"

# Get specific algorithm configuration
config = get_algorithm_config("real_time_new_alg")
print(config["display_name"])  # "Real Time New Algorithm"
print(config["description"])   # Algorithm description
```

**Algorithm Settings:**
- `AVAILABLE_ALGORITHMS` - Complete algorithm definitions
- `DEFAULT_ALGORITHM` - Startup algorithm selection
- `MAX_LIVE_DATA_POINTS` - Memory limit for live plotting
- `CSV_FILENAME_PATTERN` - Output file naming
- `CSV_HEADERS` - Data column definitions

### **3. UI Configuration (`UI`)**
```python
from config import ui

# Application settings
app_title = ui.APP_TITLE  # "Air Navigator Control"
colors = ui.COLORS        # Color scheme dictionary
host = ui.HOST            # "127.0.0.1"
port = ui.PORT            # 8055

# Update intervals
timer_interval = ui.TIMER_INTERVAL  # 1000ms
```

**UI Settings:**
- **Application**: Title, debug mode, external stylesheets
- **Server**: Host, port configuration
- **Timing**: Update intervals for real-time components
- **Styling**: Colors, plot dimensions, default modes

### **4. Device Configuration (`Device`)**
```python
from config import device

# Connection settings
sample_rate = device.INERTIAL_SAMPLE_RATE  # 400 Hz
timeout = device.CONNECTION_TIMEOUT        # 10.0 seconds
gravity = device.GRAVITY_CONSTANT          # 9.80665 m/s²
```

**Device Settings:**
- **Connection**: USB/Bluetooth priority, timeouts
- **Sampling**: IMU and quaternion rates
- **Physics**: Gravity constant and processing parameters

### **5. Data Processing (`DataProcessing`)**
```python
from config import data_processing

# File handling
max_size = data_processing.MAX_FILE_SIZE_MB    # 100 MB
chunk_size = data_processing.DATA_CHUNK_SIZE   # 1000 rows
patterns = data_processing.CSV_FILE_PATTERNS   # ["*_IMU_positions_*.csv"]
```

### **6. Compass Configuration (`Compass`)**
```python
from config import compass

# Visual settings
size = compass.SIZE                    # 200 pixels
needle_color = compass.NEEDLE_COLOR    # "#dc3545" (red)
enable_cal = compass.ENABLE_NORTH_CALIBRATION  # True
```

### **7. Demo Mode Configuration (`DemoMode`)**
```python
from config import demo_mode

# Demo mode settings
enabled = demo_mode.ENABLED                     # True - enable demo mode
csv_path = demo_mode.DEMO_CSV_PATH             # Path to demo trajectory CSV (demo_data/)
speed = demo_mode.PLAYBACK_SPEED_MULTIPLIER    # 1.0 = real-time, 2.0 = 2x speed
loop = demo_mode.LOOP_TRAJECTORY               # True - loop when trajectory ends
interval = demo_mode.UPDATE_INTERVAL_MS        # 100ms update frequency

# Demo file requirements
required_cols = demo_mode.REQUIRED_COLUMNS     # ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]']
max_size = demo_mode.MAX_DEMO_FILE_SIZE_MB     # 50 MB file size limit
```

**Demo Mode Features:**
- 🎬 **No device required** - simulate live trajectory from CSV data  
- ⚡ **Configurable speed** - play at different speeds (0.5x to 5x)
- 🔄 **Loop mode** - restart trajectory when it ends
- 📊 **Same UI** - works with existing visualization and features
- 🎯 **Perfect for demos** - presentations, testing, development
- 📁 **Real trajectory data** - uses actual IMU recordings from `demo_data/` folder

### **8. Logging Configuration (`Logging`)** ✨ **NEW**
```python
from config import logging

# Log levels and output
log_level = logging.LOG_LEVEL                  # "INFO" - DEBUG, INFO, WARNING, ERROR, CRITICAL
log_format = logging.LOG_FORMAT                # Timestamp, level, logger name, message
console = logging.ENABLE_CONSOLE_LOGGING       # True - show logs in console
file_logging = logging.ENABLE_FILE_LOGGING     # False - save logs to file

# File logging settings (when enabled)
log_file = logging.LOG_FILE_PATH               # "logs/air_navigator.log"
max_size = logging.MAX_LOG_SIZE_MB             # 10 MB per log file
backups = logging.LOG_BACKUP_COUNT             # 5 backup files to keep

# Debug settings
debug_arrows = logging.DEBUG_ARROW_SIZING      # False - show arrow size calculations
```

**Logging Features:**
- 📝 **Structured output** - Professional timestamp, level, and component identification
- 🔧 **Configurable levels** - Control verbosity from DEBUG to CRITICAL
- 💾 **File logging** - Optional rotating log files with size limits
- 🎯 **Debug controls** - Toggle specific debug output (arrow sizing, etc.)
- 🖥️ **Console output** - Clean formatted logs during development
- 🔄 **Rotating files** - Automatic log rotation to prevent disk space issues

**Example Log Output:**
```
2025-08-08 20:30:15 [INFO] air_navigator_ui: Starting Air Navigator UI...
2025-08-08 20:30:15 [INFO] air_navigator_ui: Available algorithms: ['real_time', ...]
2025-08-08 20:30:15 [DEBUG] air_navigator_ui: Arrow adaptive sizing: window=50.0m, arrow=4.0m
```

### **9. Map Preview & Calibration Configuration** ✨ **NEW**
```python
from config import map_preview

# Map file and reference points
map_path = map_preview.MAP_IMAGE_PATH          # "demo_data/Cinema_City_Glilot_Parking_Lot.tif"
point_a = map_preview.MAP_POINT_A              # {'x': 670261.6, 'y': 3558248.8, 'label': 'Point A'}
point_b = map_preview.MAP_POINT_B              # {'x': 670242.6, 'y': 3558259.8, 'label': 'Point B'}

# Visual settings for map preview panel
preview_width = map_preview.MAP_PREVIEW_WIDTH      # 200 - width in pixels
preview_height = map_preview.MAP_PREVIEW_HEIGHT    # 150 - height in pixels
marker_size = map_preview.POINT_MARKER_SIZE        # 8 - reference point marker size

# Color scheme for map elements
trajectory_color = map_preview.TRAJECTORY_COLOR    # "#007bff" - trajectory line color
point_a_color = map_preview.POINT_A_COLOR          # "#28a745" - Point A marker (green)
point_b_color = map_preview.POINT_B_COLOR          # "#dc3545" - Point B marker (red)
```

**Map Calibration Features:**
- 🗺️ **GeoTIFF Support** - Automatic coordinate extraction from satellite imagery
- 📍 **Two-Point Calibration** - Real-world alignment using trajectory pin points
- 🛰️ **UTM Coordinate System** - Professional-grade mapping accuracy
- 🎯 **Live Transformation** - Real-time coordinate conversion and overlay
- 📱 **Interactive Preview** - Map preview panel with reference points
- 🔄 **Pin Point Workflow** - User-friendly A/B/Reset button cycle
- ⚡ **Performance Optimized** - Image and transformation caching

### **10. UI Visualization Settings** ✨ **NEW**
```python
from config import ui

# Adaptive arrow configuration
adaptive_arrows = ui.ARROW_ADAPTIVE            # True - enable adaptive arrow sizing
scale_factor = ui.ARROW_SCALE_FACTOR           # 0.08 - arrow size as % of window radius
min_size = ui.ARROW_MIN_SIZE                   # 0.5 - minimum arrow size (meters)  
max_size = ui.ARROW_MAX_SIZE                   # 10.0 - maximum arrow size (meters)
arrow_width = ui.ARROW_WIDTH                   # 1 - line thickness (pixels)

# Auto-follow camera settings
auto_follow = ui.AUTO_FOLLOW_ENABLED           # True - camera follows movement
window_size = ui.FOLLOW_WINDOW_SIZE            # 50.0 - view window size (meters)
trail_points = ui.TRAIL_POINTS_COUNT           # 150 - number of trail points to show
trail_padding = ui.TRAIL_PADDING               # 3.0 - padding around trail (meters)
```

**Visualization Features:**
- 🎯 **Adaptive arrows** - Direction indicators that scale perfectly with zoom level
- 📹 **Auto-follow camera** - Automatically centers on current position
- 🎨 **Configurable appearance** - Customize arrow size, color, and thickness
- 📏 **Smart scaling** - Arrows remain visible and proportional at any zoom level
- 🔄 **Trail visualization** - Configurable trail length and appearance

## 🚀 Usage Examples

### **Basic Import and Usage**
```python
# Import everything you need
from config import CONFIG, algorithms, ui, paths, device

# Use in your code
app = dash.Dash(__name__, external_stylesheets=ui.EXTERNAL_STYLESHEETS)
app.title = ui.APP_TITLE

# Get algorithm list for dropdown
from config import get_algorithm_display_options
algo_options = get_algorithm_display_options()
```

### **Algorithm Management**
```python
from config import algorithms, get_algorithm_config

# Check available algorithms
available = algorithms.AVAILABLE_ALGORITHMS.keys()
print(f"Available: {list(available)}")

# Get specific algorithm details
real_time_config = get_algorithm_config("real_time")
print(f"Module: {real_time_config['module_name']}")
print(f"File: {real_time_config['file_path']}")
print(f"Queues: {real_time_config['default_queues']}")

# Generate CSV output path
from config import get_csv_output_path
csv_path = get_csv_output_path("real_time_v2")
print(f"Output will be saved to: {csv_path}")
```

### **Path Management**
```python
from config import paths

# Ensure all directories exist
paths.ensure_directories()

# Use paths in your code
algorithm_file = paths.DEVICE_LISTENER_DIR / "real_time.py"
output_file = paths.IMU_POSITIONS_DIR / "my_data.csv"
```

### **Validation and Setup**
```python
from config import validate_and_setup

# Validate entire configuration
if validate_and_setup():
    print("✅ Configuration is valid")
    # Start your application
else:
    print("❌ Configuration has issues")
    # Handle errors
```

### **Demo Mode Setup**
```python
from config import demo_mode, DemoMode

# Quick demo mode setup
if demo_mode.ENABLED:
    print(f"🎬 Demo mode ready with CSV: {demo_mode.DEMO_CSV_PATH}")
    print(f"⚡ Playback speed: {demo_mode.PLAYBACK_SPEED_MULTIPLIER}x")
    print(f"🔄 Loop mode: {demo_mode.LOOP_TRAJECTORY}")

# Customize demo settings
demo_mode.PLAYBACK_SPEED_MULTIPLIER = 2.0  # Double speed
demo_mode.LOOP_TRAJECTORY = False          # Play once only
demo_mode.UPDATE_INTERVAL_MS = 50          # Faster updates (50ms)

# Create custom demo CSV path
import pathlib
demo_mode.DEMO_CSV_PATH = pathlib.Path("demo_data/my_custom_trajectory.csv")

# Start demo mode through algorithm manager
from algorithm_manager import AlgorithmManager
manager = AlgorithmManager()
if manager.start_algorithm("demo_mode"):
    print("🎬 Demo mode started successfully!")
else:
    print("❌ Failed to start demo mode")
```

### **Map Calibration Setup** ✨ **NEW**
```python
from config import map_preview, MapPreview

# Check current map configuration
print(f"🗺️ Map image: {map_preview.MAP_IMAGE_PATH}")
print(f"📍 Point A: {map_preview.MAP_POINT_A}")
print(f"📍 Point B: {map_preview.MAP_POINT_B}")

# Setup custom map and reference points
map_preview.MAP_IMAGE_PATH = pathlib.Path("your_data/satellite_map.tif")

# UTM coordinates for your reference points
map_preview.MAP_POINT_A = {
    'x': 670261.6,         # UTM Easting (meters)
    'y': 3558248.8,        # UTM Northing (meters)
    'label': 'Start Point'
}

map_preview.MAP_POINT_B = {
    'x': 670242.6,         # UTM Easting (meters)
    'y': 3558259.8,        # UTM Northing (meters)
    'label': 'End Point'
}

# Customize map preview appearance
map_preview.MAP_PREVIEW_WIDTH = 250     # Larger preview
map_preview.MAP_PREVIEW_HEIGHT = 200    # Taller preview
map_preview.POINT_MARKER_SIZE = 12      # Bigger markers
map_preview.POINT_A_COLOR = "#FF6B35"   # Orange Point A
map_preview.POINT_B_COLOR = "#004E89"   # Blue Point B

# Verify configuration
from UI.imu_visualizer import extract_geotiff_bounds
geotiff_info = extract_geotiff_bounds(map_preview.MAP_IMAGE_PATH)
if geotiff_info:
    print(f"✅ GeoTIFF loaded: {geotiff_info['crs']}")
    print(f"📏 Bounds: {geotiff_info['bounds']}")
else:
    print("❌ Failed to load GeoTIFF")
```

## 🔧 Customization Guide

### **Adding New Algorithms**

1. **Update Algorithm Configuration:**
```python
# In config.py, add to AVAILABLE_ALGORITHMS
"my_new_algorithm": {
    "module_name": "my_new_algorithm",
    "display_name": "My New Algorithm", 
    "description": "Custom algorithm description",
    "file_path": "my_new_algorithm.py",
    "default_queues": {
        "main_queue": 2000,
        "position_queue": 400
    }
}
```

2. **Update Default Algorithm (Optional):**
```python
# Set as default startup algorithm
DEFAULT_ALGORITHM = "my_new_algorithm"
```

### **Customizing UI Appearance**

```python
# Modify UI class in config.py
class UI:
    # Change color scheme
    COLORS = {
        'primary': '#007bff',    # Blue theme
        'success': '#28a745',    # Keep green
        'danger': '#dc3545',     # Keep red
        'warning': '#ffc107',    # Keep yellow
        'muted': '#6c757d',      # Keep gray
        'secondary': '#6f42c1'   # Purple accent
    }
    
    # Customize timing
    TIMER_INTERVAL = 500         # Faster updates (500ms)
    
    # Change server settings
    PORT = 8060                  # Different port
    HOST = "0.0.0.0"            # Accept external connections
```

### **Adjusting Performance Settings**

```python
# Modify data processing limits
class DataProcessing:
    MAX_FILE_SIZE_MB = 50        # Smaller file limit
    DATA_CHUNK_SIZE = 500        # Smaller chunks
    
class Algorithms:
    MAX_LIVE_DATA_POINTS = 2000  # More data in memory
    
class Device:
    INERTIAL_SAMPLE_RATE = 200   # Lower sample rate
```

### **Development vs Production Settings**

```python
# Development configuration
class UI:
    DEBUG_MODE = True
    PORT = 8050
    
class Logging:
    VERBOSE_LOGGING = True
    SHOW_DATA_UPDATES = True

# Production configuration  
class UI:
    DEBUG_MODE = False
    PORT = 80
    
class Logging:
    VERBOSE_LOGGING = False
    ENABLE_FILE_LOGGING = True
```

## 🛠️ Advanced Features

### **Configuration Validation**
```python
from config import validator

# Check individual components
paths_ok = validator.validate_paths()
algos_ok = validator.validate_algorithms()

# Full validation
all_ok = validator.validate_config()
```

### **Dynamic Configuration Loading**
```python
# Configuration is loaded automatically on import
import config

# Access singleton instances
print(config.algorithms.DEFAULT_ALGORITHM)
print(config.ui.APP_TITLE)
print(config.paths.PROJECT_ROOT)
```

### **Environment-specific Configuration**
```python
import os

# Example: Override settings from environment variables
class UI:
    HOST = os.getenv("NAVIGATOR_HOST", "127.0.0.1")
    PORT = int(os.getenv("NAVIGATOR_PORT", "8055"))
    DEBUG_MODE = os.getenv("NAVIGATOR_DEBUG", "False").lower() == "true"
```

## 📋 Configuration Checklist

When setting up or modifying configuration:

### **✅ Path Validation**
- [ ] All required directories exist or can be created
- [ ] Project root is correctly detected
- [ ] Algorithm files exist in device_listener/
- [ ] Output directories are writable

### **✅ Algorithm Setup**
- [ ] All configured algorithms have corresponding files
- [ ] Default algorithm is available and tested
- [ ] Queue sizes are appropriate for system memory
- [ ] CSV formatting is consistent

### **✅ UI Configuration**
- [ ] Port is available and not conflicting
- [ ] External stylesheets are accessible
- [ ] Color scheme is visually appropriate
- [ ] Update intervals provide good user experience

### **✅ Device Settings**
- [ ] Sample rates match hardware capabilities
- [ ] Connection timeouts are reasonable
- [ ] Gravity constant is accurate for location

## 🐛 Troubleshooting

### **Common Configuration Issues**

#### **Import Errors**
```python
# Error: Cannot import config
# Solution: Ensure you're running from UI/ directory or parent
import sys
sys.path.append("/path/to/UI")
from config import algorithms
```

#### **Path Issues**
```python
# Error: Directories not found
# Solution: Run validation and setup
from config import validate_and_setup
validate_and_setup()
```

#### **Algorithm Not Found**
```python
# Error: Algorithm "my_algo" not available
# Solution: Check configuration and file existence
from config import algorithms
print(algorithms.AVAILABLE_ALGORITHMS.keys())
```

#### **Permission Errors**
```python
# Error: Cannot create output directory
# Solution: Check write permissions
import os
from config import paths
print(f"Output dir: {paths.IMU_POSITIONS_DIR}")
print(f"Writable: {os.access(paths.IMU_POSITIONS_DIR.parent, os.W_OK)}")
```

### **Debug Configuration**
```python
# Enable verbose logging for debugging
from config import logging
logging.VERBOSE_LOGGING = True
logging.SHOW_ALGORITHM_STATUS = True
logging.SHOW_CONNECTION_STATUS = True
```

## 🔗 Integration with Other Components

### **Real-time UI Integration**
- `imu_visualizer.py` uses UI, algorithm, and path settings
- `algorithm_manager.py` uses device, algorithm, and path configuration
- `layout_components.py` uses UI styling and timing settings

### **Cross-Component Compatibility**
- **File paths** are consistent across UI and offline tools
- **Algorithm definitions** match device_listener implementations  
- **CSV formats** are compatible with offline processing tools
- **Configuration validation** ensures system-wide consistency

---

## 📚 Related Documentation

- **[Algorithm Development Guide](../../ADDING_NEW_ALGORITHMS.md)** - Adding new algorithms
- **[UI Architecture](../README.md)** - Real-time UI overview
- **[Main Project README](../../README.md)** - Overall system documentation

---

**The configuration system makes Air Navigator highly customizable while maintaining consistency and reliability across all components!** 🚀
