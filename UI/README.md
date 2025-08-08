# Air Navigator UI - Real-time Visualization

This folder contains the **real-time visualization interface** for live IMU data collection and algorithm testing.

## 🚀 Real-time Visualizer (`imu_visualizer.py`)

**Purpose**: Live IMU data collection and visualization with interactive algorithm selection

**Features**:
- **Real-time algorithm execution** with live algorithm switching
- **Live position tracking** and visualization (2D/3D)
- **Compass widget** with heading display and calibration
- **Start/Stop controls** for data collection sessions
- **Algorithm comparison** with side-by-side visualization
- **Historical data viewing** ("Show Last Results" feature)
- **CSV data export** with timestamped filenames
- **Modern browser support** with zoom/pan capabilities

**Usage**:
```bash
python UI/imu_visualizer.py
```
**Access**: http://localhost:8050

**Best for**:
- Live IMU data collection sessions
- Real-time algorithm testing and development
- Active position tracking during experiments
- Quick algorithm performance comparison
- Interactive sensor calibration

## 🏗️ Architecture Components

This UI is built with a modular architecture for maintainability:

### Core Components
- **`imu_visualizer.py`** - Main application with Dash callbacks
- **`algorithm_manager.py`** - Algorithm execution and state management
- **`layout_components.py`** - UI layout and styling components

### Supporting Modules  
- **`components/compass.py`** - Compass widget implementation
- **`templates/`** - Layout templates and styling utilities

---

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

---

**Need help?** Check the main project README for setup and dependencies.