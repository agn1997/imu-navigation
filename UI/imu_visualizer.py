"""IMU Visualizer - Properly separated version with working compass"""
import os, pathlib, signal, sys, threading, time
from typing import Dict, Any, Optional, List
import numpy as np, pandas as pd
import dash
from dash import html, dcc, callback, Input, Output, State
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

# Import configuration
from config import CONFIG, algorithms, ui, paths, logging, get_algorithm_display_options

# Import separated components
from layout_components import (
    create_main_layout, 
    create_compass_widget, 
    create_dual_compass, 
    create_single_compass,
    COLORS
)
from algorithm_manager import AlgorithmManager


# Algorithm management now imported from separate file

# Dash App Setup
APP_START_TIME = datetime.now()
algo_manager = AlgorithmManager()
app = dash.Dash(__name__, external_stylesheets=ui.EXTERNAL_STYLESHEETS, suppress_callback_exceptions=True)
app.title = ui.APP_TITLE

# Create algorithm options from configuration
algo_options = get_algorithm_display_options()

# Use the separated layout
app.layout = create_main_layout(algo_options)


# Real working callbacks using separated algorithm manager
@callback(
    Output("btn-start", "disabled"),
    Output("btn-stop", "disabled"),
    Output("status-led", "children"),
    Output("status-led", "style"),
    Input("btn-start", "n_clicks"),
    Input("btn-stop", "n_clicks"),
    State("algo-dropdown", "value"),
    prevent_initial_call=True
)
def manage_algorithm(start_clicks, stop_clicks, selected_algo):
    ctx = dash.callback_context.triggered_id

    if ctx == "btn-start":
        if not selected_algo:
            return False, True, "No algorithm selected", {"color": "white", "backgroundColor": COLORS['warning']}

        if algo_manager.start_algorithm(selected_algo):
            return True, False, "Running", {"color": "white", "backgroundColor": COLORS['success']}
        else:
            return False, True, "Failed to start", {"color": "white", "backgroundColor": COLORS['danger']}

    elif ctx == "btn-stop":
        algo_manager.stop_current()
        return False, True, "Stopped", {"color": "white", "backgroundColor": COLORS['muted']}

    # Default state
    if algo_manager.is_running():
        print("running")

        return True, False, "Running", {"color": "white", "backgroundColor": COLORS['success']}
    else:
        print("stopped")
        return False, True, "Stopped", {"color": "white", "backgroundColor": COLORS['muted']}



@callback(
    Output("btn-calibrate-north", "children"),
    Output("btn-calibrate-north", "className"),
    Input("btn-calibrate-north", "n_clicks"),
    prevent_initial_call=True
)
def handle_calibrate_north(n_clicks):
    if n_clicks and algo_manager.calibrate_north():
        return "✅ North Calibrated", "btn btn-success btn-sm"
    else:
        return "❌ Calibration Failed", "btn btn-warning btn-sm"


@callback(
    Output("compass-container", "children"),
    Output("current-heading", "children"),
    Input("timer", "n_intervals")
)
def update_compass(timer_clicks):
    has_angle = algo_manager.has_angle_data()
    sensor_heading = algo_manager.get_sensor_heading()
    compass_heading = algo_manager.get_compass_heading()
    arrow_heading = algo_manager.current_arrow_heading
    
    # Simple compass: only show angle from calibrated north
    if compass_heading is not None:
        # Calibrated - show angle from your calibrated north
        compass_content = create_single_compass("North", compass_heading, COLORS['primary'])
        heading_text = f"{compass_heading:.0f}° from North"
    elif arrow_heading is not None:
        # Not calibrated yet - show current arrow direction
        compass_content = create_single_compass("Arrow", arrow_heading, COLORS['warning'])
        heading_text = f"Arrow: {arrow_heading:.0f}° (Press Calibrate)"
    else:
        # No movement detected
        compass_content = create_single_compass("No Direction", None, COLORS['muted'])
        heading_text = "No movement detected"
    
    return compass_content, heading_text


