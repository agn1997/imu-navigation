"""Air Navigator Offline Data Visualizer

Dedicated tool for viewing and analyzing previously processed IMU data.
This visualizer focuses on historical data analysis with advanced version selection.
"""
import os
import pathlib
from pathlib import Path
import signal
import sys
import threading
import time
from collections import deque
from datetime import datetime
from typing import Dict, Any, Optional, List
import numpy as np
import pandas as pd
import logging as python_logging

# Dash imports
import dash
from dash import dcc, html, Input, Output, State, callback
import plotly.graph_objects as go
import plotly.express as px
DEBUG = False
# Satellite image and coordinate transformation imports
try:
    import rasterio
    from rasterio.crs import CRS
    from pyproj import Transformer
    from PIL import Image
    import base64
    import io
    
    # Increase PIL's maximum image size limit for large GeoTIFF files
    Image.MAX_IMAGE_PIXELS = 500000000  # Allow up to 500 megapixels (default was ~179M)
    SATELLITE_SUPPORT = True
except ImportError:
    SATELLITE_SUPPORT = False
    print("Warning: Satellite overlay dependencies not installed. Install with: pip install rasterio pyproj Pillow")

# -------------------------------------------------------------
# Helper Functions for Offline Data Analysis
# -------------------------------------------------------------

# -------------------------------------------------------------
# Satellite Overlay Helper Functions
# -------------------------------------------------------------

def decode_uploaded_image(contents):
    """Decode base64 image from dcc.Upload with automatic resizing for large images"""
    if not contents:
        return None
    try:
        # Increase PIL's maximum image size limit for large GeoTIFF files
        Image.MAX_IMAGE_PIXELS = 500000000  # Allow up to 500 megapixels (was ~179M)
        
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        img = Image.open(io.BytesIO(decoded))
        
        # Check if image is too large for web display (>10 megapixels)
        max_display_pixels = 10000000  # 10 megapixels should be fine for web display
        current_pixels = img.width * img.height
        
        if current_pixels > max_display_pixels:
            # Calculate resize factor to bring it under the limit
            scale_factor = (max_display_pixels / current_pixels) ** 0.5
            new_width = int(img.width * scale_factor)
            new_height = int(img.height * scale_factor)
            
            print(f"Resizing large image: {img.width}x{img.height} ({current_pixels:,} pixels) -> {new_width}x{new_height} ({new_width*new_height:,} pixels)")
            
            # Resize with high-quality resampling
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        return img
    except Exception as e:
        print(f"Error decoding image: {e}")
        return None

def extract_geotiff_coordinates(contents, filename):
    """Extract UTM coordinates from GeoTIFF file"""
    if not SATELLITE_SUPPORT or not filename.lower().endswith(('.tif', '.tiff')):
        return None, None, None
    
    try:
        # Increase PIL's maximum image size limit for large GeoTIFF files
        Image.MAX_IMAGE_PIXELS = 500000000  # Allow up to 500 megapixels
        
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        
        # Write temporary file to read with rasterio
        temp_path = f"/tmp/{filename}"
        with open(temp_path, 'wb') as f:
            f.write(decoded)
        
        with rasterio.open(temp_path) as src:
            # Get image bounds in the file's CRS
            bounds = src.bounds
            crs = src.crs
            
            # Convert to UTM if not already
            if crs.to_string().startswith('EPSG:326') or crs.to_string().startswith('EPSG:327'):
                # Already UTM
                utm_bounds = bounds
                utm_zone = crs.to_string()
            else:
                # Convert to appropriate UTM zone
                # For simplicity, use the center point to determine UTM zone
                center_lon = (bounds.left + bounds.right) / 2
                center_lat = (bounds.bottom + bounds.top) / 2
                
                utm_zone = int((center_lon + 180) / 6) + 1
                hemisphere = 'north' if center_lat >= 0 else 'south'
                utm_epsg = f"EPSG:326{utm_zone:02d}" if hemisphere == 'north' else f"EPSG:327{utm_zone:02d}"
                
                transformer = Transformer.from_crs(crs, utm_epsg, always_xy=True)
                utm_bounds = transformer.transform_bounds(*bounds)
            
        # Clean up temp file
        os.remove(temp_path)
        
        return utm_bounds, utm_zone, (src.width, src.height)
        
    except Exception as e:
        print(f"Error extracting GeoTIFF coordinates: {e}")
        return None, None, None

def calculate_affine_transformation(traj_points, img_points, utm_points):
    """
    Calculate affine transformation from trajectory to image coordinates
    
    Args:
        traj_points: [(x1, y1), (x2, y2)] - 2 points from trajectory in ORDER selected
        img_points: [(x1, y1), (x2, y2)] - 2 corresponding points from image in SAME ORDER
        utm_points: [(x1, y1), (x2, y2)] - real-world UTM coordinates for the image points
    
    Returns:
        transformation_function: Function to transform trajectory points to image pixels
    """
    if len(traj_points) != 2 or len(img_points) != 2 or len(utm_points) != 2:
        return None
    
    try:
        # Convert to numpy arrays - preserve order!
        traj_p1, traj_p2 = np.array(traj_points[0]), np.array(traj_points[1])
        img_p1, img_p2 = np.array(img_points[0]), np.array(img_points[1])
        utm_p1, utm_p2 = np.array(utm_points[0]), np.array(utm_points[1])

        if DEBUG:
            print(f"DEBUG Transformation - Trajectory P1->P2: {traj_p1} -> {traj_p2}")
            print(f"DEBUG Transformation - Image P1->P2: {img_p1} -> {img_p2}")
            print(f"DEBUG Transformation - UTM P1->P2: {utm_p1} -> {utm_p2}")
        
        # Calculate vectors (direction matters!)
        traj_vec = traj_p2 - traj_p1
        utm_vec = utm_p2 - utm_p1
        img_vec = img_p2 - img_p1
        
        # Calculate transformation from trajectory directly to image coordinates
        # This is a simpler, more direct approach that preserves order
        
        # Step 1: Calculate scale factor from trajectory to real-world
        traj_dist = np.linalg.norm(traj_vec)
        utm_dist = np.linalg.norm(utm_vec)
        real_scale = utm_dist / traj_dist if traj_dist > 0 else 1.0
        
        # Step 2: Calculate scale factor from real-world to image pixels
        img_dist = np.linalg.norm(img_vec)
        pixel_scale = img_dist / utm_dist if utm_dist > 0 else 1.0
        
        # Step 3: Calculate rotation angles  
        # Trajectory uses mathematical convention (Y+ = up)
        traj_angle = np.arctan2(traj_vec[1], traj_vec[0])
        
        # Image uses screen convention (Y+ = down), so flip Y for angle calculation
        img_angle = np.arctan2(-img_vec[1], img_vec[0])  # Flip Y-component
        
        # Calculate rotation from trajectory space to image space
        rotation_angle = img_angle - traj_angle
        
        # Combined scale factor
        combined_scale = real_scale * pixel_scale

        if DEBUG:
            print(f"DEBUG - Traj vector: {traj_vec}, angle: {np.degrees(traj_angle):.1f}°")
            print(f"DEBUG - Img vector: {img_vec}, angle: {np.degrees(img_angle):.1f}°")
            print(f"DEBUG - Rotation: {np.degrees(rotation_angle):.1f}°, Scale: {combined_scale:.3f}")
        
        def transform_trajectory(traj_x, traj_y):
            """Transform trajectory coordinates to image pixel coordinates
            This stretches/scales the ENTIRE trajectory to fit between the two calibration points"""
            # Convert to numpy arrays
            traj_x = np.asarray(traj_x)
            traj_y = np.asarray(traj_y)
            
            # Calculate the trajectory's range between calibration points
            traj_range_x = traj_p2[0] - traj_p1[0]
            traj_range_y = traj_p2[1] - traj_p1[1]
            
            # Calculate the image's range between calibration points
            img_range_x = img_p2[0] - img_p1[0]
            img_range_y = img_p2[1] - img_p1[1]
            
            # Calculate normalized position of each trajectory point relative to calibration points
            # This gives us values from 0 to 1 for points between cal points, <0 or >1 for points outside
            if abs(traj_range_x) > 1e-10:  # Avoid division by zero
                norm_x = (traj_x - traj_p1[0]) / traj_range_x
            else:
                norm_x = np.zeros_like(traj_x)
                
            if abs(traj_range_y) > 1e-10:  # Avoid division by zero  
                norm_y = (traj_y - traj_p1[1]) / traj_range_y
            else:
                norm_y = np.zeros_like(traj_y)
            
            # Map normalized coordinates to image space
            # This automatically handles scaling, rotation, and stretching
            img_x = img_p1[0] + norm_x * img_range_x
            img_y = img_p1[1] + norm_y * img_range_y

            if DEBUG:
                print(f"DEBUG - Trajectory scaling: traj_range({traj_range_x:.1f}, {traj_range_y:.1f}) -> img_range({img_range_x:.1f}, {img_range_y:.1f})")
                print(f"DEBUG - Sample transformation: traj({traj_x[0]:.1f}, {traj_y[0]:.1f}) -> img({img_x[0]:.1f}, {img_y[0]:.1f})")

            return img_x, img_y
        
        return transform_trajectory
        
    except Exception as e:
        print(f"Error calculating transformation: {e}")
        return None

