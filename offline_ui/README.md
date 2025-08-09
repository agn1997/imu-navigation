# Air Navigator - Offline Analysis Interface

This directory contains advanced visualization tools for analyzing previously collected IMU trajectory data.

## 🎯 Purpose

The **Offline Analysis Interface** is designed for post-processing analysis of IMU data collected by the Air Navigator system. Unlike the real-time interface, this tool focuses on detailed analysis, algorithm comparison, and geospatial visualization.

## 🚀 Main Tool: `offline_visualizer.py`

### **Advanced Offline Data Analyzer**

A sophisticated web-based dashboard for analyzing IMU trajectory data with satellite overlay capabilities.

```bash
python offline_ui/offline_visualizer.py
```
**Access**: http://localhost:8051

## 🌟 Key Features

### **🗺️ Satellite Overlay (Advanced Analysis)**
- **GeoTIFF Support**: Automatic coordinate extraction from geospatially-aware images
- **Standard Image Support**: PNG/JPG with manual coordinate input  
- **Two-point Calibration**: Precise trajectory-to-real-world mapping
- **UTM Coordinate System**: Professional-grade geospatial accuracy
- **Real-time Coordinate Display**: Live transformation feedback

> **💡 Note**: For real-time map calibration during live data collection, see the **[Real-time UI Map Calibration](../UI/README.md#🗺️-pin-point-calibration--map-overlay)** and **[Map Calibration Guide](../MAP_CALIBRATION_GUIDE.md)**.

### **📊 Advanced File Management**
- **Intelligent File Discovery**: Automatically finds and categorizes trajectory files
- **Rich Metadata Display**: File size, point count, timestamps, algorithm type
- **Algorithm Filtering**: Focus on specific algorithm results
- **Batch Analysis**: Compare multiple sessions and algorithms

### **🎨 Visualization Options**
- **2D/3D Trajectory Plots**: Interactive position tracking
- **Time-series Analysis**: Detailed coordinate progression
- **Algorithm Comparison**: Side-by-side performance evaluation
- **Export Capabilities**: Save analysis results

## 🗂️ File Structure

```
offline_ui/
├── offline_visualizer.py              # Main application
├── OFFLINE_VISUALIZER_README.md       # Detailed documentation
├── Cinema_City_Glilot_Parking_Lot.tif # Sample GeoTIFF for testing
└── README.md                          # This file
```

## 📋 Typical Workflow

### **1. Data Preparation**
- Collect data using real-time interface (`UI/imu_visualizer.py`)
- Process raw microSD data with offline processor (`utils/offline_processor.py`)
- Files automatically discovered from `offline_results/` and `IMU_positions_exp/`

### **2. Basic Analysis**
- Launch offline visualizer
- Select trajectory file from dropdown
- Choose 2D or 3D visualization
- Analyze trajectory patterns and characteristics

### **3. Satellite Overlay Analysis**
- Switch to "Satellite Overlay" tab
- Upload GeoTIFF or standard image of area
- Select 2 calibration points from trajectory
- Set corresponding real-world coordinates
- View trajectory overlaid on satellite imagery

### **4. Algorithm Comparison**
- Use file filtering to focus on specific algorithms
- Compare trajectories from same session processed with different algorithms
- Analyze accuracy differences and performance characteristics

## 🛠️ Technical Implementation

### **Coordinate Transformation**
- **Normalized proportional mapping** preserves trajectory shape
- **UTM coordinate system** for real-world accuracy
- **Two-point calibration** ensures precise geospatial alignment
- **Linear scaling** maintains relative distances and proportions

### **Image Processing**
- **Automatic resizing** for large images (>10MP optimized)
- **GeoTIFF metadata extraction** with coordinate system detection
- **Base64 encoding** for web interface compatibility
- **High-quality resampling** maintains image clarity

### **Data Pipeline**
```
CSV Files → Metadata Extraction → Trajectory Processing → Coordinate Transformation → Visualization
```

## 🔧 Dependencies

The offline visualizer requires additional packages beyond the core system:

```bash
# Geospatial processing
pip install rasterio pyproj

# Image processing  
pip install Pillow

# Core visualization (already included)
# dash, plotly, pandas, numpy
```

## 📊 Supported Data Sources

### **Automatic Discovery**
- **Offline Results**: `../offline_results/` - Batch processed data
- **Real-time Sessions**: `../IMU_positions_exp/` - Live collection data
- **Algorithm Types**: RealTime, RealTimeNewAlg, and variants

### **File Format**
```csv
Time from start[s],X[m],Y[m],Z[m]
0.025,0.0031,-0.0022,0.0004
0.050,0.0060,-0.0039,0.0008
```

### **Metadata Recognition**
- **Algorithm parsing** from filename patterns
- **Timestamp extraction** for chronological sorting
- **File size and point counting** for performance optimization
- **Session grouping** for comparative analysis

## 🎯 Use Cases

### **Research & Development**
- **Algorithm validation** against real-world trajectories
- **Performance comparison** between processing approaches
- **Accuracy assessment** using satellite imagery overlay
- **Publication-quality visualizations** for research papers

### **Field Analysis**
- **Route verification** against known paths and infrastructure  
- **Navigation accuracy** assessment in different environments
- **Motion pattern analysis** and walking behavior studies
- **Error characterization** and algorithm improvement

### **System Validation**
- **Ground truth comparison** using satellite overlay
- **Multi-session analysis** for consistency verification
- **Cross-algorithm validation** on identical datasets
- **Quality assurance** for data collection sessions

## 🔗 Integration with Air Navigator Ecosystem

### **Data Flow**
```
Real-time Collection → Raw Data → Offline Processing → Advanced Analysis
     (UI/)              (raw_data/)    (utils/)         (offline_ui/)
```

### **Cross-component Usage**
- **Complementary to real-time UI**: Different analysis focus
- **Enhanced by offline processor**: Batch comparison capabilities
- **Integrated with comparison tools**: Statistical analysis workflow
- **Compatible with all algorithms**: Universal trajectory format

## 💡 Pro Tips

### **Satellite Overlay Best Practices**
- **Choose distinctive landmarks** for calibration points (buildings, intersections)
- **Select well-separated points** for better transformation accuracy
- **Use GeoTIFF when available** for automatic coordinate extraction
- **Verify scale factors** seem reasonable for your geographic area

### **Analysis Workflow**
- **Start with basic plots** to verify trajectory sanity
- **Use algorithm filtering** to focus comparison
- **Check file metadata** before loading large datasets  
- **Save screenshots** of interesting analysis results
- **Cross-reference** with statistical comparison tools

### **Performance Optimization**
- **Large images are auto-resized** for optimal performance
- **Filter by algorithm** to reduce data loading
- **Use reasonable trajectory sizes** (<10k points for best performance)
- **Check browser console** for detailed transformation information

---

**For detailed technical documentation, see `OFFLINE_VISUALIZER_README.md`**

**For satellite overlay implementation details, coordinate systems, and troubleshooting, refer to the comprehensive documentation.**