@callback(
    Output("plot-container", "children"),
    Output("Distance-data", "children"),
    Output("Duration-data", "children"),
    Output("ximu-status-led", "children"),
    Output("data-count", "data"),
    Input("timer", "n_intervals"),
    State("plot-mode", "data"),
    State("show-arrows", "data")
)
def update_plot(timer_clicks, plot_mode, show_arrows):
    df = algo_manager.get_current_data()

    if df is None or df.empty:
        no_data_div = html.Div([html.H5("No data available", style={"textAlign": "center", "color": COLORS['muted']})])
        return no_data_div, "0 m", "0:00:00", "No device", 0

    elapsed = datetime.now() - APP_START_TIME
    duration_str = str(elapsed).split('.')[0]

    status_text = "Running" if algo_manager.is_running() else "Stopped"

    # Update current arrow heading for compass synchronization
    algo_manager.update_current_arrow_heading()

    # Create plot using imported layout components
    x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
    data_count = len(df)
    show_direction_arrows = show_arrows and "arrows" in show_arrows

    if plot_mode == "3d":
        fig.update_layout(
            title="Live IMU Position Tracking (3D)",
            scene=dict(
                aspectmode='cube',
                xaxis=dict(
                    title="X[m]",
                    color="white",
                    gridcolor="white",
                    zerolinecolor="white",
                    showbackground=False
                ),
                yaxis=dict(
                    title="Y[m]",
                    color="white",
                    gridcolor="white",
                    zerolinecolor="white",
                    showbackground=False
                ),
                zaxis=dict(
                    title="Z[m]",
                    color="white",
                    gridcolor="white",
                    zerolinecolor="white",
                    showbackground=False
                )
            ),
            showlegend=False,
            height=900,
            margin=dict(t=30, b=20, l=30, r=20),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
    else:
        fig = go.Figure([go.Scatter(
            x=x, y=y,
            mode="lines+markers",
            line=dict(color=COLORS['primary'], width=3),
            marker=dict(size=4, color=COLORS['primary']),
            name="Position"
        )])
        
        # Add single direction arrow at current position (like Waze)
        if show_direction_arrows and len(df) >= 2:  # Reduce minimum points needed
            # Find current direction from recent movement
            min_segment_distance = 0.05  # Much smaller minimum distance for testing
            current_heading = None
            
            # Look backwards from the end to find ANY movement segment
            for lookback in range(2, min(len(df), 15)):  # Check more points
                start_idx = len(df) - lookback
                end_idx = len(df) - 1
                
                start_x, start_y = df.iloc[start_idx]["X[m]"], df.iloc[start_idx]["Y[m]"]
                end_x, end_y = df.iloc[end_idx]["X[m]"], df.iloc[end_idx]["Y[m]"]
                
                dx, dy = end_x - start_x, end_y - start_y
                distance = np.sqrt(dx**2 + dy**2)
                
                if distance >= min_segment_distance:
                    # Calculate heading (0° = East, 90° = North, CCW)
                    heading_rad = np.arctan2(dy, dx)
                    current_heading = np.degrees(heading_rad)
                    break
            
            # Current position (always show this)
            current_x, current_y = df.iloc[-1]["X[m]"], df.iloc[-1]["Y[m]"]
            
            if current_heading is not None:
                # Calculate arrow endpoint (small arrow pointing in direction of movement)
                arrow_length = max(0.3, min(1.0, distance * 0.5))  # Dynamic arrow size
                arrow_end_x = current_x + arrow_length * np.cos(np.radians(current_heading))
                arrow_end_y = current_y + arrow_length * np.sin(np.radians(current_heading))
                
                # Add the navigation arrow
                fig.add_annotation(
                    x=arrow_end_x, y=arrow_end_y,
                    ax=current_x, ay=current_y,
                    xref='x', yref='y',
                    axref='x', ayref='y',
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=2.5,
                    arrowwidth=5,
                    arrowcolor="#FF4444",
                    text="",  # No text for clean look
                )
            else:
                # Show arrow pointing north if no movement detected
                arrow_length = 0.5
                arrow_end_x = current_x
                arrow_end_y = current_y + arrow_length
                
                fig.add_annotation(
                    x=arrow_end_x, y=arrow_end_y,
                    ax=current_x, ay=current_y,
                    xref='x', yref='y',
                    axref='x', ayref='y',
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=2.5,
                    arrowwidth=5,
                    arrowcolor="#FFAA00",  # Orange for "no direction"
                    text="",
                )
            
            # Always add current position marker
            fig.add_trace(go.Scatter(
                x=[current_x], y=[current_y],
                mode="markers",
                marker=dict(
                    size=14,
                    color="#FF4444" if current_heading is not None else "#FFAA00",
                    symbol="circle",
                    line=dict(width=3, color="white")
                ),
                name="Current Position",
                showlegend=False
            ))

        fig.update_layout(
            title="Live IMU Position Tracking (2D)" + (" with Direction Arrows" if show_direction_arrows else ""),
            xaxis=dict(
                title="X[m]",
                color="white",  # Axis title + tick labels
                gridcolor="white",  # Grid lines
                zerolinecolor="white",  # Zero line
                scaleanchor="y",
                scaleratio=1
            ),
            yaxis=dict(
                title="Y[m]",
                color="white",
                gridcolor="white",
                zerolinecolor="white"
            ),
            showlegend=False,
            height=900,
            margin=dict(t=30, b=20, l=30, r=20),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )

    # Create plot container using imported layout
    plot_container = html.Div([
        dcc.Graph(
            figure=fig,
            config={
                "displayModeBar": True,
                "scrollZoom": True,
                "doubleClick": "autosize"
            }
        ),
        html.P([
            f"Algorithm: {algo_manager.current_algorithm.name if algo_manager.current_algorithm else 'None'} | ",
            f"Points: {data_count} | ",
            f"Arrow: {algo_manager.current_arrow_heading:.1f}°" if algo_manager.current_arrow_heading else "Arrow: None"
        ], style={"textAlign": "center", "color": COLORS['muted'], "fontSize": "12px"})
    ])

    distance_int = int(distance)
    return plot_container, str(distance_int), duration_str, status_text, str(data_count)


def start_default_algorithm(selected_algo: str):
    if not selected_algo:
        return False, True, "No algorithm selected", {"color": "white", "backgroundColor": COLORS['warning']}

    if algo_manager.start_algorithm(selected_algo):
        return True, False, "Running", {"color": "white", "backgroundColor": COLORS['success']}
    else:
        return False, True, "Failed to start", {"color": "white", "backgroundColor": COLORS['danger']}


# Cleanup and signal handling
def cleanup():
    """Cleanup function called on exit"""
    print("[UI] Cleaning up...")
    algo_manager.stop_current()

import atexit
atexit.register(cleanup)

# Signal handlers
def signal_handler(signum, frame):
    cleanup()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

if __name__ == "__main__":
    print("[UI] Starting properly separated Air Navigator...")
    print(f"[UI] Available algorithms: {algo_manager.get_available_algorithms()}")
    
    # Configure logging to reduce noise
    if logging.DISABLE_DASH_LOGS or logging.DISABLE_WERKZEUG_LOGS:
        import logging as python_logging
        
        if logging.DISABLE_WERKZEUG_LOGS:
            # Disable Flask/Werkzeug logs (including HTTP requests)
            werkzeug_logger = python_logging.getLogger('werkzeug')
            werkzeug_logger.setLevel(python_logging.ERROR)
            
        if logging.DISABLE_DASH_LOGS:
            # Disable Dash logs and Flask app errors for cleaner output
            dash_logger = python_logging.getLogger('dash')
            dash_logger.setLevel(python_logging.ERROR)
            
            # Also suppress Flask app errors when we want clean output
            flask_logger = python_logging.getLogger('app')
            flask_logger.setLevel(python_logging.ERROR)
    
    start_default_algorithm(algorithms.DEFAULT_ALGORITHM)
    app.run(debug=ui.DEBUG_MODE, host=ui.HOST, port=ui.PORT)