def get_historical_files():
    """Get list of available historical CSV files with detailed information"""
    historical_files = []
    
    # Helper function to get file info
    def get_file_info(csv_file):
        try:
            # Get file size
            size_mb = csv_file.stat().st_size / (1024 * 1024)
            
            # Count lines (approximate data points)
            with open(csv_file, 'r') as f:
                line_count = sum(1 for line in f) - 1  # Subtract header
            
            return size_mb, line_count
        except:
            return 0, 0
    
    # Helper function to parse algorithm name
    def parse_algorithm(filename):
        if "real_time_v3" in filename.lower() or "realtimev3" in filename.lower():
            return "RealTimeV3"
        elif "real_time_v2" in filename.lower() or "realtimev2" in filename.lower():
            return "RealTimeV2"
        elif "real_time_new_alg" in filename.lower() or "realtimenewalg" in filename.lower():
            return "RealTimeNewAlg"
        elif "real_time" in filename.lower() or "realtime" in filename.lower():
            return "RealTime"
        else:
            return "Unknown"
    
    # Helper function to parse timestamp
    def parse_timestamp(filename):
        import re
        # Look for patterns like 05_08_2025-19_14_05 or 2025-08-05_14-01-32
        timestamp_patterns = [
            r'(\d{2}_\d{2}_\d{4}-\d{2}_\d{2}_\d{2})',  # 05_08_2025-19_14_05
            r'(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})',  # 2025-08-05_14-01-32
        ]
        
        for pattern in timestamp_patterns:
            match = re.search(pattern, filename)
            if match:
                return match.group(1)
        return "Unknown"
    
    # Check offline_results folder
    offline_dir = Path("offline_results")
    if not offline_dir.exists():
        offline_dir = Path("../offline_results/")
    if offline_dir.exists():
        for csv_file in offline_dir.glob("*.csv"):
            size_mb, line_count = get_file_info(csv_file)
            algorithm = parse_algorithm(csv_file.name)
            timestamp = parse_timestamp(csv_file.name)
            
            # Create detailed label
            if "offline_" in csv_file.name:
                # Format: offline_real_time_positions_05_08_2025-19_14_05.csv
                label = f"📊 Offline {algorithm} | {timestamp} | {line_count:,} pts | {size_mb:.1f}MB"
            else:
                # Format: session_device_algorithm_positions.csv
                parts = csv_file.stem.split('_')
                if len(parts) >= 3:
                    session = parts[0] if parts[0] != "offline" else parts[1]
                    label = f"📁 Session {algorithm} | {session} | {line_count:,} pts | {size_mb:.1f}MB"
                else:
                    label = f"📊 {algorithm} | {timestamp} | {line_count:,} pts | {size_mb:.1f}MB"
            
            historical_files.append({
                "label": label,
                "value": str(csv_file),
                "algorithm": algorithm,
                "timestamp": timestamp,
                "size_mb": size_mb,
                "points": line_count
            })
    
    # Check IMU_positions_exp folder (real-time generated files)
    exp_dir = Path("UI/IMU_positions_exp")
    if not exp_dir.exists():
        exp_dir = Path("./IMU_positions_exp/")
    if exp_dir.exists():
        for csv_file in exp_dir.glob("*_positions_*.csv"):
            size_mb, line_count = get_file_info(csv_file)
            algorithm = parse_algorithm(csv_file.name)
            timestamp = parse_timestamp(csv_file.name)
            
            # Real-time experiment files
            label = f"🔴 Real-time {algorithm} | {timestamp} | {line_count:,} pts | {size_mb:.1f}MB"
            
            historical_files.append({
                "label": label,
                "value": str(csv_file),
                "algorithm": algorithm,
                "timestamp": timestamp,
                "size_mb": size_mb,
                "points": line_count
            })
    
    # Sort by algorithm first, then by timestamp (newest first)
    def sort_key(item):
        # Priority: RealTime first, then RealTimeNewAlg, then others
        algo_priority = {"RealTime": 0, "RealTimeNewAlg": 1, "Unknown": 2}
        return (algo_priority.get(item["algorithm"], 2), -item["points"])  # More points = more recent/detailed
    
    return sorted(historical_files, key=sort_key)

def load_historical_data(file_path):
    """Load historical position data from CSV"""
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return pd.DataFrame()

# -------------------------------------------------------------
# Dash App Setup
# -------------------------------------------------------------

app = dash.Dash(
    __name__,
    external_stylesheets=[
        "https://stackpath.bootstrapcdn.com/bootstrap/4.5.2/css/bootstrap.min.css"
    ]
)

app.title = "Air Navigator - Offline Data Viewer"

# Get initial file list
initial_files = get_historical_files()
file_options = [{"label": f["label"], "value": f["value"]} for f in initial_files]

# -------------------------------------------------------------
# App Layout
# -------------------------------------------------------------

