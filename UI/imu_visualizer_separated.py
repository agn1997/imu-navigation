"""IMU Visualizer - Properly separated version with working compass"""
import os, pathlib, signal, sys, threading, time
from typing import Dict, Any, Optional, List
import numpy as np, pandas as pd
import dash
from dash import html, dcc, callback, Input, Output, State
import plotly.graph_objects as go
import plotly.express as px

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
algo_manager = AlgorithmManager()
app = dash.Dash(__name__, external_stylesheets=["https://stackpath.bootstrapcdn.com/bootstrap/4.5.2/css/bootstrap.min.css"])
app.title = "Air Navigator Control"

# Create algorithm options using the imported layout
algo_options = []
for algo_name in algo_manager.get_available_algorithms():
    display_name = algo_name.replace("_", " ").title()
    algo_options.append({"label": display_name, "value": algo_name})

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
        return True, False, "Running", {"color": "white", "backgroundColor": COLORS['success']}
    else:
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
    
    # Determine display mode based on data and calibration state
    if has_angle and algo_manager.is_calibrated:
        # DUAL COMPASS MODE: Show sensor heading + calibrated heading
        compass_content = create_dual_compass(sensor_heading, compass_heading)
        
        if sensor_heading is not None and compass_heading is not None:
            heading_text = f"S:{sensor_heading:.0f}° | C:{compass_heading:.0f}°"
        elif sensor_heading is not None:
            heading_text = f"Sensor: {sensor_heading:.0f}°"
        else:
            heading_text = "No data"
            
    else:
        # SINGLE COMPASS MODE: Show calculated or calibrated heading
        if has_angle and sensor_heading is not None:
            # Use sensor data
            compass_content = create_single_compass("Sensor Heading", sensor_heading, COLORS['secondary'])
            heading_text = f"{sensor_heading:.0f}°"
        elif compass_heading is not None:
            # Use calibrated movement-based heading
            compass_content = create_single_compass("Movement Heading", compass_heading, COLORS['primary'])
            heading_text = f"{compass_heading:.0f}°"
        else:
            # No heading available
            compass_content = create_single_compass("No Heading", None, COLORS['muted'])
            heading_text = "Not calibrated" if not algo_manager.is_calibrated else "No movement"
    
    return compass_content, heading_text


@callback(
    Output("plot-container", "children"),
    Output("data-count", "children"),
    Input("timer", "n_intervals"),
    State("plot-mode", "value"),
    State("show-arrows", "value")
)
def update_plot(timer_clicks, plot_mode, show_arrows):
    df = algo_manager.get_current_data()

    if df is None or df.empty:
        return html.Div([html.H5("No data available", style={"textAlign": "center", "color": COLORS['muted']})]), "0"

    # Create plot using imported layout components
    x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
    data_count = len(df)
    show_direction_arrows = show_arrows and "arrows" in show_arrows

    if plot_mode == "3d":
        fig = go.Figure([go.Scatter3d(
            x=x, y=y, z=z,
            mode="lines+markers",
            line=dict(color=COLORS['primary'], width=3),
            marker=dict(size=2, color=COLORS['primary']),
            name="Position"
        )])
        
        fig.update_layout(
            scene=dict(
                xaxis_title="X[m]",
                yaxis_title="Y[m]",
                zaxis_title="Z[m]",
                aspectmode='cube'
            ),
            title="Live IMU Position Tracking (3D)",
            showlegend=False,
            height=600
        )
    else:
        fig = go.Figure([go.Scatter(
            x=x, y=y,
            mode="lines+markers",
            line=dict(color=COLORS['primary'], width=3),
            marker=dict(size=4, color=COLORS['primary']),
            name="Position"
        )])
        
        # Add 2D arrows if enabled
        if show_direction_arrows and len(df) >= 2:
            annotations = []
            min_distance = 0.5
            max_arrows = 8
            
            movements = []
            for i in range(1, len(df)):
                start_x, start_y = df.iloc[i-1]["X[m]"], df.iloc[i-1]["Y[m]"]
                end_x, end_y = df.iloc[i]["X[m]"], df.iloc[i]["Y[m]"]
                distance = np.sqrt((end_x - start_x)**2 + (end_y - start_y)**2)
                
                if distance >= min_distance:
                    movements.append((i, start_x, start_y, end_x, end_y, distance))
            
            movements.sort(key=lambda x: x[5], reverse=True)
            movements = movements[:max_arrows]
            movements.sort(key=lambda x: x[0])
            
            for _, start_x, start_y, end_x, end_y, distance in movements:
                annotations.append(dict(
                    x=end_x, y=end_y,
                    ax=start_x, ay=start_y,
                    xref='x', yref='y',
                    axref='x', ayref='y',
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=1.2,
                    arrowwidth=2.5,
                    arrowcolor="#ff6b6b",
                    text=f"→ {distance:.1f}m",
                    textangle=0,
                    font=dict(color="#ff6b6b", size=9),
                    bgcolor="rgba(255, 255, 255, 0.9)",
                    bordercolor="#ff6b6b",
                    borderwidth=1,
                    borderpad=2
                ))
            
            fig.update_layout(annotations=annotations)
        
        fig.update_layout(
            xaxis_title="X[m]",
            yaxis_title="Y[m]",
            title="Live IMU Position Tracking (2D)" + (" with Direction Arrows" if show_direction_arrows else ""),
            xaxis=dict(scaleanchor="y", scaleratio=1),
            showlegend=False,
            height=600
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
        html.P(f"Algorithm: {algo_manager.current_algorithm.name if algo_manager.current_algorithm else 'None'}",
               style={"textAlign": "center", "color": COLORS['muted'], "fontSize": "12px"})
    ])
    
    return plot_container, str(data_count)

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
    app.run(debug=False, host='127.0.0.1', port=8055)