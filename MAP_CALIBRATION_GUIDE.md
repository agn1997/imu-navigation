# Air Navigator - Map Calibration & Satellite Overlay Guide

This comprehensive guide explains how to use the **Pin Point Calibration** and **Satellite Map Overlay** features in the Air Navigator real-time UI.

---

## 🎯 Overview

The Air Navigator now includes advanced real-world mapping capabilities that allow you to overlay your trajectory data on satellite imagery with precise geospatial accuracy. This is achieved through a user-friendly **two-point calibration system**.

### **✨ Key Features**
- 🗺️ **GeoTIFF Satellite Integration**: Automatic coordinate extraction from geospatially-aware images
- 📍 **Pin Point Calibration**: Interactive two-point real-world alignment
- 🛰️ **UTM Coordinate System**: Professional-grade mapping accuracy  
- 📱 **Map Preview Panel**: Real-time preview with reference points
- 🎯 **Live Transformation**: Real-time coordinate conversion and overlay
- ⚡ **Performance Optimized**: Advanced caching for smooth real-time operation

---

## 🚀 Quick Start

### **Step 1: Launch the Application**
```bash
# Activate virtual environment
source .venv/bin/activate

# Launch real-time UI
python UI/imu_visualizer.py
```

### **Step 2: Verify Map Preview**
- Look at the **"🗺️ Map Preview"** panel on the right side
- You should see a satellite image with two colored markers:
  - 🟢 **Green Point A** - First calibration location
  - 🔴 **Red Point B** - Second calibration location

### **Step 3: Start Data Collection**
- Select your desired algorithm from the dropdown
- Begin walking and collecting trajectory data as normal
- The **"📍 Positioning"** panel shows your current distance and pin point controls

### **Step 4: Pin Point Calibration**
1. **Walk to Point A**: Navigate to the location shown by the green marker in the map preview
2. **Pin Point A**: Press the **"Pin Point A"** button when you reach the location
3. **Walk to Point B**: Navigate to the location shown by the red marker
4. **Pin Point B**: Press the **"Pin Point B"** button when you reach the location
5. **View Results**: The satellite map automatically appears as background with your trajectory perfectly overlaid

### **Step 5: Continue or Reset**
- **Continue Walking**: Your trajectory remains aligned with the satellite imagery
- **Reset Calibration**: Press **"Reset"** to start the calibration process over

---

## 🔧 Configuration Setup

### **Default Configuration**

The system comes pre-configured with the **Cinema City Glilot Parking Lot** demo location:

```python
# Located in UI/config/config.py
class MapPreview:
    # Satellite image file
    MAP_IMAGE_PATH = pathlib.Path("demo_data/Cinema_City_Glilot_Parking_Lot.tif")
    
    # UTM Zone 36N coordinates (Israel)
    MAP_POINT_A = {
        'x': 670261.6,         # UTM Easting (meters)
        'y': 3558248.8,        # UTM Northing (meters)
        'label': 'Point A'
    }
    
    MAP_POINT_B = {
        'x': 670242.6,         # UTM Easting (meters)
        'y': 3558259.8,        # UTM Northing (meters)
        'label': 'Point B'
    }
```

### **Customizing for Your Location**

To use your own map and reference points:

#### **1. Prepare Your GeoTIFF**
- Obtain a GeoTIFF satellite image of your area
- Ensure it contains proper geospatial metadata (UTM coordinates)
- Place the file in the `demo_data/` directory or specify full path

#### **2. Find UTM Coordinates**
You can find UTM coordinates using:
- **Online converters**: Convert lat/long to UTM
- **QGIS**: Professional GIS software with coordinate display
- **Google Earth**: Enable UTM coordinate display
- **GPS devices**: Many support UTM coordinate display