app.layout = html.Div([
    # Header
    html.Div([
        html.H1("🗂️ Air Navigator - Offline Data Viewer", className="text-center text-primary mb-4"),
        html.P("Advanced visualization tool for analyzing previously processed IMU position data", 
               className="text-center text-muted")
    ], className="container mt-4"),
    
    # Shared file selection (above tabs)
    html.Div([
        html.Div([
            html.H4("📂 Data Selection", className="mb-3"),
            
            html.Div([
                html.Div([
                    html.Label("Historical Data Files:", className="form-label"),
                    html.Button("🔄", id="refresh-files", className="btn btn-sm btn-outline-secondary float-right", 
                              title="Refresh file list", style={"marginLeft": "10px", "padding": "2px 8px"})
                ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "center"}),
                
                html.Div([
                    html.Label("Filter by Algorithm:", className="form-label", style={"fontSize": "12px", "marginBottom": "4px"}),
                    dcc.RadioItems(
                        id="algorithm-filter",
                        options=[
                            {"label": "All", "value": "all"},
                            {"label": "RealTime", "value": "RealTime"},
                            {"label": "RealTimeNewAlg", "value": "RealTimeNewAlg"}
                        ],
                        value="all",
                        className="form-check",
                        style={"fontSize": "12px"},
                        labelStyle={"display": "inline-block", "marginRight": "15px"}
                    )
                ], className="mb-2"),
                
                dcc.Dropdown(
                    id="file-dropdown",
                    options=file_options,
                    placeholder="Select a file to visualize...",
                    className="mb-2",
                    style={"fontSize": "14px"}
                ),
                
                html.Div([
                    html.Small("", id="file-info", className="text-muted", style={"display": "block"})
                ]),
            ])
        ], className="col-md-8"),
    ], className="row mb-4"),
    
    # Tab structure
    dcc.Tabs(id="main-tabs", value="basic-view", children=[
        # Basic View Tab
        dcc.Tab(label="📊 Basic View", value="basic-view", children=[
            html.Div([
                html.Div([
                    html.Div([
                        html.Button("📋 Show All Versions", id="show-summary", className="btn btn-sm btn-info", 
                                  style={"marginTop": "10px", "fontSize": "12px"}),
                        html.Div(id="versions-summary", className="mt-2")
                    ]),
                    
                    html.Div([
                        html.Label("Plot View:", className="form-label", style={"fontSize": "12px", "marginTop": "15px", "marginBottom": "5px"}),
                        dcc.RadioItems(
                            id="plot-mode-toggle",
                            options=[
                                {"label": "2D View", "value": "2d"},
                                {"label": "3D View", "value": "3d"}
                            ],
                            value="2d",
                            className="form-check",
                            style={"fontSize": "12px"},
                            labelStyle={"display": "inline-block", "marginRight": "15px"}
                        )
                    ], style={"marginTop": "10px"})
                ], className="col-md-3"),
                
                html.Div([
                    html.Div(id="plot-container")
                ], className="col-md-9")
            ], className="row mt-3")
        ]),
        
        # Satellite Overlay Tab
        dcc.Tab(label="🛰️ Satellite Overlay", value="satellite-view", 
                disabled=not SATELLITE_SUPPORT,
                children=[
            html.Div([
                # Image upload section
                html.Div([
                    html.H5("🛰️ Step 1: Upload Satellite Image", className="mb-3"),
                    dcc.Upload(
                        id="satellite-image-upload",
                        children=html.Div([
                            "📁 Drag & Drop or Click to Select Satellite Image",
                            html.Br(),
                            html.Small("Supports: PNG, JPG, GeoTIFF", className="text-muted")
                        ]),
                        className="border p-4 text-center mb-3",
                        style={
                            "borderStyle": "dashed", 
                            "cursor": "pointer",
                            "backgroundColor": "#f8f9fa"
                        }
                    ),
                    html.Div(id="image-upload-status", className="mb-3"),
                ], className="mb-4"),
                
                # Calibration section
                html.Div([
                    html.H5("📍 Step 2: Two-Point Calibration", className="mb-3"),
                    
                    html.Div([
                        # Trajectory selection
                        html.Div([
                            html.H6("Select 2 points on trajectory:", className="mb-2"),
                            html.Small("Click on the plot to select calibration points", 
                                     className="text-muted d-block mb-2"),
                            dcc.Graph(id="trajectory-selection-plot", style={"height": "300px"}),
                            html.Div(id="selected-trajectory-points", className="mt-2")
                        ], className="col-md-6"),
                        
                        # Image selection  
                        html.Div([
                            html.H6("Click corresponding points on image:", className="mb-2"),
                            html.Small("Click on matching locations in the satellite image", 
                                     className="text-muted d-block mb-2"),
                            dcc.Graph(
                                id="image-selection-plot", 
                                style={"height": "400px"},
                                config={
                                    "displayModeBar": True,
                                    "scrollZoom": True,
                                    "doubleClick": "reset",
                                    "modeBarButtonsToRemove": ["select2d", "lasso2d"],
                                    "displaylogo": False
                                }
                            ),
                            
                            # UTM coordinate points input
                            html.Div([
                                html.H6("Image Calibration Points:", className="mt-3 mb-2"),
                                html.Small("Set two points on the image for trajectory mapping", className="text-muted d-block mb-3"),
                                
                                # UTM boundaries info
                                html.Div(id="utm-boundaries-info", className="mb-3"),
                                
                                # Point A and B input
                                html.Div([
                                    # Point A
                                    html.Div([
                                        html.H6("📍 Point A", className="text-primary mb-2"),
                                        html.Div([
                                            html.Div([
                                                html.Label("X (Easting):", className="form-label"),
                                                dcc.Input(
                                                    id="point-a-x",
                                                    type="number",
                                                    className="form-control",
                                                    style={"width": "150px"}
                                                )
                                            ], className="me-3"),
                                            html.Div([
                                                html.Label("Y (Northing):", className="form-label"),
                                                dcc.Input(
                                                    id="point-a-y", 
                                                    type="number",
                                                    className="form-control",
                                                    style={"width": "150px"}
                                                )
                                            ])
                                        ], className="d-flex align-items-end")
                                    ], className="mb-3"),
                                    
                                    # Point B
                                    html.Div([
                                        html.H6("📍 Point B", className="text-success mb-2"),
                                        html.Div([
                                            html.Div([
                                                html.Label("X (Easting):", className="form-label"),
                                                dcc.Input(
                                                    id="point-b-x",
                                                    type="number",
                                                    className="form-control",
                                                    style={"width": "150px"}
                                                )
                                            ], className="me-3"),
                                            html.Div([
                                                html.Label("Y (Northing):", className="form-label"),
                                                dcc.Input(
                                                    id="point-b-y", 
                                                    type="number",
                                                    className="form-control",
                                                    style={"width": "150px"}
                                                )
                                            ])
                                        ], className="d-flex align-items-end")
                                    ])
                                ])
                            ], id="coordinate-selection-section", style={"display": "none"})
                        ], className="col-md-6")
                    ], className="row"),
                    
                    # UTM coordinate inputs with auto-complete suggestions
                    html.Div([
                        html.H6("UTM Coordinates:", className="mb-2 mt-3"),
                        html.Small("Enter real-world coordinates (auto-filled for GeoTIFF)", 
                                 className="text-muted d-block mb-2"),
                        html.Div(id="utm-bounds-info", className="mb-3"),
                        
                        html.Div([
                            html.Div([
                                html.Label("Point A UTM:", className="form-label"),
                                html.Div([
                                    dcc.Input(id="utm-x1", type="number", placeholder="UTM X (Easting)", 
                                            className="form-control", style={"marginRight": "10px"}),
                                    dcc.Input(id="utm-y1", type="number", placeholder="UTM Y (Northing)", 
                                            className="form-control")
                                ], style={"display": "flex"}),
                                html.Small(id="utm-a-suggestion", className="text-info", style={"fontSize": "10px"})
                            ], className="col-md-6"),
                            
                            html.Div([
                                html.Label("Point B UTM:", className="form-label"),
                                html.Div([
                                    dcc.Input(id="utm-x2", type="number", placeholder="UTM X (Easting)", 
                                            className="form-control", style={"marginRight": "10px"}),
                                    dcc.Input(id="utm-y2", type="number", placeholder="UTM Y (Northing)", 
                                            className="form-control")
                                ], style={"display": "flex"}),
                                html.Small(id="utm-b-suggestion", className="text-info", style={"fontSize": "10px"})
                            ], className="col-md-6")
                        ], className="row"),
                        
                        # Add coordinate helper buttons for GeoTIFF
                        html.Div([
                            html.Small("💡 For GeoTIFF: Click buttons to use corner coordinates", className="text-muted d-block mb-2"),
                            html.Button("📍 Use Top-Left + Bottom-Right", id="use-corners", 
                                      className="btn btn-sm btn-outline-primary me-2", 
                                      style={"fontSize": "11px", "marginRight": "10px"}),
                            html.Button("📍 Use Center Points", id="use-center", 
                                      className="btn btn-sm btn-outline-secondary", 
                                      style={"fontSize": "11px"})
                        ], id="utm-helper-buttons", style={"display": "none"})
                    ], id="utm-inputs", style={"display": "none"})
                ], id="calibration-section", style={"display": "none"}),
                
                # Final overlay result
                html.Div([
                    html.H5("🗺️ Step 3: Overlay Result", className="mb-3"),
                    dcc.Graph(id="satellite-overlay-plot", style={"height": "600px"}),
                    html.Div(id="transformation-info", className="mt-2")
                ], id="overlay-section", style={"display": "none"})
                
            ], className="container-fluid mt-3")
        ] if SATELLITE_SUPPORT else [
            html.Div([
                html.H5("⚠️ Satellite Overlay Not Available", className="text-warning"),
                html.P("To enable satellite overlay functionality, install required dependencies:"),
                html.Code("pip install rasterio pyproj Pillow", className="bg-light p-2 d-block"),
                html.P("Then restart the application.", className="mt-3")
            ], className="container mt-5")
        ])
    ]),
    
    # Hidden stores for satellite functionality
    dcc.Store(id="uploaded-image-data"),
    dcc.Store(id="geotiff-info"),
    dcc.Store(id="trajectory-points-store"),
    dcc.Store(id="image-points-store"),
    
], className="container-fluid")

