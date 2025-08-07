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

# Dash imports
import dash
from dash import dcc, html, Input, Output, State, callback
import plotly.graph_objects as go
import plotly.express as px

# -------------------------------------------------------------
# Helper Functions for Offline Data Analysis
# -------------------------------------------------------------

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
    
    # Controls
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
            ])
        ], className="col-md-6"),

    ], className="row mb-4"),
    
    # Plot area
    html.Div(id="plot-container"),
    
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
# Cleanup and Signal Handling
# -------------------------------------------------------------

def cleanup():
    """Cleanup function called on exit"""
    print("[Offline Viewer] Cleaning up...")

import atexit
atexit.register(cleanup)

# Signal handlers
def signal_handler(signum, frame):
    cleanup()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# -------------------------------------------------------------
if __name__ == "__main__":
    print("[Offline Viewer] Starting Air Navigator Offline Data Viewer...")
    available_files = len(get_historical_files())
    print(f"[Offline Viewer] Found {available_files} historical data file(s)")
    app.run(debug=False, host='127.0.0.1', port=8051)  # Different port from main UI