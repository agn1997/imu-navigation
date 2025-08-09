# Air Navigator UI - Real-time Visualization

This folder contains the **real-time visualization interface** for live IMU data collection and algorithm testing.

## 🚀 Real-time Visualizer (`imu_visualizer.py`)

**Purpose**: Live IMU data collection and visualization with interactive algorithm selection

**Features**:
- **Real-time algorithm execution** with live algorithm switching
- **Live position tracking** and visualization (2D trajectory)
- **Demo mode** with CSV playback simulation (no hardware required)
- **🗺️ Pin Point Calibration** with two-point real-world mapping
- **🛰️ Satellite Map Overlay** with GeoTIFF background integration
- **📍 Map Preview Panel** with pre-configured reference points
- **Adaptive arrow visualization** that scales with zoom level
- **Auto-follow camera** that tracks movement automatically
- **Compass widget** with heading display and calibration
- **Start/Stop controls** for data collection sessions
- **Algorithm comparison** with side-by-side visualization
- **Historical data viewing** ("Show Last Results" feature)
- **CSV data export** with timestamped filenames
- **Professional logging system** with configurable output levels
- **Modern browser support** with zoom/pan capabilities

**Usage**:
```bash
# 1. Activate virtual environment (recommended)
source .venv/bin/activate

# 2. Launch the real-time UI
python UI/imu_visualizer.py
```
**Access**: http://localhost:8055 (default, configurable)

**Best for**:
- Live IMU data collection sessions
- Real-time algorithm testing and development
- **Demo and testing without hardware** (using CSV playback)
- Active position tracking during experiments
- Quick algorithm performance comparison
- Interactive sensor calibration
- **Algorithm development** with visual feedback

## 🏗️ Architecture Components

This UI is built with a modular architecture for maintainability:

### Core Components
- **`imu_visualizer.py`** - Main application with Dash callbacks
- **`algorithm_manager.py`** - Algorithm execution and state management
- **`layout_components.py`** - UI layout and styling components

### Configuration System
- **`config/config.py`** - Centralized configuration for all parameters
- **`config/README.md`** - Complete configuration documentation

### Supporting Modules  
- **`components/compass.py`** - Compass widget implementation
- **`templates/`** - Layout templates and styling utilities

---

## 🎯 Demo Mode (New Feature)

**Test the visualization without IMU hardware:**

1. **Launch UI**: Run `python UI/imu_visualizer.py`
2. **Select Demo**: Choose "Demo CSV Playback" from algorithm dropdown
3. **Watch Playback**: See realistic trajectory playback with adaptive arrows
4. **Experiment**: Try different zoom levels to see adaptive arrow scaling

**Demo Features:**
- **CSV file playback**: Real trajectory data from `demo_data/2025-08-05_13-34-11_RealTimeV2_positions.csv`
- **Adaptive arrows**: Direction indicators that scale perfectly with zoom level
- **Auto-follow mode**: Camera automatically centers on current position  
- **Configurable visualization**: Adjust arrow size, follow window, trail length
- **Professional logging**: Structured output with timestamp and log levels

**Configuration (in `config/config.py`):**
```python
# Arrow visualization settings
UI.ARROW_ADAPTIVE = True           # Enable adaptive sizing
UI.ARROW_SCALE_FACTOR = 0.08       # Arrow size as % of window radius  
UI.ARROW_WIDTH = 1                 # Line thickness (pixels)
UI.FOLLOW_WINDOW_SIZE = 50.0       # Auto-follow window size (meters)

# Logging settings  
Logging.LOG_LEVEL = "INFO"         # INFO, DEBUG, WARNING, ERROR
Logging.DEBUG_ARROW_SIZING = False # Show arrow calculations
```

## 🗺️ Pin Point Calibration & Map Overlay

### **✨ Real-World Map Calibration (New Feature)**

The real-time UI now includes advanced map calibration capabilities that align your trajectory with real-world satellite imagery.

#### **🎯 How It Works**

1. **📍 Pin Point A**: Walk to the first reference location and press "Pin Point A"
2. **📍 Pin Point B**: Walk to the second reference location and press "Pin Point B"  
3. **🛰️ Map Overlay**: The satellite image automatically appears as background
4. **🎯 Perfect Alignment**: Your trajectory is now overlaid on the real-world map

#### **🔧 Pre-configured Reference Points**

Reference points are pre-configured in `UI/config/config.py`:

```python
class MapPreview:
    # Default: Cinema City Glilot Parking Lot
    MAP_IMAGE_PATH = pathlib.Path("demo_data/Cinema_City_Glilot_Parking_Lot.tif")
    
    # UTM coordinates for reference points
    MAP_POINT_A = {
        'x': 670261.6,         # UTM Easting
        'y': 3558248.8,        # UTM Northing  
        'label': 'Point A'
    }
    
    MAP_POINT_B = {
        'x': 670242.6,         # UTM Easting
        'y': 3558259.8,        # UTM Northing
        'label': 'Point B'  
    }
```

#### **📱 User Interface**

- **📍 Positioning Panel**: Shows distance, duration, and pin point controls
- **🗺️ Map Preview Panel**: Displays satellite image with reference points marked
- **🎯 Visual Feedback**: Real-time status updates and point coordinates
- **🔄 Reset Capability**: Reset calibration to start over

#### **🛰️ Satellite Background Features**

- **GeoTIFF Support**: Automatic coordinate extraction from geospatially-aware images
- **UTM Coordinate System**: Professional-grade mapping accuracy
- **Real-time Transformation**: Live trajectory coordinate conversion
- **Adaptive Viewing**: Automatic zoom and centering on trajectory
- **Performance Optimization**: Image caching and coordinate transformation caching

#### **🎯 Calibration Workflow**

1. **Start Application**: Launch `UI/imu_visualizer.py`
2. **Check Map Preview**: Verify reference points A & B are visible in preview
3. **Begin Walking**: Start your trajectory collection
4. **Pin Point A**: When you reach location A, press "Pin Point A"
5. **Pin Point B**: When you reach location B, press "Pin Point B" 
6. **View Results**: Satellite map appears as background with perfect alignment
7. **Reset if Needed**: Use "Reset" button to recalibrate

#### **🔧 Customizing Reference Points**

To use your own map and reference points:

```python
# Edit UI/config/config.py
class MapPreview:
    # Your custom GeoTIFF file
    MAP_IMAGE_PATH = pathlib.Path("your_data/your_map.tif")
    
    # Your reference coordinates (UTM format)
    MAP_POINT_A = {
        'x': 123456.7,         # Your UTM Easting
        'y': 9876543.2,        # Your UTM Northing
        'label': 'Start Point'
    }
    
    MAP_POINT_B = {
        'x': 123476.3,         # Your UTM Easting  
        'y': 9876563.8,        # Your UTM Northing
        'label': 'End Point'
    }
```

#### **🎨 Map Preview Customization**

```python
# Visual appearance settings
class MapPreview:
    MAP_PREVIEW_WIDTH = 200       # Preview width (pixels)
    MAP_PREVIEW_HEIGHT = 150      # Preview height (pixels)  
    POINT_MARKER_SIZE = 8         # Reference point size
    TRAJECTORY_COLOR = "#007bff"  # Trajectory line color
    POINT_A_COLOR = "#28a745"     # Point A marker color (green)
    POINT_B_COLOR = "#dc3545"     # Point B marker color (red)
```

---

## 📊 Typical Real-time Workflow

### **🎯 Standard Data Collection**
1. **Start Collection**: Launch `imu_visualizer.py` and select algorithm
2. **Monitor Live Data**: Watch real-time position tracking and compass
3. **Collect Sessions**: Use Start/Stop controls for data collection  
4. **Quick Analysis**: Use "Show Last Results" for immediate feedback
5. **Compare Algorithms**: Switch between algorithms during sessions

### **🗺️ Map-Calibrated Collection (New!)**
1. **Start Application**: Launch `imu_visualizer.py` with desired algorithm
2. **Check Map Preview**: Verify reference points are visible in the map preview
3. **Begin Walking**: Start collecting trajectory data as normal
4. **Navigate to Point A**: Walk to the first reference location visible in map preview
5. **Pin Point A**: Press "Pin Point A" when you reach the location
6. **Navigate to Point B**: Walk to the second reference location  
7. **Pin Point B**: Press "Pin Point B" when you reach the location
8. **View Map Overlay**: Satellite background automatically appears with trajectory overlay
9. **Continue Collection**: Keep walking - trajectory stays aligned with satellite imagery
10. **Reset if Needed**: Use "Reset" button to recalibrate or start over

## 🔗 Integration with Other Tools

The real-time UI integrates with the broader Air Navigator ecosystem:

