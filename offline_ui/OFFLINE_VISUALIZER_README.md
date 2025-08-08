# Air Navigator Offline Visualizer

## Table of Contents
1. [Overview](#overview)
2. [Features](#features)
3. [Getting Started](#getting-started)
4. [Basic Trajectory Visualization](#basic-trajectory-visualization)
5. [Satellite Overlay Feature](#satellite-overlay-feature)
6. [Technical Implementation](#technical-implementation)
7. [Coordinate Systems & Transformations](#coordinate-systems--transformations)
8. [Code Architecture](#code-architecture)
9. [Troubleshooting](#troubleshooting)

## Overview

The Air Navigator Offline Visualizer is a web-based dashboard for analyzing and visualizing IMU (Inertial Measurement Unit) trajectory data collected by the Air Navigator system. It provides advanced features for overlaying trajectory data onto satellite images with precise coordinate mapping.

### What it's for:
- **Post-processing analysis** of IMU trajectory data from the Air Navigator real-time system
- **Geospatial visualization** by anchoring trajectories onto satellite imagery
- **Algorithm comparison** between different IMU processing approaches
- **Quality assessment** of trajectory accuracy and precision

## Features

### 🗺️ Basic Trajectory Visualization
- **2D/3D trajectory plots** with interactive controls
- **Multi-algorithm comparison** from different processing versions
- **Time-series analysis** with detailed coordinate data
- **Export capabilities** for further analysis

### 🛰️ Satellite Overlay (New!)
- **GeoTIFF support** with automatic coordinate extraction
- **PNG/JPG support** for standard satellite imagery
- **Two-point calibration** for precise trajectory-to-image mapping
- **Real-time coordinate display** and transformation
- **UTM coordinate system** integration

## Getting Started

### Prerequisites
```bash
# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Launch the Visualizer
```bash
python offline_ui/offline_visualizer.py
```
The interface will be available at `http://127.0.0.1:8051`

## Basic Trajectory Visualization

### 1. Select Trajectory File
- Use the dropdown to select from available `.csv` files in your data directory
- Files are automatically discovered from the historical data location

### 2. Choose Visualization Mode
- **2D Plot**: Top-down view showing X/Y coordinates
- **3D Plot**: Full 3D visualization including Z-axis (altitude/height)

### 3. Analyze Data
- **Interactive plots**: Zoom, pan, and rotate
- **Hover information**: Get precise coordinates for any point
- **Time correlation**: See how trajectory evolves over time

## Satellite Overlay Feature

### 🛰️ Supported Image Types

#### GeoTIFF Files (Recommended)
- **What they are**: Geospatially-aware TIFF images containing embedded coordinate system information
- **Coordinate systems**: UTM (Universal Transverse Mercator) zones
- **Automatic features**: 
  - UTM bounds extraction
  - Zone detection (e.g., UTM Zone 33N)
  - Coordinate auto-fill
  - Real-world scaling

#### Standard Images (PNG/JPG)
- **Use case**: When you have satellite imagery without embedded coordinates
- **Manual setup**: Requires manual UTM coordinate input
- **Flexibility**: Works with any image format

### 🎯 How to Use Satellite Overlay

#### Step 1: Upload Satellite Image
1. Switch to the **"Satellite Overlay"** tab
2. Click **"Upload Image"** and select your GeoTIFF, PNG, or JPG file
3. **Large images** are automatically resized for optimal performance
4. **GeoTIFF info** is automatically extracted and displayed

#### Step 2: Select Trajectory Points
1. **Click on the trajectory plot** to select 2 calibration points
2. Choose points that you can **easily identify** on the satellite image
3. Points appear as:
   - **Point A**: Red circle marker
   - **Point B**: Orange square marker
4. **Visual feedback** shows selection progress (e.g., "1/2 selected")

#### Step 3: Set Image Coordinates
1. **For GeoTIFF**: UTM coordinates are pre-filled at optimal default positions
2. **For PNG/JPG**: Enter UTM coordinates manually
3. **Adjust coordinates** using the text input fields:
   - **Point A**: X (Easting) and Y (Northing) 
   - **Point B**: X (Easting) and Y (Northing)
4. Points update **dynamically** as you change values

#### Step 4: View Final Overlay
The **bottom plot** shows your trajectory overlaid on the satellite image with:
- **Red trajectory path** showing your IMU data
- **Blue/Green calibration markers** showing Point A and Point B
- **Scale information** and transformation details

### 📍 Coordinate Selection Strategy

#### Choosing Good Calibration Points
1. **Distinctive features**: Select points at recognizable landmarks (buildings, intersections, etc.)
2. **Well-separated**: Choose points far apart for better accuracy
3. **Trajectory coverage**: Pick points that span your area of interest
4. **Clear visibility**: Ensure points are clearly visible on both trajectory and satellite image

#### Best Practices
```
✅ Good choices:
- Building corners
- Road intersections  
- Parking lot edges
- Bridge endpoints

❌ Avoid:
- Dense vegetation areas
- Unclear terrain features
- Points too close together
- Areas with poor image quality
```

## Technical Implementation

### 🔄 Coordinate Transformation Algorithm

The satellite overlay uses a **normalized proportional transformation** that maps trajectory coordinates to real-world UTM coordinates:

#### Core Algorithm
```python
# 1. Extract calibration points
traj_p1, traj_p2 = trajectory_calibration_points  
utm_p1, utm_p2 = user_selected_utm_points

# 2. Calculate ranges
traj_range = traj_p2 - traj_p1
utm_range = utm_p2 - utm_p1

# 3. Normalize trajectory positions
for each point in trajectory:
    # Calculate relative position (0.0 to 1.0)
    norm_x = (point.x - traj_p1.x) / traj_range.x
    norm_y = (point.y - traj_p1.y) / traj_range.y
    
    # Map to UTM space
    utm_x = utm_p1.x + norm_x * utm_range.x
    utm_y = utm_p1.y + norm_y * utm_range.y
```

#### Why This Approach Works
- **Linear scaling**: Preserves trajectory shape and proportions
- **No rotation artifacts**: Maintains directional relationships
- **Robust**: Works regardless of coordinate system differences
- **Intuitive**: Easy to understand and debug

### 🗺️ Coordinate System Pipeline

```
IMU Trajectory → Calibration → UTM Coordinates → Pixel Coordinates → Display
     (m)           Points         (m)              (px)           (screen)
```

#### Stage 1: IMU Trajectory
- **Input**: X, Y coordinates in meters from IMU processing
- **Reference**: Relative to trajectory starting point
- **Range**: Typically ±50m depending on movement

#### Stage 2: UTM Coordinates  
- **Transformation**: Normalized mapping using calibration points
- **Reference**: Real-world UTM coordinate system
- **Range**: 670,000+ Easting, 3,558,000+ Northing (example for Tel Aviv area)

#### Stage 3: Pixel Coordinates
- **Conversion**: UTM to image pixel space for display
- **Reference**: Top-left corner of image (0,0)
- **Range**: 0 to image_width/height in pixels

### 📊 Image Processing Pipeline

#### Large Image Handling
```python
# Automatic resizing for performance
if image_pixels > 10_megapixels:
    # Calculate scale factor
    scale = sqrt(10_megapixels / image_pixels)
    new_width = int(width * scale)
    new_height = int(height * scale)
    
    # Resize with high-quality resampling
    resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
```

#### GeoTIFF Processing
```python
# Extract geospatial information
with rasterio.open(geotiff_file) as dataset:
    # Get coordinate reference system
    crs = dataset.crs
    
    # Extract UTM bounds
    bounds = dataset.bounds  # [left, bottom, right, top]
    
    # Convert to UTM if needed
    transformer = pyproj.Transformer.from_crs(crs, utm_crs)
    utm_bounds = transformer.transform_bounds(*bounds)
```

## Code Architecture

### 📁 File Structure
```
offline_ui/offline_visualizer.py
├── Imports & Configuration
├── Helper Functions
│   ├── decode_uploaded_image()      # Image processing
│   ├── extract_geotiff_coordinates() # GeoTIFF handling  
│   └── load_historical_data()       # CSV data loading
├── Layout Definition
│   ├── Basic View Tab               # Standard trajectory plots
│   └── Satellite Overlay Tab       # New overlay feature
└── Callbacks
    ├── Basic Plotting Callbacks     # 2D/3D trajectory rendering
    ├── Image Upload Handlers        # File processing
    ├── Point Selection Callbacks    # User interaction
    └── Overlay Generation          # Final transformation & display
```

### 🔧 Key Components

#### Image Upload Handler
```python
@callback(Output("uploaded-image-data", "data"), ...)
def handle_image_upload(contents, filename):
    # Decode base64 image data
    # Extract GeoTIFF coordinates if applicable  
    # Resize large images for performance
    # Store metadata for coordinate conversion
```

#### Coordinate Transformation Engine
```python
def create_satellite_overlay(...):
    # Load trajectory data
    # Apply normalized transformation
    # Convert UTM to pixel coordinates
    # Render final overlay plot
```

#### Dynamic Point Updates
```python
@callback([trajectory_points, image_coordinates], ...)
def update_coordinate_inputs(...):
    # Set default middle values for UTM bounds
    # Display coordinate range information
    # Handle real-time coordinate updates
```

### 🎨 UI Components

#### Interactive Elements
- **File Upload**: `dcc.Upload` with drag-and-drop support
- **Trajectory Plot**: `dcc.Graph` with click selection enabled
- **Coordinate Inputs**: `dcc.Input` with real-time validation
- **Image Display**: `dcc.Graph` with zoom/pan capabilities

#### Data Storage
- **Client-side storage**: `dcc.Store` components for:
  - Uploaded image data and metadata
  - Selected trajectory points
  - Coordinate transformations
  - GeoTIFF geospatial information

## Coordinate Systems & Transformations

### 🌍 UTM (Universal Transverse Mercator)
- **Global coordinate system** divided into zones
- **Metric units**: Coordinates in meters
- **Zone format**: e.g., "UTM Zone 33N" for Tel Aviv area
- **Precision**: Centimeter-level accuracy

### 🔄 Transformation Mathematics

#### Normalized Proportional Mapping
Instead of complex affine transformations, we use a simple yet effective approach:

```python
# Calculate normalized position between calibration points
normalized_x = (trajectory_x - cal_point_1_x) / (cal_point_2_x - cal_point_1_x)
normalized_y = (trajectory_y - cal_point_1_y) / (cal_point_2_y - cal_point_1_y)

# Apply same proportion to UTM space
utm_x = utm_point_1_x + normalized_x * (utm_point_2_x - utm_point_1_x)
utm_y = utm_point_1_y + normalized_y * (utm_point_2_y - utm_point_1_y)
```

#### Benefits of This Approach
- **Preserves shape**: Trajectory proportions remain accurate
- **No distortion**: Linear scaling maintains relationships
- **Robust**: Works with any two calibration points
- **Debuggable**: Easy to verify transformation correctness

### 📐 Scale Factor Calculation
```python
trajectory_distance = sqrt((traj_p2 - traj_p1)²)
utm_distance = sqrt((utm_p2 - utm_p1)²)
scale_factor = utm_distance / trajectory_distance  # meters per trajectory unit
```

## Troubleshooting

### 🔧 Common Issues

#### Image Upload Problems
```
Issue: "Could not decode image"
Solution: Ensure file is valid PNG/JPG/GeoTIFF format

Issue: Page crashes with large images  
Solution: Images >10MP are auto-resized, but very large files may still cause issues

Issue: GeoTIFF coordinates not auto-filling
Solution: Verify file contains valid UTM projection information
```

#### Transformation Issues
```
Issue: Trajectory appears in wrong location
Solution: Check calibration point selection - ensure points match between plots

Issue: Trajectory appears mirrored/flipped
Solution: This is normal due to Y-axis orientation differences - transformation handles this

Issue: Scale seems incorrect
Solution: Verify UTM coordinates are accurate for your geographic region
```

#### Performance Issues
```
Issue: Slow loading with large trajectories
Solution: Use trajectory files with reasonable point density (<10k points)

Issue: Browser becomes unresponsive
Solution: Refresh page and try with smaller image files
```

### 🐛 Debug Information

The visualizer includes extensive debug logging:
- **Transformation details**: Scale factors, rotation angles, coordinate ranges
- **UTM conversion**: Pixel-to-UTM coordinate mapping
- **Point selection**: Calibration point coordinates in all systems

Check browser console (F12) for detailed transformation information.

### 📊 Validation Tips

#### Verify Transformation Accuracy
1. **Check scale factor**: Should be reasonable for your area (typically 1-50 m/unit)
2. **Validate calibration points**: Yellow/blue markers should align with selected features
3. **Compare known distances**: Measure known features in both trajectory and image
4. **Test edge cases**: Verify transformation works at trajectory boundaries

#### Quality Assessment
- **Visual alignment**: Trajectory should follow expected path (roads, walkways, etc.)
- **Proportional accuracy**: Relative distances should be preserved
- **Feature correlation**: Trajectory should align with visible infrastructure

## Advanced Usage

### 🔬 Multi-Algorithm Comparison
Use the basic visualization tab to compare different IMU processing algorithms:
1. Load trajectory files from different algorithm versions
2. Switch between files to see processing differences
3. Analyze accuracy improvements or variations

### 📈 Trajectory Analysis Workflow
1. **Quality check**: Use basic plots to verify trajectory sanity
2. **Geospatial anchoring**: Apply satellite overlay for real-world context
3. **Accuracy assessment**: Compare with known paths or GPS data
4. **Algorithm refinement**: Use insights to improve IMU processing

### 🛠️ Customization Options
The codebase is designed for easy extension:
- **Add new coordinate systems**: Extend GeoTIFF support
- **Custom transformations**: Implement additional mapping algorithms  
- **Enhanced visualizations**: Add new plot types or overlays
- **Export capabilities**: Add data export in various formats

---

**Created by**: Air Navigator Development Team  
**Last Updated**: August 2025  
**Version**: 2.0 with Satellite Overlay Feature