# -------------------------------------------------------------
# Callbacks
# -------------------------------------------------------------

@callback(
    Output("file-dropdown", "options"),
    Input("refresh-files", "n_clicks"),
    Input("algorithm-filter", "value"),
    prevent_initial_call=False
)
def update_file_options(refresh_clicks, algorithm_filter):
    """Update file dropdown based on filter"""
    historical_files = get_historical_files()
    
    # Apply algorithm filter
    if algorithm_filter and algorithm_filter != "all":
        historical_files = [f for f in historical_files if f.get("algorithm") == algorithm_filter]
    
    return [{"label": f["label"], "value": f["value"]} for f in historical_files]

@callback(
    Output("file-info", "children"),
    Input("file-dropdown", "value"),
    prevent_initial_call=True
)
def update_file_info(selected_file):
    """Display detailed information about selected file"""
    if not selected_file:
        return ""
    
    try:
        file_path = Path(selected_file)
        
        # Get file modification time
        mod_time = datetime.fromtimestamp(file_path.stat().st_mtime)
        mod_time_str = mod_time.strftime("%Y-%m-%d %H:%M:%S")
        
        # Get file size
        size_mb = file_path.stat().st_size / (1024 * 1024)
        
        # Count data points
        try:
            with open(file_path, 'r') as f:
                line_count = sum(1 for line in f) - 1  # Subtract header
        except:
            line_count = 0
        
        # Extract algorithm info
        algorithm = "RealTimeNewAlg" if "new_alg" in file_path.name.lower() or "newalg" in file_path.name.lower() else "RealTime"
        
        return f"📁 {file_path.name} | 🕒 Modified: {mod_time_str} | 🧮 Algorithm: {algorithm} | 📊 {line_count:,} points | 💾 {size_mb:.2f} MB"
        
    except Exception as e:
        return f"Error reading file info: {str(e)}"

@callback(
    Output("versions-summary", "children"),
    Input("show-summary", "n_clicks"),
    prevent_initial_call=True
)
def show_versions_summary(n_clicks):
    """Display summary of all available versions"""
    if not n_clicks:
        return ""
    
    try:
        historical_files = get_historical_files()
        
        if not historical_files:
            return html.Div("No historical files found.", className="text-muted", style={"fontSize": "12px"})
        
        # Group by algorithm
        real_time_files = [f for f in historical_files if f.get("algorithm") == "RealTime"]
        new_alg_files = [f for f in historical_files if f.get("algorithm") == "RealTimeNewAlg"]
        
        summary_content = []
        
        if real_time_files:
            summary_content.append(
                html.Div([
                    html.Strong("🟢 RealTime Algorithm:", style={"color": "#28a745", "fontSize": "12px"}),
                    html.Ul([
                        html.Li(f"{f['points']:,} pts | {f['size_mb']:.1f}MB | {f['timestamp']}", 
                               style={"fontSize": "11px"}) for f in real_time_files[:3]  # Show top 3
                    ], style={"marginBottom": "8px", "paddingLeft": "15px"})
                ])
            )
        
        if new_alg_files:
            summary_content.append(
                html.Div([
                    html.Strong("🔵 RealTimeNewAlg Algorithm:", style={"color": "#007bff", "fontSize": "12px"}),
                    html.Ul([
                        html.Li(f"{f['points']:,} pts | {f['size_mb']:.1f}MB | {f['timestamp']}", 
                               style={"fontSize": "11px"}) for f in new_alg_files[:3]  # Show top 3
                    ], style={"marginBottom": "8px", "paddingLeft": "15px"})
                ])
            )
        
        total_files = len(historical_files)
        total_points = sum(f.get("points", 0) for f in historical_files)
        total_size = sum(f.get("size_mb", 0) for f in historical_files)
        
        summary_content.append(
            html.Div([
                html.Hr(style={"margin": "8px 0"}),
                html.Small(f"📊 Total: {total_files} files | {total_points:,} data points | {total_size:.1f} MB", 
                          className="text-info", style={"fontSize": "11px"})
            ])
        )
        
        return html.Div(summary_content, className="border p-2", style={"backgroundColor": "#f8f9fa", "fontSize": "12px"})
        
    except Exception as e:
        return html.Div(f"Error generating summary: {str(e)}", className="text-danger", style={"fontSize": "12px"})

@callback(
    Output("plot-container", "children"),
    Input("file-dropdown", "value"),
    Input("plot-mode-toggle", "value"),
    prevent_initial_call=False
)
def update_plot(selected_file, plot_mode):
    """Update plot with selected historical data"""
    
    if not selected_file:
        return html.Div([
            html.H5("📂 Please select a file to visualize", style={"textAlign": "center", "color": "#6c757d", "marginTop": "50px"})
        ])
    
    # Load historical data
    df = load_historical_data(selected_file)
    
    if df is None or df.empty:
        return html.Div([
            html.H5("❌ No data available in selected file", style={"textAlign": "center", "color": "#dc3545", "marginTop": "50px"})
        ])
    
    # Handle different column naming conventions
    if "Time from start[s]" in df.columns:
        # Historical data format
        x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
    else:
        return html.Div([
            html.H5("❌ Invalid file format - missing required columns", style={"textAlign": "center", "color": "#dc3545", "marginTop": "50px"})
        ])
    
    data_count = len(df)
    
    # Extract algorithm name from filename for color and title
    filename = Path(selected_file).stem
    algorithm_name = "RealTimeNewAlg" if "new_alg" in filename.lower() or "newalg" in filename.lower() else "RealTime"
    color = "#007bff" if algorithm_name == "RealTimeNewAlg" else "#28a745"
    
    # Use plot_mode from the toggle input
    if plot_mode == "3d":
        fig = go.Figure([go.Scatter3d(
            x=x, y=y, z=z,
            mode="lines+markers",
            line=dict(color=color, width=3),
            marker=dict(size=2, color=color),
            name="Position"
        )])
        fig.update_layout(
            scene=dict(
                xaxis_title="X[m]",
                yaxis_title="Y[m]",
                zaxis_title="Z[m]",
                aspectmode='cube'
            ),
            title=f"Offline IMU Position Tracking (3D) - {algorithm_name}",
            showlegend=False,
            height=600
        )
    else:
        fig = go.Figure([go.Scatter(
            x=x, y=y,
            mode="lines+markers",
            line=dict(color=color, width=3),
            marker=dict(size=4, color=color),
            name="Position"
        )])
        fig.update_layout(
            xaxis_title="X[m]",
            yaxis_title="Y[m]",
            title=f"Offline IMU Position Tracking (2D) - {algorithm_name}",
            xaxis=dict(scaleanchor="y", scaleratio=1),
            showlegend=False,
            height=600
        )
    
    return html.Div([
        dcc.Graph(
            figure=fig,
            config={
                "displayModeBar": True,
                "scrollZoom": True,
                "doubleClick": "autosize"
            }
        ),
        html.P(f"Algorithm: {algorithm_name} | Source: Offline | File: {Path(selected_file).name}", 
               style={"textAlign": "center", "color": "#6c757d", "fontSize": "12px"})
    ])

# -------------------------------------------------------------
# Satellite Overlay Callbacks
# -------------------------------------------------------------

