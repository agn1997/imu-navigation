# Air Navigator – Real-Time Position Estimation with x-IMU3

This repository contains a **minimal real-time processing pipeline** that reads raw inertial data from an [x-IMU3](https://github.com/xioTechnologies/x-IMU3-Software) sensor, performs on-device attitude heading reference system (AHRS) fusion, integrates specific force to obtain velocity & position, and streams the resulting positions to CSV in real-time.

The core logic lives in [`real_time.py`](device_listener/real_time.py).  The script can be used as a standalone demo, a starting point for your own projects, or a reference for integrating x-IMU3 with Python data-processing stacks such as *NumPy* & *SciPy*.

> ℹ️  **Why another example?**  x-io Technologies provide official examples in the  
> [`Examples/Python`](https://github.com/xioTechnologies/x-IMU3-Software/tree/main/Examples/Python) directory of the upstream repository.  The version here is tailored for *Air Navigator* – it focuses on step-wise dead-reckoning and file logging, making it easy to prototype pedestrian navigation or activity-tracking algorithms.

---

## Table of Contents
1. Installation
2. Running the demo
3. Output format
4. How it works
5. Project structure
6. Troubleshooting
7. Documentation Index

---

## 1&nbsp;· Installation

```bash
# 1. Clone the repository
$ git clone https://github.com/your-org/air-navigator.git
$ cd air-navigator

# 2. Create a virtual-env (recommended)
$ python -m venv .venv && source .venv/bin/activate

# 3. Install Python dependencies
$ pip install -r requirements.txt
```

`requirements.txt` lists the following runtime dependencies:

* `ximu3` – Python bindings for the x-IMU3 C API (installed from PyPI)
* `imufusion` – Open-source AHRS library by x-io Technologies
* `numpy`, `scipy` – numerical routines & interpolation

> **USB drivers**  
> On Windows you may need the *x-IMU3 USB* driver.  macOS & Linux work out of the box.

---

## 2&nbsp;· Running the demo

### Direct Algorithm Execution
1. Connect an x-IMU3 via USB and power it on.
2. Run a specific algorithm:

```bash
$ python device_listener/real_time.py
$ python device_listener/real_time_new_alg.py
$ python device_listener/real_time_v2.py
```

### Demo Mode (No Hardware Required)
Test the visualization without hardware using CSV playback:

```bash
# The UI automatically includes demo_csv_playback algorithm
$ python UI/imu_visualizer.py
# Select "Demo CSV Playback" from the algorithm dropdown
```

**Demo Features**:
- **CSV file playback**: Simulates real-time IMU data from `demo_data/2025-08-05_13-34-11_RealTimeV2_positions.csv`
- **Adaptive arrows**: Direction indicators that scale with zoom level  
- **Auto-follow mode**: Camera automatically follows the moving position
- **Map overlay calibration**: Pin point feature for real-world map alignment
- **Satellite background**: Live trajectory overlay on satellite imagery
- **Configurable visualization**: Adjust arrow size, window size, and trail length
- **Professional logging**: Structured log output with configurable levels

### Real-time Visualization Interface
For interactive algorithm selection and live visualization:

```bash
# 1. Activate virtual environment (recommended)
$ source .venv/bin/activate

# 2. Launch the real-time UI
$ python UI/imu_visualizer.py
```

**Access**: http://localhost:8055 (configurable in `UI/config/config.py`)

**Features**:
- Interactive algorithm selection from dropdown
- Real-time 2D trajectory visualization with adaptive arrows
- **Demo Mode**: CSV playback simulation for testing without hardware
- **🗺️ Pin Point Calibration**: Real-world map alignment with two-point calibration
- **🛰️ Satellite Map Overlay**: Live trajectory overlay on GeoTIFF satellite imagery
- **📍 Map Preview Panel**: Real-time preview with pre-configured reference points
- Compass widget with heading display and calibration
- Start/Stop controls for data collection sessions
- Live position tracking with configurable update rates
- Historical data viewing ("Show Last Results")
- Configurable algorithms, paths, and UI settings
- **Adaptive arrow visualization** that scales with zoom level
- **Professional logging system** with configurable output

### Offline Analysis Tools
For advanced analysis of previously collected data:

```bash
$ python offline_ui/offline_visualizer.py
```
Access at http://localhost:8051

The script automatically scans for USB devices (falls back to Bluetooth), opens the first one it finds, and begins logging. When motion is detected, position estimates are appended to a time-stamped CSV file inside `IMU_positions_exp/`.

### Offline Processing Workflow
For processing raw microSD data through existing algorithms:

```bash
$ python utils/offline_processor.py
```

This batch-processes raw data through all available algorithms for comparison and analysis.

### Configuration and Customization

The Air Navigator system uses a centralized configuration system for easy customization:

```bash
# All configuration is in UI/config/config.py
$ nano UI/config/config.py
```

**Key Configurable Settings:**

**🔧 Algorithm Selection:**
```python
# Change default startup algorithm
algorithms.DEFAULT_ALGORITHM = "real_time_new_alg"

# Add new algorithms to available list
algorithms.AVAILABLE_ALGORITHMS["my_algorithm"] = {
    "module_name": "my_algorithm",
    "display_name": "My Custom Algorithm",
    "description": "Custom motion detection approach",
    "file_path": "my_algorithm.py"
}
```

**📁 Data Paths:**
```python
# Customize output directories
paths.IMU_POSITIONS_DIR = PROJECT_ROOT / "custom_output"
paths.OFFLINE_RESULTS_DIR = PROJECT_ROOT / "custom_results"
```

**🎨 UI Customization:**
```python
# Change port and appearance
ui.PORT = 8060
ui.COLORS['primary'] = '#007bff'  # Blue theme
ui.TIMER_INTERVAL = 500           # Faster updates

# Adaptive arrow visualization
ui.ARROW_ADAPTIVE = True           # Enable adaptive sizing
ui.ARROW_SCALE_FACTOR = 0.08       # Arrow size as % of window
ui.FOLLOW_WINDOW_SIZE = 50.0       # Auto-follow window (meters)

# Map overlay and calibration
map_preview.MAP_IMAGE_PATH = "demo_data/Cinema_City_Glilot_Parking_Lot.tif"
map_preview.MAP_POINT_A = {'x': 670261.6, 'y': 3558248.8, 'label': 'Point A'}
map_preview.MAP_POINT_B = {'x': 670242.6, 'y': 3558259.8, 'label': 'Point B'}
```

**📡 Device Settings:**
```python
# Adjust IMU parameters
device.INERTIAL_SAMPLE_RATE = 200    # Lower sample rate
device.CONNECTION_TIMEOUT = 15.0     # Longer timeout
device.GRAVITY_CONSTANT = 9.80665    # Local gravity
```

**🎬 Demo Mode:**
```python
# Demo CSV playback (no hardware required)
algorithms.DEFAULT_ALGORITHM = "demo_csv_playback"
```

**📝 Logging System:**
```python
# Professional structured logging
logging.LOG_LEVEL = "INFO"         # DEBUG, INFO, WARNING, ERROR
logging.ENABLE_CONSOLE_LOGGING = True
logging.ENABLE_FILE_LOGGING = False
logging.DEBUG_ARROW_SIZING = False  # Show arrow calculations
```

**For complete configuration guide, see: [`UI/config/README.md`](UI/config/README.md)**

### Keyboard / Signal controls

| Action | Windows | macOS / Linux |
|--------|---------|---------------|
| Pause / resume recording | `Ctrl-Break` | `kill -USR1 <pid>` |
| Stop & exit | `Ctrl-C` | `Ctrl-C` or `kill -INT <pid>` |

Notes:
1. **Pause** keeps the device streaming but discards data until resumed.
2. **Stop** closes the connection, flushes the CSV file, and terminates the process.


---

## 3&nbsp;· Output format

CSV headline:

| Column | Description                        |
|--------|------------------------------------|
| `Time from start [s]` | Monotonic time, seconds since script start |
| `X [m]`, `Y [m]`, `Z [m]` | Position in **North-West-Up (NWU)** earth frame |

Example rows:

```
0.025,0.0031,-0.0022,0.0004
0.050,0.0060,-0.0039,0.0008
```

One row is written every ~0.2 s (5 Hz), controlled by the `for i in range(0, len(data), 80)` down-sampling step.

---

## 4&nbsp;· How it works (high-level)

1. **USB Connection** – The script discovers USB ports using `ximu3.PortScanner` and opens the first device.
2. **Callbacks** – Two listeners are registered:
   * `inertial_callback` processes each accelerometer/gyroscope packet (~400 Hz)
   * `quaternion_callback` is triggered at ~50 Hz
3. **AHRS Fusion** – Raw gyro data is bias-corrected with `imufusion.Offset`, then fused with the accelerometer in `imufusion.Ahrs.update_no_magnetometer` to obtain an orientation quaternion.
4. **Earth-frame acceleration** – The library provides `ahrs.earth_acceleration`, already compensated for gravity.
5. **Step segmentation** – The script detects motion using an acceleration magnitude threshold (3 m s⁻²).  Spans of motion are buffered in `main_queue`; still periods in `queue40`.
6. **Integration** – For each motion segment, linear acceleration is double-integrated:  
   `acc ⟶ velocity ⟶ position`, with a simple linear drift-removal scheme.
7. **Logging** – Positions are decimated to 5 Hz and queued.  The quaternion callback flushes the queue to disk.

---

## 5&nbsp;· Project structure

```
air-navigator/
├── device_listener/          # Core IMU algorithms
│   ├── real_time.py         # Original algorithm (single threshold)
│   ├── real_time_new_alg.py # Enhanced algorithm (dual thresholds)
│   ├── real_time_v2.py      # Algorithm variant v2
│   ├── real_time_v3.py      # Algorithm variant v3
│   └── old/                 # Legacy implementations
├── UI/                      # Real-time visualization interface
│   ├── imu_visualizer.py    # Main real-time visualizer
│   ├── algorithm_manager.py # Algorithm execution management
│   ├── layout_components.py # UI components and styling
│   └── components/          # Reusable UI components
├── offline_ui/              # Advanced offline analysis tools
│   ├── offline_visualizer.py # Satellite overlay visualizer
│   └── Cinema_City_Glilot_Parking_Lot.tif # Sample GeoTIFF
├── utils/                   # Processing and analysis utilities
│   ├── offline_processor.py # Batch processor for raw data
│   ├── compare_algorithms.py # Algorithm comparison tools
│   └── quick_compare.py     # Simple comparison utility
├── build.py                 # Windows executable build script
├── requirements.txt         # Python dependencies
├── IMU_positions_exp/       # Real-time data output folder
├── offline_results/         # Batch processing output folder
└── raw_data/               # Raw microSD data storage
```

---

## 6&nbsp;· Troubleshooting & FAQ

* **"No USB connections available"** – Ensure the x-IMU3 is powered and the correct USB-C data cable is used.
* **Permission denied (Linux/macOS)** – Add the user to the *dialout* group or use `sudo`.
* **Drift or inaccurate position** – Pedestrian dead-reckoning from pure IMU data accumulates error quickly.  Consider Zero-Velocity Updates (ZUPT) or additional sensors.

---

## 7 · Live 3D IMU Trajectory Viewer

A lightweight web dashboard for real-time visualisation of the CSV files generated by `real_time.py`.

### 7.1 Files

| File | Purpose |
|------|---------|
| `imu_data_simulator.py` | **Viewer** – Dash + Plotly web app that plots the 3-D trajectory and auto-refreshes every 2 s. (Name historic: the roles are flipped.) |
| `imu_live_plot.py`      | **Simulator** – Appends random IMU-like rows to `IMU_positions_correction.csv` (handy for testing without hardware). |

### 7.2 Prerequisites

```bash
pip install dash plotly pandas
```

These are *optional*; core recording still works without them.

### 7.3 Quick start

1. Ensure a CSV called `IMU_positions_correction.csv` exists with header:
   ```csv
   Time from start[s],X[m],Y[m],Z[m]
   ```
   `real_time.py` can stream to this file, or run the simulator below.

2. In terminal 1 start the simulator (optional):
   ```bash
   python imu_live_plot.py
   ```
3. In terminal 2 launch the viewer:
   ```bash
   python imu_data_simulator.py
   ```
   Your default browser should open at <http://localhost:8050> showing a live-updating 3-D plot. The viewer preserves your zoom/rotation between refreshes.

---

## 7&nbsp;· Documentation Index

### **📚 Core Documentation**
- **[Main README](README.md)** - This file: overview, installation, basic usage
- **[Configuration Guide](UI/config/README.md)** - Complete configuration system documentation
- **[Map Calibration Guide](MAP_CALIBRATION_GUIDE.md)** - Comprehensive pin point calibration and satellite overlay guide
- **[Build Setup](BUILD_SETUP.md)** - Windows executable build guide
- **[Algorithm Development](ADDING_NEW_ALGORITHMS.md)** - Comprehensive guide for adding new algorithms
- **[Technical Improvements](IMPROVEMENTS.md)** - Performance optimizations and change log

### **🔧 Component Documentation**
- **[Core Algorithms](device_listener/README.md)** - IMU processing algorithms documentation
- **[Real-time UI](UI/README.md)** - Live visualization interface guide
- **[Offline Analysis](offline_ui/README.md)** - Advanced analysis tools overview
- **[Offline Visualizer Details](offline_ui/OFFLINE_VISUALIZER_README.md)** - Satellite overlay technical guide
- **[Utils & Analysis](utils/README.md)** - Processing and comparison tools
- **[Offline Processor](utils/README_offline_processor.md)** - Batch processing documentation

### **🚀 Quick Start Guides**
| Component | Purpose | Documentation |
|-----------|---------|---------------|
| **Algorithm execution** | Direct IMU processing | [device_listener/README.md](device_listener/README.md) |
| **Real-time visualization** | Live data collection | [UI/README.md](UI/README.md) |
| **Map calibration & overlay** | Satellite imagery alignment | [MAP_CALIBRATION_GUIDE.md](MAP_CALIBRATION_GUIDE.md) |
| **Configuration system** | Customize all settings | [UI/config/README.md](UI/config/README.md) |
| **Offline analysis** | Advanced trajectory study | [offline_ui/README.md](offline_ui/README.md) |
| **Batch processing** | Raw data processing | [utils/README_offline_processor.md](utils/README_offline_processor.md) |
| **Algorithm comparison** | Performance analysis | [utils/README.md](utils/README.md) |
| **Windows deployment** | Executable creation | [BUILD_SETUP.md](BUILD_SETUP.md) |
| **Algorithm development** | Adding new algorithms | [ADDING_NEW_ALGORITHMS.md](ADDING_NEW_ALGORITHMS.md) |

---

## Acknowledgements

This project uses the excellent open-source libraries published by x-io Technologies under the MIT licence.
