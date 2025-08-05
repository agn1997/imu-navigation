# Air Navigator UI Tools

This folder contains two specialized visualization tools for different use cases:

## 🚀 Real-time Visualizer (`imu_visualizer.py`)

**Purpose**: Live IMU data collection and visualization with algorithm selection

**Features**:
- Real-time algorithm execution (RealTime, RealTimeNewAlg)  
- Live position tracking and visualization
- Start/Stop controls for data collection
- Basic historical data viewing
- 2D/3D plotting modes
- CSV data export

**Usage**:
```bash
python UI/imu_visualizer.py
```
**Access**: http://localhost:8050

**Best for**:
- Live IMU data collection sessions
- Real-time algorithm testing  
- Active position tracking
- Quick historical data checks

---

## 🗂️ Offline Data Viewer (`offline_visualizer.py`)

**Purpose**: Advanced analysis of previously processed IMU data

**Features**:
- Advanced file selection with detailed metadata
- Algorithm filtering (All, RealTime, RealTimeNewAlg)
- Rich file information (size, points, timestamps)
- Version comparison and summary tools
- Optimized for offline data analysis
- No real-time functionality (focused on analysis)

**Usage**:
```bash
python UI/offline_visualizer.py
```
**Access**: http://localhost:8051

**Best for**:
- Analyzing offline processing results
- Comparing algorithm performance
- Studying historical walking patterns
- Research and algorithm development

---

## 📊 Typical Workflow

1. **Collect Data**: Use `imu_visualizer.py` for live sessions
2. **Process Offline**: Use `utils/offline_processor.py` on raw data
3. **Analyze Results**: Use `offline_visualizer.py` for detailed analysis
4. **Compare Algorithms**: Filter and compare different approaches

---

## 🎯 File Organization

Both tools automatically discover data from:
- `offline_results/` - Processed offline data
- `UI/IMU_positions_exp/` - Real-time session data

## 💡 Pro Tips

- Run both tools simultaneously on different ports for live+analysis workflow
- Use offline viewer's filter options to focus on specific algorithms
- Check file metadata before loading large datasets
- Use the summary view to get quick overview of all available data

---

**Need help?** Check the main project README for setup and dependencies.