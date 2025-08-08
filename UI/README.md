# Air Navigator UI - Real-time Visualization

This folder contains the **real-time visualization interface** for live IMU data collection and algorithm testing.

## 🚀 Real-time Visualizer (`imu_visualizer.py`)

**Purpose**: Live IMU data collection and visualization with interactive algorithm selection

**Features**:
- **Real-time algorithm execution** with live algorithm switching
- **Live position tracking** and visualization (2D trajectory)
- **Demo mode** with CSV playback simulation (no hardware required)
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

## 📊 Typical Real-time Workflow

1. **Start Collection**: Launch `imu_visualizer.py` and select algorithm
2. **Monitor Live Data**: Watch real-time position tracking and compass
3. **Collect Sessions**: Use Start/Stop controls for data collection  
4. **Quick Analysis**: Use "Show Last Results" for immediate feedback
5. **Compare Algorithms**: Switch between algorithms during sessions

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