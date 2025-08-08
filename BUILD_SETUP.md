# IMU Visualizer - Build Setup Guide

## 🚀 Quick Start

**Building the Windows executable is now super simple:**

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Build the executable  
python build.py

# 3. Done! Your executable is in IMU_Visualizer/
```

## 📋 What's Included

### Your `requirements.txt` contains everything needed:
- ✅ **Core IMU libraries** (imufusion, ximu3)
- ✅ **Data processing** (numpy, pandas, scipy)  
- ✅ **Web interface** (dash, plotly)
- ✅ **Analysis tools** (matplotlib)
- ✅ **Build tools** (PyInstaller)

### Your `build.py` includes ALL fixes:
- ✅ **AsyncIO Windows compatibility** (hidden imports)
- ✅ **ResizeObserver JavaScript fixes** 
- ✅ **Data bundling** (device_listener + utils folders)
- ✅ **Cross-platform support** (Windows/macOS/Linux)

### Your `UI/imu_visualizer.py` has ALL features:
- ✅ **Modern browser zoom/pan** (Chrome 64+, Firefox 69+, Safari 13.1+)
- ✅ **Executable compatibility** (bundled file detection)
- ✅ **Configuration system** (centralized settings in `config/config.py`)
- ✅ **Algorithm auto-discovery** (from configuration)
- ✅ **Real-time updates** (configurable refresh rates)
- ✅ **Performance optimizations** (caching, layout fixes)
- ✅ **Customizable UI** (colors, ports, timing from config)

## 🎯 Build Output

**Your executable will:**
- 📦 **Work standalone** on any Windows 10+ system  
- 🌐 **Enable zoom/pan** on modern browsers
- ⚡ **Show real-time IMU data** with configurable algorithms
- 📊 **Display interactive graphs** with customizable appearance
- 🛡️ **Never crash** from JavaScript/AsyncIO errors
- ⚙️ **Use configuration system** for easy customization

## 📁 Repository Structure

```
air-navigator/
├── UI/                      # Real-time visualization interface
│   ├── imu_visualizer.py   # 🌟 Complete app (all fixes)
│   ├── algorithm_manager.py # Algorithm execution management
│   ├── layout_components.py # UI components and styling
│   ├── config/             # ⚙️ Configuration system
│   │   ├── config.py       # Centralized settings
│   │   └── README.md       # Configuration guide
│   └── components/         # Reusable UI components
├── offline_ui/             # Advanced offline analysis tools
│   └── offline_visualizer.py # Satellite overlay visualizer
├── device_listener/        # Core IMU algorithms
│   ├── real_time.py       # Original algorithm
│   ├── real_time_new_alg.py # Enhanced algorithm
│   └── real_time_v*.py    # Algorithm variants
├── utils/                  # Processing and analysis tools
│   ├── offline_processor.py # Batch processor
│   ├── compare_algorithms.py # Algorithm comparison
│   └── old/               # Development files (ignored by git)
├── build.py               # 🚀 Simple build script
├── requirements.txt       # 📦 All dependencies
└── .gitignore             # 🚫 Excludes build artifacts
```

## 🔧 Build Details

### Hidden Imports (for Windows compatibility):
```python
"asyncio", "asyncio.windows_events", "asyncio.windows_utils",
"asyncio.selector_events", "asyncio.proactor_events"
```

### Data Bundling:
```python
"--add-data", "device_listener;device_listener",
"--add-data", "utils;utils"
```

### Modern Browser Features:
```python
config={
    "staticPlot": False,      # Interactive mode
    "responsive": True,       # Responsive design
    "scrollZoom": True,       # Mouse wheel zoom
    "doubleClick": "autosize" # Double-click zoom
}
```

## 🧪 Testing

**After building, test these features:**
1. **Real-time visualization** - Start data collection
2. **Zoom/pan** - Mouse wheel and drag in graphs
3. **Multiple algorithms** - Run shared algorithms simultaneously
4. **Historical data** - Use "Show Last Results"
5. **Browser compatibility** - Test on Chrome, Firefox, Safari

## ⚙️ Configuration Before Building

**Customize your executable by editing `UI/config/config.py`:**

```python
# Change default port
class UI:
    PORT = 8080  # Custom port for your environment

# Set default algorithm
class Algorithms:
    DEFAULT_ALGORITHM = "real_time_new_alg"  # Enhanced algorithm

# Customize appearance
class UI:
    COLORS = {
        'primary': '#007bff',  # Company blue
        'success': '#28a745',  # Green
        'danger': '#dc3545'    # Red
    }
```

**Configuration is bundled with the executable** - your settings will be preserved!

## 🛠️ Troubleshooting

### If build fails:
```bash
pip install --upgrade pip
pip install -r requirements.txt
python build.py
```

### If executable errors:
- Check Windows Defender/antivirus settings
- Run as Administrator once
- Ensure Python is in system PATH

### If graphs don't zoom:
- Verify browser version (Chrome 64+, Firefox 69+, Safari 13.1+)
- Check browser console for JavaScript errors
- Try different browser

## 📈 Performance

**Expected executable size:** ~200-500MB (includes Python runtime + all dependencies)
**Startup time:** 3-10 seconds (first run may be slower due to Windows security scan)
**Memory usage:** ~100-300MB (depends on data volume)

## 🎉 Success Indicators

**Your build is successful when:**
- ✅ No PyInstaller errors during build
- ✅ IMU_Visualizer/ folder created with executable
- ✅ Executable starts and opens browser
- ✅ Web interface loads without JavaScript errors
- ✅ Algorithms can be selected and started
- ✅ Real-time graphs display and update
- ✅ Zoom/pan works on modern browsers

---

**You're all set! Just run `python build.py` and you'll get a production-ready Windows executable with all our improvements.** 🚀