@callback(
    Output("uploaded-image-data", "data"),
    Output("geotiff-info", "data"), 
    Output("image-upload-status", "children"),
    Output("calibration-section", "style"),
    Input("satellite-image-upload", "contents"),
    State("satellite-image-upload", "filename"),
    prevent_initial_call=True
)
def handle_image_upload(contents, filename):
    """Handle satellite image upload and extract GeoTIFF info if available"""
    if not contents or not SATELLITE_SUPPORT:
        return None, None, "", {"display": "none"}
    
    try:
        # Decode and validate image
        image = decode_uploaded_image(contents)
        if not image:
            return None, None, html.Div("❌ Error: Could not decode image", className="text-danger"), {"display": "none"}
        
        # Store original dimensions before any resizing
        original_width, original_height = image.width, image.height
        
        # Try to extract GeoTIFF coordinates (use original contents)
        utm_bounds, utm_zone, img_size = extract_geotiff_coordinates(contents, filename)
        
        # Convert image to PNG format for display (Plotly compatibility)
        # For GeoTIFF files, we need to convert to PNG since Plotly can't display TIFF
        import io
        import base64
        
        png_buffer = io.BytesIO()
        # Convert to RGB if necessary (some GeoTIFFs might be in different modes)
        display_image = image.convert('RGB') if image.mode != 'RGB' else image
        display_image.save(png_buffer, format='PNG')
        png_base64 = base64.b64encode(png_buffer.getvalue()).decode()
        png_data_url = f"data:image/png;base64,{png_base64}"
        
        # Calculate scaling factor for coordinate transformation
        scale_x = original_width / display_image.width
        scale_y = original_height / display_image.height
        
        # Prepare image data for storage (use resized dimensions for display)
        image_data = {
            "contents": png_data_url,  # Use PNG version for display
            "original_contents": contents,  # Keep original for coordinate extraction
            "filename": filename,
            "width": display_image.width,  # Use resized dimensions
            "height": display_image.height,
            "original_width": original_width,  # Store original dimensions
            "original_height": original_height,
            "scale_x": scale_x,  # Scaling factors for coordinate conversion
            "scale_y": scale_y,
            "geotiff_info": {  # Include GeoTIFF info for coordinate bars
                "is_geotiff": utm_bounds is not None,
                "utm_bounds": utm_bounds,
                "utm_zone": utm_zone,
                "img_size": img_size
            }
        }
        
        # Prepare GeoTIFF info
        geotiff_info = {
            "is_geotiff": utm_bounds is not None,
            "utm_bounds": utm_bounds,
            "utm_zone": utm_zone,
            "img_size": img_size,
            "scale_x": scale_x,  # Include scaling factors
            "scale_y": scale_y
        } if utm_bounds else {"is_geotiff": False}
        
        # Status message
        if geotiff_info["is_geotiff"]:
            status = html.Div([
                html.Span("✅ GeoTIFF detected! ", className="text-success"),
                html.Small(f"UTM Zone: {utm_zone} | Size: {image.width}x{image.height}px", className="text-muted")
            ])
        else:
            status = html.Div([
                html.Span("✅ Image uploaded successfully ", className="text-success"),
                html.Small(f"Format: {filename.split('.')[-1].upper()} | Size: {image.width}x{image.height}px", className="text-muted")
            ])
        
        return image_data, geotiff_info, status, {"display": "block"}
        
    except Exception as e:
        return None, None, html.Div(f"❌ Error: {str(e)}", className="text-danger"), {"display": "none"}

@callback(
    Output("trajectory-selection-plot", "figure"),
    Input("file-dropdown", "value"),
    Input("trajectory-points-store", "data"),
    prevent_initial_call=True
)
def update_trajectory_selection_plot(selected_file, trajectory_points):
    """Create trajectory plot for point selection"""
    if not selected_file:
        return go.Figure().add_annotation(text="Please select a data file first", showarrow=False)
    
    try:
        df = load_historical_data(selected_file)
        if df.empty:
            return go.Figure().add_annotation(text="No data available", showarrow=False)
        
        # Handle different column naming conventions
        if "Time from start[s]" in df.columns:
            x, y = df["X[m]"], df["Y[m]"]
        else:
            return go.Figure().add_annotation(text="Invalid file format", showarrow=False)
        
        fig = go.Figure([go.Scatter(
            x=x, y=y,
            mode="lines+markers",
            line=dict(color="#007bff", width=2),
            marker=dict(size=3, color="#007bff"),
            name="Trajectory"
        )])
        
        # Add selected trajectory points as markers
        if trajectory_points and len(trajectory_points) > 0:
            points_x = [p[0] for p in trajectory_points]
            points_y = [p[1] for p in trajectory_points]
            
            colors = ["red", "orange"]  # Point A red, Point B orange
            symbols = ["circle", "square"]
            labels = ["Point A", "Point B"]
            
            for i, (px, py) in enumerate(trajectory_points):
                fig.add_trace(go.Scatter(
                    x=[px], y=[py],
                    mode="markers",
                    marker=dict(
                        size=12, 
                        color=colors[i % len(colors)], 
                        symbol=symbols[i % len(symbols)],
                        line=dict(width=2, color="white")
                    ),
                    name=labels[i % len(labels)],
                    hovertemplate=f"{labels[i % len(labels)]}: ({px:.1f}, {py:.1f})<extra></extra>"
                ))
        
        selected_count = len(trajectory_points) if trajectory_points else 0
        fig.update_layout(
            title=f"Click to select 2 calibration points ({selected_count}/2 selected)",
            xaxis_title="X[m]",
            yaxis_title="Y[m]",
            xaxis=dict(scaleanchor="y", scaleratio=1),
            showlegend=True,
            height=300,
            margin=dict(l=50, r=50, t=50, b=50)
        )
        
        return fig
        
    except Exception as e:
        return go.Figure().add_annotation(text=f"Error: {str(e)}", showarrow=False)

@callback(
    Output("image-selection-plot", "figure"),
    Input("uploaded-image-data", "data"),
    Input("image-points-store", "data"),
    prevent_initial_call=True
)
def update_image_selection_plot(image_data, selected_points):
    """Create image plot for point selection with visual markers"""
    if DEBUG:
        print(f"DEBUG: update_image_selection_plot called with image_data: {bool(image_data)}")  # Debug
    if not image_data or not SATELLITE_SUPPORT:
        return go.Figure().add_annotation(text="Please upload an image first", showarrow=False)

    if DEBUG:
        print(f"DEBUG: Image data available - width: {image_data.get('width')}, height: {image_data.get('height')}")  # Debug
    try:
        # Create figure with the uploaded image
        fig = go.Figure()
        
        # Add the actual image as background (visible)
        if DEBUG:
            print(f"DEBUG: Adding actual image as background")
        fig.add_layout_image(
            dict(
                source=image_data["contents"],
                xref="x", yref="y",
                x=0, y=0,
                sizex=image_data["width"], 
                sizey=image_data["height"],
                sizing="stretch",
                opacity=1.0,
                layer="below"
            )
        )
        
        # Add invisible clickable overlay that covers the entire image
        if DEBUG:
            print(f"DEBUG: Adding invisible clickable overlay")
        overlay_density = 15  # Fewer points for better performance
        x_overlay = []
        y_overlay = []
        
        # Create a regular grid of invisible clickable points
        for i in range(overlay_density):
            for j in range(overlay_density):
                x = (i / (overlay_density - 1)) * image_data["width"]
                y = (j / (overlay_density - 1)) * image_data["height"]
                x_overlay.append(x)
                y_overlay.append(y)
        
        # Add invisible clickable scatter plot
        fig.add_trace(go.Scatter(
            x=x_overlay,
            y=y_overlay,
            mode='markers',
            marker=dict(
                size=20,  # Larger invisible markers for easier clicking
                color='rgba(0,0,0,0)',  # Completely transparent
                line=dict(width=0)
            ),
            name='Clickable Overlay',
            hovertemplate='Click to select point<br>X: %{x:.0f}<br>Y: %{y:.0f}<extra></extra>',
            showlegend=False
        ))
        
        # Add selected points as markers (convert UTM to pixel coordinates)
        if selected_points and len(selected_points) > 0:
            geotiff_info = image_data.get("geotiff_info", {})
            
            # If we have UTM coordinates and GeoTIFF info, convert to pixel coordinates
            if geotiff_info.get("is_geotiff") and geotiff_info.get("utm_bounds"):
                utm_bounds = geotiff_info["utm_bounds"]  # [left, bottom, right, top]
                utm_left, utm_bottom, utm_right, utm_top = utm_bounds
                
                colors = ["#0066CC", "#00CC66"]  # Blue for A, Green for B
                symbols = ["circle", "square"]
                labels = ["Point A", "Point B"]
                
                for i, (utm_x, utm_y) in enumerate(selected_points):
                    # Convert UTM to normalized coordinates (0-1)
                    norm_x = (utm_x - utm_left) / (utm_right - utm_left)
                    norm_y = (utm_y - utm_bottom) / (utm_top - utm_bottom)
                    
                    # Convert to pixel coordinates
                    pixel_x = norm_x * image_data["width"]
                    pixel_y = (1 - norm_y) * image_data["height"]  # Flip Y because image coordinates are top-down

                    if DEBUG:
                        print(f"DEBUG: {labels[i]} UTM({utm_x}, {utm_y}) -> Pixel({pixel_x:.1f}, {pixel_y:.1f})")
                    
                    fig.add_trace(go.Scatter(
                        x=[pixel_x], y=[pixel_y],
                        mode="markers",
                        marker=dict(
                            size=20, 
                            color=colors[i % len(colors)], 
                            symbol=symbols[i % len(symbols)],
                            line=dict(width=3, color="white")
                        ),
                        name=labels[i % len(labels)],
                        hovertemplate=f"{labels[i]}<br>UTM: ({utm_x}, {utm_y})<br>Pixel: (%{{x:.0f}}, %{{y:.0f}})<extra></extra>",
                        showlegend=False
                    ))
            else:
                # Fallback: assume coordinates are already pixel coordinates
                colors = ["#0066CC", "#00CC66"]  # Blue for A, Green for B
                symbols = ["circle", "square"]
                labels = ["Point A", "Point B"]
                
                for i, (x, y) in enumerate(selected_points):
                    fig.add_trace(go.Scatter(
                        x=[x], y=[y],
                        mode="markers",
                        marker=dict(
                            size=20, 
                            color=colors[i % len(colors)], 
                            symbol=symbols[i % len(symbols)],
                            line=dict(width=3, color="white")
                        ),
                        name=labels[i % len(labels)],
                        showlegend=False
                    ))
        
        fig.update_layout(
            title=f"Image Calibration Points ({len(selected_points) if selected_points else 0}/2 points set)",
            xaxis=dict(
                range=[0, image_data["width"]], 
                showgrid=True, 
                gridcolor='rgba(255,255,255,0.3)',
                scaleanchor="y", 
                scaleratio=1,
                constrain="domain"
            ),
            yaxis=dict(
                range=[image_data["height"], 0], 
                showgrid=True, 
                gridcolor='rgba(255,255,255,0.3)',
                constrain="domain"
            ),
            showlegend=False,
            height=400,  # Match the Graph component height
            margin=dict(l=50, r=50, t=50, b=50),
            dragmode="pan",  # Enable panning
            # Ensure the image aspect ratio is maintained
            autosize=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)'
        )
        
        return fig
        
    except Exception as e:
        print(f"Error in image selection plot: {str(e)}")  # Debug print
        return go.Figure().add_annotation(text=f"Error: {str(e)}", showarrow=False)