- **Data Output**: Sessions saved to `../IMU_positions_exp/` for later analysis
- **Offline Processing**: Raw data can be batch-processed via `../utils/offline_processor.py`
- **Advanced Analysis**: Use `../offline_ui/offline_visualizer.py` for satellite overlay and detailed study
- **Algorithm Comparison**: Use `../utils/compare_algorithms.py` for statistical analysis

## 🎯 File Organization

Real-time data is automatically organized as:
- **Output Location**: `../IMU_positions_exp/`
- **Naming Pattern**: `{algorithm}_IMU_positions_{timestamp}.csv`
- **Automatic Discovery**: Historical data automatically detected for "Show Last Results"

## 💡 Pro Tips

- **Multi-algorithm Testing**: Use algorithm dropdown to quickly switch between approaches
- **Session Management**: Use descriptive start/stop timing for organized data collection
- **Compass Calibration**: Use "Calibrate North" when starting new location sessions
- **Performance Monitoring**: Watch real-time graphs for algorithm behavior insights
- **Cross-tool Workflow**: Keep this running while using offline tools on different ports

## ⚙️ Configuration System

The UI uses a powerful centralized configuration system located in `config/config.py`. This allows you to customize every aspect of the system without modifying core code.

### **🚀 Quick Configuration Examples**

#### **Change Default Algorithm:**
```python
# Edit config/config.py
class Algorithms:
    DEFAULT_ALGORITHM = "real_time_new_alg"  # Start with enhanced algorithm
```

#### **Customize UI Settings:**
```python
class UI:
    PORT = 8060                    # Change port
    TIMER_INTERVAL = 500           # Faster updates (500ms)
    COLORS = {
        'primary': '#007bff',      # Blue theme
        'success': '#28a745',      # Green
        'danger': '#dc3545'        # Red
    }
```

#### **Adjust Performance:**
```python
class Algorithms:
    MAX_LIVE_DATA_POINTS = 2000    # More data in memory
    
class Device:
    INERTIAL_SAMPLE_RATE = 200     # Lower sample rate for performance
```

#### **Custom Data Paths:**
```python
class Paths:
    IMU_POSITIONS_DIR = PROJECT_ROOT / "my_custom_output"
    OFFLINE_RESULTS_DIR = PROJECT_ROOT / "my_results"
```

### **🔧 Configuration Categories**

| Category | Purpose | Example Settings |
|----------|---------|------------------|
| **Algorithms** | Algorithm selection and parameters | Default algorithm, queue sizes, CSV format |
| **Paths** | File and directory locations | Output directories, algorithm paths |
| **UI** | Interface appearance and behavior | Colors, timers, plot dimensions |
| **Device** | X-IMU3 connection settings | Sample rates, timeouts, gravity |
| **DataProcessing** | Performance and file handling | Memory limits, chunk sizes |
| **Compass** | Compass widget settings | Size, colors, calibration |

### **🎯 Common Customizations**

#### **For Development:**
```python
class UI:
    DEBUG_MODE = True              # Enable debug output
    TIMER_INTERVAL = 200           # Very fast updates
    
class Logging:
    VERBOSE_LOGGING = True         # Detailed console output
    SHOW_DATA_UPDATES = True       # Show real-time data flow
```

#### **For Production:**
```python
class UI:
    DEBUG_MODE = False             # Clean output
    PORT = 80                      # Standard web port
    HOST = "0.0.0.0"              # Accept external connections
    
class DataProcessing:
    MAX_FILE_SIZE_MB = 50          # Limit file sizes
```

#### **For Research:**
```python
class Advanced:
    ENABLE_ALGORITHM_COMPARISON = True    # Show comparison features
    ENABLE_DEBUG_PANEL = True             # Development tools
    SHOW_PERFORMANCE_METRICS = True       # Performance monitoring
```

### **📖 Complete Configuration Documentation**

For detailed configuration guide with all options and examples:
**📚 [Complete Configuration Guide](config/README.md)**

### **🔄 Runtime Configuration**

You can also modify some settings at runtime:

```python
# In your code or Python console
from config import algorithms, ui, paths

# Change algorithm without restart
algorithms.DEFAULT_ALGORITHM = "real_time_v3"

# Modify UI settings
ui.TIMER_INTERVAL = 1000

# Check current settings
print(f"Current algorithm: {algorithms.DEFAULT_ALGORITHM}")
print(f"Output directory: {paths.IMU_POSITIONS_DIR}")
```

---

**Need help?** Check the main project README for setup and dependencies.