#### **3. Update Configuration**
```python
# Edit UI/config/config.py
class MapPreview:
    # Your custom satellite image
    MAP_IMAGE_PATH = pathlib.Path("demo_data/your_location.tif")
    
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

#### **4. Customize Visual Appearance**
```python
class MapPreview:
    # Preview panel dimensions
    MAP_PREVIEW_WIDTH = 250       # Width in pixels
    MAP_PREVIEW_HEIGHT = 200      # Height in pixels
    
    # Marker and color settings
    POINT_MARKER_SIZE = 10        # Reference point size
    TRAJECTORY_COLOR = "#007bff"  # Trajectory color (blue)
    POINT_A_COLOR = "#28a745"     # Point A color (green)
    POINT_B_COLOR = "#dc3545"     # Point B color (red)
```

---

## 🎯 Calibration Workflow Details

### **Pre-Calibration Setup**

Before starting your calibration session:

1. **Choose Good Reference Points**:
   - **Visible landmarks**: Corners of buildings, intersections, distinctive features
   - **Accessible locations**: Ensure you can safely walk to both points
   - **Appropriate distance**: 10-50 meters apart works well for most applications
   - **Clear in satellite imagery**: Points should be clearly identifiable in the image

2. **Verify Map Preview**:
   - Check that both reference points are visible in the map preview panel
   - Ensure the satellite image covers your intended walking area
   - Confirm the markers align with recognizable features

### **During Calibration**

#### **Pin Point A Process**
1. **Navigate to Location**: Walk to the exact location shown by the green marker
2. **Verify Position**: Use visual landmarks to confirm you're at the right spot
3. **Capture Point**: Press **"Pin Point A"** button
4. **Visual Feedback**: The button text changes to **"Pin Point B"**
5. **Status Update**: Your trajectory coordinates are displayed in the positioning panel

#### **Pin Point B Process**
1. **Navigate to Location**: Walk to the exact location shown by the red marker
2. **Verify Position**: Again, use visual landmarks for accuracy
3. **Capture Point**: Press **"Pin Point B"** button
4. **Automatic Calibration**: The system immediately processes the calibration
5. **Map Overlay**: Satellite background appears with your trajectory overlaid

### **Post-Calibration Operation**

Once calibrated, the system operates in **Map Mode**:

- **Satellite Background**: Your trajectory is overlaid on the satellite image
- **Real-time Updates**: New trajectory points automatically appear in the correct location
- **UTM Coordinates**: All positioning is in real-world UTM coordinates
- **Auto-follow Mode**: Camera automatically centers on your current location
- **Performance Optimized**: Caching ensures smooth real-time operation

---

## 🛠️ Technical Details

### **Coordinate Systems**

The Air Navigator mapping system uses several coordinate systems:

1. **Trajectory Coordinates**: Relative to starting position (meters from start)
2. **UTM Coordinates**: Universal Transverse Mercator (real-world meters)
3. **Pixel Coordinates**: Image coordinates for display purposes

### **Transformation Algorithm**

The system uses a **linear mapping algorithm** with the following steps:

1. **Vector Calculation**: Compute vectors between calibration points in both coordinate systems
2. **Scale Factor**: Calculate the scale factor based on distance ratios
3. **Linear Transformation**: Apply scaling and translation to all trajectory points
4. **Perpendicular Offset**: Maintain trajectory shape accuracy for non-linear paths

### **Performance Optimizations**

- **Image Caching**: Satellite images are loaded and processed only once
- **Bounds Caching**: GeoTIFF coordinate extraction is cached globally
- **Transformation Caching**: Coordinate transformations are cached and invalidated intelligently
- **Memory Management**: Large images are resized appropriately for display

### **Error Handling**

The system includes robust error handling:

- **Missing Dependencies**: Graceful fallback if `rasterio` is not installed
- **Invalid GeoTIFF**: Clear error messages for corrupted or invalid files
- **Coordinate Validation**: Verification of UTM coordinate validity
- **Transformation Errors**: Fallback to trajectory-only mode if calibration fails

---

## 📊 Use Cases & Applications

### **Research & Development**
- **Algorithm Testing**: Compare algorithms with real-world ground truth
- **Accuracy Assessment**: Measure positioning accuracy against known locations
- **Performance Analysis**: Evaluate different IMU processing approaches

### **Field Work & Surveying**
- **Site Documentation**: Document walking paths during site visits
- **Area Coverage**: Verify complete coverage of survey areas
- **Route Planning**: Plan efficient walking routes for data collection

### **Educational & Demonstration**
- **System Demonstrations**: Show real-world accuracy to stakeholders
- **Research Presentations**: Professional visualization for academic presentations
- **Training**: Teach IMU processing concepts with visual feedback

### **Navigation Applications**
- **Indoor-Outdoor Transition**: Bridge GPS and IMU navigation systems
- **Emergency Services**: Document search patterns or incident response paths
- **Sports & Fitness**: Analyze walking/running patterns on mapped terrain

---

## 🔍 Troubleshooting

### **Map Preview Issues**

**Problem**: Map preview shows "Loading map..." but never loads
- **Solution**: Check that the GeoTIFF file exists and is readable
- **Verify**: File path in configuration is correct
- **Check**: File permissions allow reading

**Problem**: Reference points not visible or in wrong location
- **Solution**: Verify UTM coordinates match the image's coordinate system
- **Check**: Ensure coordinates are in the same UTM zone as the image
- **Update**: Use QGIS or similar tool to verify coordinate accuracy

### **Calibration Issues**

**Problem**: Satellite background doesn't appear after pinning both points
- **Check**: Browser console for error messages
- **Verify**: Both calibration points were captured successfully
- **Restart**: Try resetting calibration and pinning points again

**Problem**: Trajectory appears in wrong location on satellite image
- **Cause**: Mismatch between reference points and actual walking locations
- **Solution**: Reset calibration and ensure you walk to the exact locations shown in preview
- **Verify**: Reference coordinates in configuration are accurate

### **Performance Issues**

**Problem**: Slow or choppy real-time updates after calibration
- **Cause**: Large GeoTIFF file or insufficient caching
- **Solution**: Reduce image file size or restart application to reset caches
- **Check**: Available system memory

**Problem**: High CPU usage during map mode
- **Cause**: Inefficient coordinate transformations
- **Solution**: Ensure transformation caching is working properly
- **Debug**: Enable debug logging to identify bottlenecks

### **Configuration Issues**

**Problem**: Import errors when accessing map_preview configuration
- **Solution**: Ensure configuration updates were made correctly
- **Check**: Python syntax in config.py file
- **Restart**: Restart application after configuration changes

**Problem**: GeoTIFF format not supported
- **Solution**: Install required dependencies: `pip install rasterio`
- **Alternative**: Convert image to supported GeoTIFF format
- **Check**: Image contains proper geospatial metadata

---

## 📚 Related Documentation

- **[Main README](README.md)** - Overall system overview and setup
- **[Real-time UI Guide](UI/README.md)** - Complete real-time UI documentation
- **[Configuration System](UI/config/README.md)** - Detailed configuration guide
- **[Technical Improvements](IMPROVEMENTS.md)** - Change log and technical details
- **[Offline Analysis](offline_ui/README.md)** - Advanced offline analysis tools

---

## 🤝 Support & Contributions

### **Getting Help**
- Check the troubleshooting section above
- Review related documentation for context
- Enable debug logging for detailed error information

### **Contributing Improvements**
- Map calibration accuracy enhancements
- Additional coordinate system support
- Performance optimization suggestions
- New use case examples and documentation

### **Feature Requests**
- Multiple map support (switching between different locations)
- Advanced transformation algorithms (affine, polynomial)
- Integration with external mapping APIs
- Enhanced visualization features

---

**The Air Navigator map calibration system provides professional-grade geospatial accuracy for IMU trajectory visualization, making it perfect for research, field work, and demonstration applications!** 🚀🗺️