@callback(
    Output("trajectory-points-store", "data"),
    Output("selected-trajectory-points", "children"),
    Input("trajectory-selection-plot", "clickData"),
    State("trajectory-points-store", "data"),
    prevent_initial_call=True
)
def handle_trajectory_point_selection(clickData, stored_points):
    """Handle trajectory point selection"""
    if not clickData:
        return stored_points or [], ""
    
    # Extract clicked point
    point = clickData["points"][0]
    new_point = [point["x"], point["y"]]
    
    # Update stored points
    points = stored_points or []
    if len(points) < 2:
        points.append(new_point)
    else:
        # Replace oldest point
        points = [points[1], new_point]
    
    # Create status message
    if len(points) == 1:
        status = html.Div([
            html.Small(f"Point A: ({points[0][0]:.2f}, {points[0][1]:.2f})", className="text-success"),
            html.Br(),
            html.Small("Click to select Point B", className="text-muted")
        ])
    elif len(points) == 2:
        status = html.Div([
            html.Small(f"Point A: ({points[0][0]:.2f}, {points[0][1]:.2f})", className="text-success"),
            html.Br(),
            html.Small(f"Point B: ({points[1][0]:.2f}, {points[1][1]:.2f})", className="text-success")
        ])
    else:
        status = ""
    
    return points, status

@callback(
    Output("image-points-store", "data"),
    Output("selected-image-points", "children"),
    Output("utm-inputs", "style"),
    Input("image-selection-plot", "clickData"),
    State("image-points-store", "data"),
    prevent_initial_call=True
)
def handle_image_point_selection(clickData, stored_points):
    """Handle image point selection"""
    if DEBUG:
        print(f"DEBUG: Image click received: {clickData}")  # Debug print
    if not clickData:
        return stored_points or [], "", {"display": "none"}
    
    # Extract clicked point
    point = clickData["points"][0]
    new_point = [point["x"], point["y"]]
    if DEBUG:
        print(f"DEBUG: Selected image point: {new_point}")  # Debug print
    
    # Update stored points
    points = stored_points or []
    if len(points) < 2:
        points.append(new_point)
    else:
        # Replace oldest point
        points = [points[1], new_point]
    
    # Create status message
    if len(points) == 1:
        status = html.Div([
            html.Small(f"Point A: ({points[0][0]:.0f}, {points[0][1]:.0f})", className="text-success"),
            html.Br(),
            html.Small("Click to select Point B", className="text-muted")
        ])
    elif len(points) == 2:
        status = html.Div([
            html.Small(f"Point A: ({points[0][0]:.0f}, {points[0][1]:.0f})", className="text-success"),
            html.Br(),
            html.Small(f"Point B: ({points[1][0]:.0f}, {points[1][1]:.0f})", className="text-success")
        ])
        # Show UTM inputs when both points are selected
        return points, status, {"display": "block"}
    else:
        status = ""
    
    return points, status, {"display": "none"}

@callback(
    Output("utm-bounds-info", "children"),
    Output("utm-helper-buttons", "style"),
    Input("geotiff-info", "data"),
    prevent_initial_call=True
)
def update_utm_bounds_info(geotiff_info):
    """Display UTM bounds information and show helper buttons for GeoTIFF"""
    if not geotiff_info or not geotiff_info.get("is_geotiff"):
        return "", {"display": "none"}
    
    if geotiff_info.get("utm_bounds"):
        bounds = geotiff_info["utm_bounds"]
        zone = geotiff_info["utm_zone"]
        
        info = html.Div([
            html.Small(f"🌍 GeoTIFF Bounds ({zone}):", className="text-success fw-bold d-block"),
            html.Small(f"West: {bounds[0]:.0f}m | South: {bounds[1]:.0f}m | East: {bounds[2]:.0f}m | North: {bounds[3]:.0f}m", 
                      className="text-muted", style={"fontSize": "10px"})
        ])
        
        return info, {"display": "block"}
    
    return "", {"display": "none"}

@callback(
    Output("utm-x1", "value"),
    Output("utm-y1", "value"),
    Output("utm-x2", "value"),
    Output("utm-y2", "value"),
    Output("overlay-section", "style"),
    Input("geotiff-info", "data"),
    Input("image-points-store", "data"),
    Input("use-corners", "n_clicks"),
    Input("use-center", "n_clicks"),
    prevent_initial_call=True
)
def auto_fill_utm_coordinates(geotiff_info, image_points, use_corners_clicks, use_center_clicks):
    """Auto-fill UTM coordinates for GeoTIFF files with helper button support"""
    ctx = dash.callback_context
    triggered_id = ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else ""
    
    if not geotiff_info or not image_points or len(image_points) != 2:
        return None, None, None, None, {"display": "none"}
    
    if geotiff_info.get("is_geotiff") and geotiff_info.get("utm_bounds"):
        try:
            bounds = geotiff_info["utm_bounds"]
            img_size = geotiff_info["img_size"]
            
            # Handle helper button clicks
            if triggered_id == "use-corners":
                # Use corner coordinates regardless of image points
                utm_x1, utm_y1 = bounds[0], bounds[3]  # Top-left
                utm_x2, utm_y2 = bounds[2], bounds[1]  # Bottom-right
                if DEBUG:
                    print(f"DEBUG: Using corner coordinates: ({utm_x1}, {utm_y1}) to ({utm_x2}, {utm_y2})")
                return utm_x1, utm_y1, utm_x2, utm_y2, {"display": "block"}
                
            elif triggered_id == "use-center":
                # Use center points
                center_x = (bounds[0] + bounds[2]) / 2
                center_y = (bounds[1] + bounds[3]) / 2
                quarter_width = (bounds[2] - bounds[0]) / 4
                quarter_height = (bounds[3] - bounds[1]) / 4
                
                utm_x1 = center_x - quarter_width
                utm_y1 = center_y + quarter_height
                utm_x2 = center_x + quarter_width  
                utm_y2 = center_y - quarter_height
                if DEBUG:
                    print(f"DEBUG: Using center coordinates: ({utm_x1}, {utm_y1}) to ({utm_x2}, {utm_y2})")
                return utm_x1, utm_y1, utm_x2, utm_y2, {"display": "block"}
            
            else:
                # Standard auto-fill based on image points
                # Get scaling factors from image data (if image was resized)
                # image_points are in display coordinates, we need to convert to original coordinates
                scale_x = geotiff_info.get("scale_x", 1.0)
                scale_y = geotiff_info.get("scale_y", 1.0)
                
                # Convert display coordinates to original image coordinates
                orig_x1 = image_points[0][0] * scale_x
                orig_y1 = image_points[0][1] * scale_y
                orig_x2 = image_points[1][0] * scale_x
                orig_y2 = image_points[1][1] * scale_y
                
                # Calculate pixel to UTM conversion (using original image size)
                utm_width = bounds[2] - bounds[0]  # right - left
                utm_height = bounds[3] - bounds[1]  # top - bottom
                
                x_scale = utm_width / img_size[0]
                y_scale = utm_height / img_size[1]
                
                # Convert original image coordinates to UTM
                utm_x1 = bounds[0] + orig_x1 * x_scale
                utm_y1 = bounds[3] - orig_y1 * y_scale  # Flip Y
                utm_x2 = bounds[0] + orig_x2 * x_scale
                utm_y2 = bounds[3] - orig_y2 * y_scale  # Flip Y
                
                return utm_x1, utm_y1, utm_x2, utm_y2, {"display": "block"}
            
        except Exception as e:
            print(f"Error auto-filling UTM coordinates: {e}")
    
    return None, None, None, None, {"display": "block"}

@callback(
    Output("satellite-overlay-plot", "figure"),
    Output("transformation-info", "children"),
    Input("file-dropdown", "value"),
    Input("uploaded-image-data", "data"),
    Input("trajectory-points-store", "data"),
    Input("image-points-store", "data"),
    Input("point-a-x", "value"),
    Input("point-a-y", "value"),
    Input("point-b-x", "value"),
    Input("point-b-y", "value"),
    prevent_initial_call=True
)
def create_satellite_overlay(selected_file, image_data, traj_points, img_points, point_a_x, point_a_y, point_b_x, point_b_y):
    """Create the final satellite overlay plot"""
    
    # Check if all required data is available
    if not all([selected_file, image_data, traj_points, img_points, point_a_x, point_a_y, point_b_x, point_b_y]):
        return go.Figure().add_annotation(text="Complete all calibration steps", showarrow=False), ""
    
    if len(traj_points) != 2:
        return go.Figure().add_annotation(text="Select 2 points on trajectory", showarrow=False), ""
    
    try:
        # Load trajectory data
        df = load_historical_data(selected_file)
        if df.empty:
            return go.Figure().add_annotation(text="No trajectory data available", showarrow=False), ""
        
        # Extract trajectory coordinates
        if "Time from start[s]" in df.columns:
            x, y = df["X[m]"], df["Y[m]"]
        else:
            return go.Figure().add_annotation(text="Invalid file format", showarrow=False), ""
        
        # Get trajectory calibration points (Point A and Point B in trajectory space)
        traj_p1 = np.array(traj_points[0])  # [x, y] in trajectory coordinates  
        traj_p2 = np.array(traj_points[1])  # [x, y] in trajectory coordinates
        
        # Get UTM calibration points (Point A and Point B in UTM space)
        utm_p1 = np.array([point_a_x, point_a_y])  # [easting, northing] in UTM
        utm_p2 = np.array([point_b_x, point_b_y])  # [easting, northing] in UTM

        if DEBUG:
            print(f"DEBUG: Traj calibration points: {traj_p1} -> {traj_p2}")
            print(f"DEBUG: UTM calibration points: {utm_p1} -> {utm_p2}")
        
        # Calculate trajectory range and UTM range
        traj_range = traj_p2 - traj_p1  # [dx, dy] in trajectory space
        utm_range = utm_p2 - utm_p1     # [dx, dy] in UTM space

        if DEBUG:
            print(f"DEBUG: Trajectory range: {traj_range}")
            print(f"DEBUG: UTM range: {utm_range}")

        # Normalize all trajectory points relative to calibration points
        traj_x_norm = (x.values - traj_p1[0]) / traj_range[0] if abs(traj_range[0]) > 1e-10 else np.zeros_like(x.values)
        traj_y_norm = (y.values - traj_p1[1]) / traj_range[1] if abs(traj_range[1]) > 1e-10 else np.zeros_like(y.values)
        
        # Apply normalized positions to UTM range  
        utm_x = utm_p1[0] + traj_x_norm * utm_range[0]
        utm_y = utm_p1[1] + traj_y_norm * utm_range[1]

        if DEBUG:
            print(f"DEBUG: Transformed trajectory to UTM range: ({utm_x.min():.1f}, {utm_y.min():.1f}) to ({utm_x.max():.1f}, {utm_y.max():.1f})")
        
        # Convert UTM coordinates to pixel coordinates for display
        geotiff_info = image_data.get("geotiff_info", {})
        if geotiff_info.get("is_geotiff") and geotiff_info.get("utm_bounds"):
            utm_bounds = geotiff_info["utm_bounds"]  # [left, bottom, right, top]
            display_width = image_data["width"]
            display_height = image_data["height"]
            
            # Convert UTM to pixel coordinates
            img_x = (utm_x - utm_bounds[0]) / (utm_bounds[2] - utm_bounds[0]) * display_width
            img_y = (utm_bounds[3] - utm_y) / (utm_bounds[3] - utm_bounds[1]) * display_height

            if DEBUG:
                print(f"DEBUG: Converted UTM range ({utm_x.min():.1f}, {utm_y.min():.1f}) to ({utm_x.max():.1f}, {utm_y.max():.1f})")
                print(f"DEBUG: to pixel range ({img_x.min():.1f}, {img_y.min():.1f}) to ({img_x.max():.1f}, {img_y.max():.1f})")
        else:
            # For non-GeoTIFF, assume output is already in pixel coordinates
            img_x, img_y = utm_x, utm_y
        
        # Create figure with satellite background
        fig = go.Figure()
        
        # Add satellite image as background
        fig.add_layout_image(
            dict(
                source=image_data["contents"],
                xref="x", yref="y",
                x=0, y=0,
                sizex=image_data["width"], 
                sizey=image_data["height"],
                sizing="stretch",
                opacity=0.8,
                layer="below"
            )
        )
        
        # Add trajectory overlay
        fig.add_trace(go.Scatter(
            x=img_x, y=img_y,
            mode="lines+markers",
            line=dict(color="red", width=3),
            marker=dict(size=4, color="red"),
            name="IMU Trajectory"
        ))
        
        # Add calibration points - show where trajectory calibration points map to in UTM
        # These are just our Point A and Point B UTM coordinates
        traj_cal_utm_x = np.array([utm_p1[0], utm_p2[0]])
        traj_cal_utm_y = np.array([utm_p1[1], utm_p2[1]])
        
        # Convert calibration points from UTM to pixel coordinates  
        if geotiff_info.get("is_geotiff") and geotiff_info.get("utm_bounds"):
            traj_cal_x = (traj_cal_utm_x - utm_bounds[0]) / (utm_bounds[2] - utm_bounds[0]) * display_width
            traj_cal_y = (utm_bounds[3] - traj_cal_utm_y) / (utm_bounds[3] - utm_bounds[1]) * display_height
        else:
            traj_cal_x, traj_cal_y = traj_cal_utm_x, traj_cal_utm_y
        
        fig.add_trace(go.Scatter(
            x=traj_cal_x,
            y=traj_cal_y,
            mode="markers",
            marker=dict(size=15, color="yellow", symbol="star", line=dict(width=2, color="black")),
            name="Trajectory Calibration Points",
            text=[f"Traj Point A: ({traj_points[0][0]:.1f}, {traj_points[0][1]:.1f})", 
                  f"Traj Point B: ({traj_points[1][0]:.1f}, {traj_points[1][1]:.1f})"],
            hovertemplate="%{text}<extra></extra>"
        ))
        
        # Add UTM calibration points converted to pixel coordinates for reference
        geotiff_info = image_data.get("geotiff_info", {})
        if geotiff_info.get("is_geotiff") and geotiff_info.get("utm_bounds"):
            utm_bounds = geotiff_info["utm_bounds"]  # [left, bottom, right, top]
            utm_left, utm_bottom, utm_right, utm_top = utm_bounds
            
            # Convert UTM points to pixel coordinates for display
            pixel_points = []
            for i, (utm_x, utm_y) in enumerate(img_points):
                # Convert UTM to normalized coordinates (0-1)
                norm_x = (utm_x - utm_left) / (utm_right - utm_left)
                norm_y = (utm_y - utm_bottom) / (utm_top - utm_bottom)
                
                # Convert to pixel coordinates
                pixel_x = norm_x * image_data["width"]
                pixel_y = (1 - norm_y) * image_data["height"]  # Flip Y
                pixel_points.append((pixel_x, pixel_y))
            
            fig.add_trace(go.Scatter(
                x=[pixel_points[0][0], pixel_points[1][0]],
                y=[pixel_points[0][1], pixel_points[1][1]], 
                mode="markers",
                marker=dict(size=12, color="cyan", symbol="diamond", line=dict(width=2, color="blue")),
                name="Image Calibration Points",
                text=[f"Point A: UTM({img_points[0][0]:.0f}, {img_points[0][1]:.0f})", 
                      f"Point B: UTM({img_points[1][0]:.0f}, {img_points[1][1]:.0f})"],
                hovertemplate="%{text}<extra></extra>"
            ))
        
        fig.update_layout(
            title="Satellite Overlay - IMU Trajectory",
            xaxis=dict(range=[0, image_data["width"]], showgrid=False),
            yaxis=dict(range=[image_data["height"], 0], showgrid=False),
            showlegend=True,
            height=600,
            margin=dict(l=50, r=50, t=50, b=50)
        )
        
        # Create transformation info
        traj_distance = np.linalg.norm(traj_range)
        utm_distance = np.linalg.norm(utm_range)
        scale_factor = utm_distance / traj_distance if traj_distance > 1e-10 else 1.0
        
        info = html.Div([
            html.Small(f"✅ Normalized transformation | Scale: {scale_factor:.2f} m/unit | Trajectory points: {len(x)} | File: {Path(selected_file).stem}", 
                      className="text-success")
        ])
        
        return fig, info
        
    except Exception as e:
        return go.Figure().add_annotation(text=f"Error: {str(e)}", showarrow=False), f"❌ Error: {str(e)}"

# -------------------------------------------------------------
# Cleanup and Signal Handling
# -------------------------------------------------------------

def cleanup():
    """Cleanup function called on exit"""
    print("[Offline Viewer] Cleaning up...")

import atexit
atexit.register(cleanup)

# Coordinate bar callbacks for precise point selection
@callback(
    [Output("utm-boundaries-info", "children"),
     Output("coordinate-selection-section", "style"),
     Output("point-a-x", "value"),
     Output("point-a-y", "value"),
     Output("point-b-x", "value"),
     Output("point-b-y", "value")],
    [Input("uploaded-image-data", "data")],
    prevent_initial_call=True
)
def update_utm_coordinate_inputs(image_data):
    """Update UTM coordinate boundaries info and set default middle values"""
    if not image_data:
        return "", {"display": "none"}, None, None, None, None
    
    # Get GeoTIFF info for UTM coordinate conversion
    geotiff_info = image_data.get("geotiff_info", {})
    if not geotiff_info.get("is_geotiff") or not geotiff_info.get("utm_bounds"):
        # For non-GeoTIFF, show pixel coordinates
        return html.Div([
            html.Div("📍 Non-GeoTIFF Image", className="alert alert-info"),
            html.Small("This image doesn't contain UTM coordinate information. You can still use pixel coordinates.", className="text-muted")
        ]), {"display": "block"}, 0, 0, 100, 100
    
    # Extract UTM bounds
    utm_bounds = geotiff_info["utm_bounds"]  # [left, bottom, right, top]
    utm_left, utm_bottom, utm_right, utm_top = utm_bounds
    utm_zone = geotiff_info.get("utm_zone", "Unknown")
    
    # Calculate default values: Point A at 1/3, Point B at 2/3 of the range
    range_x = utm_right - utm_left
    range_y = utm_top - utm_bottom
    
    point_a_x = round(utm_left + range_x * 0.33, 1)  # 1/3 from left
    point_a_y = round(utm_bottom + range_y * 0.33, 1)  # 1/3 from bottom
    point_b_x = round(utm_left + range_x * 0.67, 1)  # 2/3 from left  
    point_b_y = round(utm_bottom + range_y * 0.67, 1)  # 2/3 from bottom
    
    # Create boundaries info display
    boundaries_info = html.Div([
        html.Div([
            html.Strong("🗺️ UTM Coordinate Boundaries:", className="text-primary"),
            html.Br(),
            html.Small(f"Zone: {utm_zone}", className="text-muted d-block mb-2"),
        ]),
        html.Div([
            html.Div([
                html.Strong("X (Easting): "),
                html.Span(f"{utm_left:.1f}", className="text-success"),
                html.Span(" → ", className="mx-2"),
                html.Span(f"{utm_right:.1f}", className="text-success"),
                html.Span(f" (Range: {range_x:.1f}m)", className="text-muted ms-2")
            ], className="mb-1"),
            html.Div([
                html.Strong("Y (Northing): "),
                html.Span(f"{utm_bottom:.1f}", className="text-success"),
                html.Span(" → ", className="mx-2"),
                html.Span(f"{utm_top:.1f}", className="text-success"),
                html.Span(f" (Range: {range_y:.1f}m)", className="text-muted ms-2")
            ])
        ], className="border rounded p-2 bg-light")
    ])
    
    return boundaries_info, {"display": "block"}, point_a_x, point_a_y, point_b_x, point_b_y



@callback(
    [Output("image-points-store", "data", allow_duplicate=True)],
    [Input("point-a-x", "value"),
     Input("point-a-y", "value"),
     Input("point-b-x", "value"),
     Input("point-b-y", "value")],
    prevent_initial_call=True
)
def handle_coordinate_changes(point_a_x, point_a_y, point_b_x, point_b_y):
    """Handle changes to the coordinate inputs and update image points"""
    points = []
    
    # Add Point A if both coordinates are provided
    if point_a_x is not None and point_a_y is not None:
        points.append([point_a_x, point_a_y])
        if DEBUG:
            print(f"DEBUG: Point A set to: [{point_a_x}, {point_a_y}]")
    
    # Add Point B if both coordinates are provided
    if point_b_x is not None and point_b_y is not None:
        points.append([point_b_x, point_b_y])
        if DEBUG:
            print(f"DEBUG: Point B set to: [{point_b_x}, {point_b_y}]")
    
    return [points]

# Signal handlers
def signal_handler(signum, frame):
    cleanup()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# -------------------------------------------------------------
if __name__ == "__main__":
    # Disable redundant logging
    # Disable Flask/Werkzeug logs
    werkzeug_logger = python_logging.getLogger('werkzeug')
    werkzeug_logger.setLevel(python_logging.ERROR)
    # Disable Dash logs  
    dash_logger = python_logging.getLogger('dash')
    dash_logger.setLevel(python_logging.ERROR)
    print("[Offline Viewer] Starting Air Navigator Offline Data Viewer...")
    available_files = len(get_historical_files())
    print(f"[Offline Viewer] Found {available_files} historical data file(s)")
    app.run(debug=False, host='127.0.0.1', port=8051)  # Different port from main UI