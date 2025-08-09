"""IMU Visualizer - Properly separated version with working compass"""
import os, pathlib, signal, sys, threading, time
from typing import Dict, Any, Optional, List
import numpy as np, pandas as pd
import dash
from dash import html, dcc, callback, Input, Output, State
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import logging
import logging.handlers

# Import configuration
from config import CONFIG, algorithms, ui, paths, logging as log_config, map_preview, get_algorithm_display_options

def setup_logger(name="air_navigator_ui"):
    """Setup logger based on config settings"""
    import logging as python_logging  # Use explicit import to avoid confusion
    logger = python_logging.getLogger(name)
    logger.setLevel(getattr(python_logging, log_config.LOG_LEVEL))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = python_logging.Formatter(
        log_config.LOG_FORMAT,
        datefmt=log_config.LOG_DATE_FORMAT
    )
    
    # Console handler
    if log_config.ENABLE_CONSOLE_LOGGING:
        console_handler = python_logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler (if enabled)
    if log_config.ENABLE_FILE_LOGGING:
        # Create logs directory if it doesn't exist
        log_dir = os.path.dirname(log_config.LOG_FILE_PATH)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # Rotating file handler
        file_handler = python_logging.handlers.RotatingFileHandler(
            log_config.LOG_FILE_PATH,
            maxBytes=log_config.MAX_LOG_SIZE_MB * 1024 * 1024,
            backupCount=log_config.LOG_BACKUP_COUNT
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

# Initialize logger
logger = setup_logger()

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

        logger.info(f"Starting algorithm: {selected_algo}")
        if algo_manager.start_algorithm(selected_algo):
            logger.info(f"Algorithm '{selected_algo}' started successfully")
            return True, False, "Running", {"color": "white", "backgroundColor": COLORS['success']}
        else:
            logger.error(f"Failed to start algorithm: {selected_algo}")
            return False, True, "Failed to start", {"color": "white", "backgroundColor": COLORS['danger']}

    elif ctx == "btn-stop":
        logger.info("Stopping current algorithm")
        algo_manager.stop_current()
        logger.info("Algorithm stopped by user")
        return False, True, "Stopped", {"color": "white", "backgroundColor": COLORS['muted']}

    # Default state
    if algo_manager.is_running():
        logger.info("Algorithm started successfully")

        return True, False, "Running", {"color": "white", "backgroundColor": COLORS['success']}
    else:
        logger.info("Algorithm stopped")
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
    State("show-arrows", "data"),
    State("calibration-point-a", "data"),
    State("calibration-point-b", "data")
)
def update_plot(timer_clicks, plot_mode, show_arrows, point_a, point_b, fig=None, map_calibrated=None):
    df = algo_manager.get_current_data()

    if df is None or df.empty:
        logger.debug("No position data available for visualization")
        no_data_div = html.Div([html.H5("No data available", style={"textAlign": "center", "color": COLORS['muted']})])
        return no_data_div, "0 m", "0:00:00", "No device", 0
    
    logger.debug(f"Updating plot with {len(df)} data points, mode: {plot_mode}, arrows: {show_arrows}")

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
            plot_bgcolor='rgba(0,0,0,0)' if not map_calibrated else 'rgba(0,0,0,0)'  # Ensure transparent background in map mode
        )
    else:
        # Check if both calibration points are set for map overlay
        map_calibrated = point_a is not None and point_b is not None
        utm_trajectory = None
        
        if map_calibrated:
            # Transform trajectory to UTM coordinates for map overlay
            utm_trajectory = transform_trajectory_to_utm(
                df, point_a, point_b, 
                map_preview.MAP_POINT_A, map_preview.MAP_POINT_B
            )
            
            if utm_trajectory is not None:
                utm_x, utm_y = utm_trajectory
                logger.debug(f"Using UTM-transformed trajectory with {len(utm_x)} points")
                
                # Use UTM coordinates for the main trajectory
                fig = go.Figure()
                
                # Add satellite map as background
                map_image, img_size = load_map_preview_image()
                geotiff_info = extract_geotiff_bounds(map_preview.MAP_IMAGE_PATH)
                
                if map_image and geotiff_info:
                    bounds = geotiff_info['bounds']  # (left, bottom, right, top)
                    
                    # Add satellite image as background
                    # From the logs: trajectory bounds are X=[670207-670272], Y=[3558241-3558284]
                    # Map bounds are: left=670128, bottom=3558146, right=670530, top=3558456
                    logger.debug(f"Map bounds: left={bounds[0]:.1f}, bottom={bounds[1]:.1f}, right={bounds[2]:.1f}, top={bounds[3]:.1f}")
                    if utm_x and utm_y:
                        traj_x_min, traj_x_max = min(utm_x), max(utm_x)
                        traj_y_min, traj_y_max = min(utm_y), max(utm_y)
                        logger.debug(f"Trajectory bounds: X=[{traj_x_min:.1f}, {traj_x_max:.1f}], Y=[{traj_y_min:.1f}, {traj_y_max:.1f}]")
                        
                        # Verify calibration points alignment
                        logger.debug(f"Reference Point A: trajectory=({point_a[0]:.2f}, {point_a[1]:.2f}) -> UTM=({map_preview.MAP_POINT_A['x']:.1f}, {map_preview.MAP_POINT_A['y']:.1f})")
                        logger.debug(f"Reference Point B: trajectory=({point_b[0]:.2f}, {point_b[1]:.2f}) -> UTM=({map_preview.MAP_POINT_B['x']:.1f}, {map_preview.MAP_POINT_B['y']:.1f})")
                    
                    # Try a different approach - add image first, then trajectory
                    logger.debug(f"Adding map image: x={bounds[0]:.1f}, y={bounds[1]:.1f}, width={bounds[2]-bounds[0]:.1f}, height={bounds[3]-bounds[1]:.1f}")
                    logger.debug(f"Map reference points: A=({map_preview.MAP_POINT_A['x']:.1f}, {map_preview.MAP_POINT_A['y']:.1f}), B=({map_preview.MAP_POINT_B['x']:.1f}, {map_preview.MAP_POINT_B['y']:.1f})")
                    
                    # Fix image positioning - Plotly uses bottom-left as reference for layout images
                    # But we need to account for the coordinate system
                    map_width = bounds[2] - bounds[0]   # Width in UTM meters
                    map_height = bounds[3] - bounds[1]  # Height in UTM meters
                    
                    fig.add_layout_image(
                        dict(
                            source=map_image,
                            xref="x", yref="y",
                            x=bounds[0],      # Left edge (correct)
                            y=bounds[1],      # Bottom edge (correct for UTM)
                            sizex=map_width,  # Width in UTM meters
                            sizey=map_height, # Height in UTM meters
                            sizing="stretch",
                            opacity=0.9,
                            layer="below",
                            xanchor="left",   # Anchor to left edge
                            yanchor="bottom"  # Anchor to bottom edge (UTM convention)
                        )
                    )
                    logger.debug(f"Added satellite map background: bounds={bounds}")
                else:
                    logger.warning("Could not load map background - using trajectory only")
                
                # Add transformed trajectory
                fig.add_trace(go.Scatter(
                    x=utm_x, y=utm_y,
                    mode="lines+markers",
                    line=dict(color=COLORS['primary'], width=3),
                    marker=dict(size=4, color=COLORS['primary']),
                    name="Position"
                ))
                
                # Set x and y to UTM coordinates for the rest of the function
                x, y = utm_x, utm_y
            else:
                logger.warning("Trajectory transformation failed - using normal trajectory")
                # Fallback to normal trajectory if transformation fails
                fig = go.Figure([go.Scatter(
                    x=x, y=y,
                    mode="lines+markers",
                    line=dict(color=COLORS['primary'], width=3),
                    marker=dict(size=4, color=COLORS['primary']),
                    name="Position"
                )])
        else:
            # Normal trajectory without map background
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
            min_segment_distance = 0.05  # 5cm minimum for responsive arrow tracking
            current_heading = None
            
            # Calculate direction using appropriate coordinate system
            if map_calibrated and utm_trajectory is not None:
                # In UTM mode: calculate direction using transformed coordinates
                utm_x, utm_y = utm_trajectory
                if utm_x and utm_y and len(utm_x) >= 2:
                    # Look backwards from the end to find recent movement segment
                    for lookback in range(2, min(len(utm_x), 8)):
                        start_idx = len(utm_x) - lookback
                        end_idx = len(utm_x) - 1
                        
                        start_x, start_y = utm_x[start_idx], utm_y[start_idx]
                        end_x, end_y = utm_x[end_idx], utm_y[end_idx]
                        
                        dx, dy = end_x - start_x, end_y - start_y
                        distance = np.sqrt(dx**2 + dy**2)
                        
                        if distance >= min_segment_distance:
                            # Calculate heading (0° = East, 90° = North, CCW)
                            heading_rad = np.arctan2(dy, dx)
                            current_heading = np.degrees(heading_rad)
                            logger.debug(f"Arrow direction from UTM coordinates: {current_heading:.1f}°")
                            break
                    
                    current_x, current_y = utm_x[-1], utm_y[-1]
                    logger.debug(f"Current position in UTM mode: ({current_x:.1f}, {current_y:.1f})")
                else:
                    # Fallback to trajectory coordinates
                    current_x, current_y = df.iloc[-1]["X[m]"], df.iloc[-1]["Y[m]"]
            else:
                # In trajectory mode: use original trajectory coordinates
                # Look backwards from the end to find recent movement segment
                for lookback in range(2, min(len(df), 8)):  # Check fewer, more recent points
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
                
                # Use trajectory coordinates in normal mode
                current_x, current_y = df.iloc[-1]["X[m]"], df.iloc[-1]["Y[m]"]
            
            if current_heading is not None:
                # Calculate arrow endpoint - adaptive size based on window
                if ui.ARROW_ADAPTIVE:
                    # Calculate adaptive arrow size based on current window size
                    window_radius = ui.FOLLOW_WINDOW_SIZE
                    arrow_length = window_radius * ui.ARROW_SCALE_FACTOR  # 20% of radius now!
                    # Clamp to min/max sizes
                    arrow_length = max(ui.ARROW_MIN_SIZE, min(arrow_length, ui.ARROW_MAX_SIZE))

                    if log_config.DEBUG_ARROW_SIZING:
                        logger.debug(f"Arrow adaptive sizing: window={window_radius}m, scale={ui.ARROW_SCALE_FACTOR}, arrow={arrow_length}m")
                else:
                    arrow_length = 2.0  # Fallback fixed size
                
                # Create arrow using LINE TRACES instead of annotations (more reliable!)
                arrow_end_x = current_x + arrow_length * np.cos(np.radians(current_heading))
                arrow_end_y = current_y + arrow_length * np.sin(np.radians(current_heading))
                
                # Main arrow line (configurable thickness)
                fig.add_trace(go.Scatter(
                    x=[current_x, arrow_end_x],
                    y=[current_y, arrow_end_y],
                    mode='lines',
                    line=dict(color='#FF0000', width=ui.ARROW_WIDTH),  # Use config width
                    showlegend=False,
                    name="Arrow Line"
                ))
                
                # Arrow head (triangle at the end) - configurable size
                head_size = arrow_length * 0.4  # Head is 40% of arrow length for better visibility
                head_angle1 = np.radians(current_heading + 140)  # Left side of head (wider angle)
                head_angle2 = np.radians(current_heading - 140)  # Right side of head (wider angle)
                
                head_x1 = arrow_end_x + head_size * np.cos(head_angle1)
                head_y1 = arrow_end_y + head_size * np.sin(head_angle1)
                head_x2 = arrow_end_x + head_size * np.cos(head_angle2)
                head_y2 = arrow_end_y + head_size * np.sin(head_angle2)
                
                # Arrow head triangle
                fig.add_trace(go.Scatter(
                    x=[head_x1, arrow_end_x, head_x2, head_x1],
                    y=[head_y1, arrow_end_y, head_y2, head_y1],
                    mode='lines',
                    fill='toself',
                    fillcolor='#FF0000',
                    line=dict(color='#FF0000', width=max(1, ui.ARROW_WIDTH)),  # Head outline at least 1px
                    showlegend=False,
                    name="Arrow Head"
                ))
            else:
                # Show arrow pointing north if no movement detected
                if ui.ARROW_ADAPTIVE:
                    # Calculate adaptive static arrow size (slightly smaller than movement arrow)
                    window_radius = ui.FOLLOW_WINDOW_SIZE
                    arrow_length = window_radius * ui.ARROW_SCALE_FACTOR * 0.8  # 80% of movement arrow
                    # Clamp to min/max sizes
                    arrow_length = max(ui.ARROW_MIN_SIZE, min(arrow_length, ui.ARROW_MAX_SIZE))
                    if log_config.DEBUG_ARROW_SIZING:
                        logger.debug(f"Static arrow adaptive sizing: window={window_radius}m, arrow={arrow_length}m")
                else:
                    arrow_length = 1.5  # Fallback fixed size
                
                # Static arrow pointing north (LINE TRACES approach)
                arrow_end_x = current_x
                arrow_end_y = current_y + arrow_length
                
                # Main arrow line (configurable thickness orange)
                fig.add_trace(go.Scatter(
                    x=[current_x, arrow_end_x],
                    y=[current_y, arrow_end_y],
                    mode='lines',
                    line=dict(color='#FF8800', width=ui.ARROW_WIDTH),  # Use config width
                    showlegend=False,
                    name="Static Arrow Line"
                ))
                
                # Arrow head (triangle pointing north)
                head_size = arrow_length * 0.3  # Head is 30% of arrow length
                head_x1 = arrow_end_x - head_size * 0.5  # Left side of head
                head_x2 = arrow_end_x + head_size * 0.5  # Right side of head
                head_y1 = head_y2 = arrow_end_y - head_size  # Base of triangle
                
                # Arrow head triangle
                fig.add_trace(go.Scatter(
                    x=[head_x1, arrow_end_x, head_x2, head_x1],
                    y=[head_y1, arrow_end_y, head_y2, head_y1],
                    mode='lines',
                    fill='toself',
                    fillcolor='#FF8800',
                    line=dict(color='#FF8800', width=max(1, ui.ARROW_WIDTH)),  # Head outline at least 1px
                    showlegend=False,
                    name="Static Arrow Head"
                ))
            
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
        
        # Add pinned point markers to the plot
        if point_a is not None:
            if map_calibrated and utm_trajectory is not None:
                # Show pinned points at their corresponding UTM map positions
                marker_a_x, marker_a_y = map_preview.MAP_POINT_A['x'], map_preview.MAP_POINT_A['y']
                marker_b_x, marker_b_y = map_preview.MAP_POINT_B['x'], map_preview.MAP_POINT_B['y']
                logger.debug(f"Calibrated mode: Point A marker at UTM ({marker_a_x:.1f}, {marker_a_y:.1f})")
                if point_b is not None:
                    logger.debug(f"Calibrated mode: Point B marker at UTM ({marker_b_x:.1f}, {marker_b_y:.1f})")
            else:
                # Show pinned points at their trajectory positions
                marker_a_x, marker_a_y = point_a[0], point_a[1]
                marker_b_x, marker_b_y = point_b[0] if point_b else 0, point_b[1] if point_b else 0
            
            fig.add_trace(go.Scatter(
                x=[marker_a_x], y=[marker_a_y],
                mode="markers+text",
                marker=dict(
                    size=16,
                    color="#00FF00",  # Green for Point A
                    symbol="star",
                    line=dict(width=3, color="white")
                ),
                text=["A"],
                textposition="middle center",
                textfont=dict(color="white", size=12, family="Arial Black"),
                name="Point A",
                showlegend=False
            ))
        
        if point_b is not None:
            if map_calibrated and utm_trajectory is not None:
                # marker_b_x, marker_b_y already set above
                pass
            else:
                marker_b_x, marker_b_y = point_b[0], point_b[1]
                
            fig.add_trace(go.Scatter(
                x=[marker_b_x], y=[marker_b_y],
                mode="markers+text",
                marker=dict(
                    size=16,
                    color="#0080FF",  # Blue for Point B
                    symbol="star",
                    line=dict(width=3, color="white")
                ),
                text=["B"],
                textposition="middle center",
                textfont=dict(color="white", size=12, family="Arial Black"),
                name="Point B",
                showlegend=False
            ))

        # Auto-follow the current position (like GPS navigation) - from config
        x_range, y_range = None, None
        if len(df) > 1 and ui.AUTO_FOLLOW_ENABLED and not map_calibrated:
            # Only use auto-follow when NOT in map mode - let user see full map when calibrated
            current_x, current_y = df.iloc[-1]["X[m]"], df.iloc[-1]["Y[m]"]
            follow_range = ui.FOLLOW_WINDOW_SIZE  # Use normal follow range for trajectory mode
            
            # FORCE perfect centering - no trail expansion interference
            x_range = [current_x - follow_range, current_x + follow_range]
            y_range = [current_y - follow_range, current_y + follow_range]
            
            logger.debug(f"Auto-follow: center=({current_x:.1f}, {current_y:.1f}), range={follow_range}m, bounds=X[{x_range[0]:.1f}, {x_range[1]:.1f}], Y[{y_range[0]:.1f}, {y_range[1]:.1f}]")
        elif map_calibrated and utm_trajectory is not None:
            # In map mode, center the view on the actual trajectory bounds
            utm_x, utm_y = utm_trajectory
            if utm_x and utm_y:
                traj_x_min, traj_x_max = min(utm_x), max(utm_x)
                traj_y_min, traj_y_max = min(utm_y), max(utm_y)
                
                # Center around the ACTUAL trajectory, not offset
                traj_center_x = (traj_x_min + traj_x_max) / 2
                traj_center_y = (traj_y_min + traj_y_max) / 2
                
                # Show 150m x 150m area around trajectory center (was too big before)
                view_size = 75  # 75m radius = 150m total view
                x_range = [traj_center_x - view_size, traj_center_x + view_size]
                y_range = [traj_center_y - view_size, traj_center_y + view_size]
                
                logger.debug(f"Map mode view: center=({traj_center_x:.1f}, {traj_center_y:.1f}), view X=[{x_range[0]:.1f}, {x_range[1]:.1f}], Y=[{y_range[0]:.1f}, {y_range[1]:.1f}]")
            else:
                # Fallback if no UTM trajectory
                traj_x_min, traj_x_max = min(x), max(x)
                traj_y_min, traj_y_max = min(y), max(y)
                padding = 30
                x_range = [traj_x_min - padding, traj_x_max + padding]
                y_range = [traj_y_min - padding, traj_y_max + padding]
            


        fig.update_layout(
            title=None,  # Remove title to maximize centering
            xaxis=dict(
                title="",  # Remove axis titles for cleaner look
                color="white",
                gridcolor="white",
                zerolinecolor="white",
                scaleanchor="y",
                scaleratio=1,
                range=x_range,
                fixedrange=False,
                showgrid=True,
                zeroline=True,
                showticklabels=True
            ),
            yaxis=dict(
                title="",  # Remove axis titles for cleaner look
                color="white",
                gridcolor="white",
                zerolinecolor="white",
                range=y_range,
                fixedrange=False,
                showgrid=True,
                zeroline=True,
                showticklabels=True
            ),
            showlegend=False,
            # Use viewport-relative height instead of fixed pixels
            height=None,  # Let autosize handle this
            margin=dict(t=10, b=10, l=30, r=30),  # Minimal margins, slightly more for labels
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            autosize=True
        )

    # Create plot container using imported layout
    plot_container = html.Div([
        dcc.Graph(
            figure=fig,
            config={
                "displayModeBar": True,
                "scrollZoom": True,
                "doubleClick": "reset",  # Reset to auto-zoom bounds
                "modeBarButtonsToRemove": ["pan2d", "select2d", "lasso2d"],
                "displaylogo": False
            },
            style={
                "height": "80vh",  # Use viewport height for responsive scaling
                "width": "100%"    # Full width
            }
        ),
        html.P([
            f"Algorithm: {algo_manager.current_algorithm.name if algo_manager.current_algorithm else 'None'} | ",
            f"Points: {data_count} | ",
            f"Arrow: {algo_manager.current_arrow_heading:.1f}°" if algo_manager.current_arrow_heading else "Arrow: None"
        ], style={"textAlign": "center", "color": COLORS['muted'], "fontSize": "12px"})
    ])

    # Calculate total trajectory distance
    distance = 0.0
    if len(df) > 1:
        for i in range(1, len(df)):
            dx = df.iloc[i]["X[m]"] - df.iloc[i-1]["X[m]"]
            dy = df.iloc[i]["Y[m]"] - df.iloc[i-1]["Y[m]"]
            distance += np.sqrt(dx**2 + dy**2)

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
    logger.info("Cleaning up UI resources...")
    algo_manager.stop_current()

import atexit
atexit.register(cleanup)

# Signal handlers
def signal_handler(signum, frame):
    cleanup()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Map Preview Helper Functions
_map_image_cache = None  # Global cache for the map image
_map_geotiff_bounds = None  # Global cache for GeoTIFF bounds
_last_transformation_cache = None  # Cache for the last transformation to avoid recalculation

def extract_geotiff_bounds(image_path):
    """Extract UTM bounds from GeoTIFF file"""
    global _map_geotiff_bounds
    
    # Return cached bounds if available
    if _map_geotiff_bounds is not None:
        return _map_geotiff_bounds
    
    try:
        try:
            import rasterio
            from rasterio.warp import transform_bounds
            from pyproj import Transformer
        except ImportError:
            logger.warning("rasterio not available, cannot extract GeoTIFF bounds")
            return None
        
        with rasterio.open(image_path) as src:
            # Get image bounds in the file's CRS
            bounds = src.bounds
            crs = src.crs
            img_size = (src.width, src.height)
            
            logger.info(f"GeoTIFF bounds: {bounds}, CRS: {crs}, Size: {img_size}")
            
            # Store in cache
            _map_geotiff_bounds = {
                'bounds': bounds,  # (left, bottom, right, top)
                'img_size': img_size,  # (width, height)
                'crs': crs
            }
            
            return _map_geotiff_bounds
            
    except Exception as e:
        logger.error(f"Error extracting GeoTIFF bounds: {e}")
        return None

def utm_to_pixel_coordinates(utm_x, utm_y, geotiff_info, img_size):
    """Convert UTM coordinates to pixel coordinates"""
    if not geotiff_info or 'bounds' not in geotiff_info:
        return None, None
    
    bounds = geotiff_info['bounds']  # (left, bottom, right, top)
    original_img_size = geotiff_info['img_size']  # (width, height)
    
    # Calculate UTM to pixel conversion
    utm_width = bounds[2] - bounds[0]  # right - left
    utm_height = bounds[3] - bounds[1]  # top - bottom
    
    x_scale = utm_width / original_img_size[0]
    y_scale = utm_height / original_img_size[1]
    
    # Convert UTM to original image coordinates
    orig_x = (utm_x - bounds[0]) / x_scale
    orig_y = (bounds[3] - utm_y) / y_scale  # Flip Y (image Y=0 is top, UTM Y increases north)
    
    # Scale to current image size if resized
    if img_size != original_img_size:
        scale_x = img_size[0] / original_img_size[0]
        scale_y = img_size[1] / original_img_size[1]
        
        pixel_x = orig_x * scale_x
        pixel_y = orig_y * scale_y
    else:
        pixel_x = orig_x
        pixel_y = orig_y
    
    return pixel_x, pixel_y

def transform_trajectory_to_utm(trajectory_data, traj_point_a, traj_point_b, utm_point_a, utm_point_b):
    """
    Transform trajectory coordinates to UTM space using calibration points
    Similar to the offline UI's coordinate transformation
    """
    global _last_transformation_cache
    
    try:
        import numpy as np
        
        # Create cache key to avoid recalculation
        cache_key = (
            tuple(traj_point_a), tuple(traj_point_b), 
            len(trajectory_data), 
            tuple(trajectory_data.iloc[-1][['X[m]', 'Y[m]']].values) if len(trajectory_data) > 0 else (0, 0)
        )
        
        # Check if we can use cached transformation (only recalculate if trajectory changed significantly)
        if (_last_transformation_cache is not None and 
            _last_transformation_cache['cache_key'] == cache_key):
            return _last_transformation_cache['result']
        
        # Convert trajectory points to numpy arrays
        traj_p1 = np.array(traj_point_a)  # [x, y] in trajectory coordinates
        traj_p2 = np.array(traj_point_b)  # [x, y] in trajectory coordinates
        
        # UTM coordinates for the reference points
        utm_p1 = np.array([utm_point_a['x'], utm_point_a['y']])  # UTM coordinates
        utm_p2 = np.array([utm_point_b['x'], utm_point_b['y']])  # UTM coordinates
        
        logger.debug(f"Trajectory calibration: P1={traj_p1} -> UTM P1={utm_p1}")
        logger.debug(f"Trajectory calibration: P2={traj_p2} -> UTM P2={utm_p2}")
        
        # Calculate vectors
        traj_vec = traj_p2 - traj_p1
        utm_vec = utm_p2 - utm_p1
        
        # Calculate transformation parameters
        traj_dist = np.linalg.norm(traj_vec)
        utm_dist = np.linalg.norm(utm_vec)
        
        if traj_dist == 0:
            logger.error("Invalid calibration: trajectory points are identical")
            return None
        
        # Scale factor from trajectory to UTM
        scale_factor = utm_dist / traj_dist
        logger.debug(f"Transformation scale factor: {scale_factor:.3f}")
        
        # Use direction-independent transformation approach
        # Calculate scale and rotation based on the two calibration points
        
        # Calculate vectors (preserving direction)
        traj_vec = traj_p2 - traj_p1  # [dx, dy] in trajectory space
        utm_vec = utm_p2 - utm_p1     # [dx, dy] in UTM space
        
        logger.debug(f"Trajectory vector: {traj_vec}")
        logger.debug(f"UTM vector: {utm_vec}")
        
        # Calculate distances
        traj_dist = np.linalg.norm(traj_vec)
        utm_dist = np.linalg.norm(utm_vec)
        
        if traj_dist == 0:
            logger.error("Invalid calibration: trajectory points are identical")
            return None
            
        # Calculate scale factor (same as before)
        scale_factor = utm_dist / traj_dist
        logger.debug(f"Scale factor: {scale_factor:.3f}")
        
        # Calculate rotation angle between trajectory and UTM vectors
        traj_angle = np.arctan2(traj_vec[1], traj_vec[0])
        utm_angle = np.arctan2(utm_vec[1], utm_vec[0])
        rotation_angle = utm_angle - traj_angle
        
        logger.debug(f"Trajectory angle: {np.degrees(traj_angle):.1f}°")
        logger.debug(f"UTM angle: {np.degrees(utm_angle):.1f}°")
        logger.debug(f"Rotation angle: {np.degrees(rotation_angle):.1f}°")
        
        # Create rotation matrix
        cos_rot = np.cos(rotation_angle)
        sin_rot = np.sin(rotation_angle)
        
        utm_x_list = []
        utm_y_list = []
        
        for _, row in trajectory_data.iterrows():
            traj_point = np.array([row['X[m]'], row['Y[m]']])
            
            # Translate to origin (relative to point A)
            rel_point = traj_point - traj_p1
            
            # Scale
            scaled_point = rel_point * scale_factor
            
            # Rotate
            rotated_x = scaled_point[0] * cos_rot - scaled_point[1] * sin_rot
            rotated_y = scaled_point[0] * sin_rot + scaled_point[1] * cos_rot
            
            # Translate to UTM space (relative to UTM point A)
            utm_x = utm_p1[0] + rotated_x
            utm_y = utm_p1[1] + rotated_y
            
            utm_x_list.append(utm_x)
            utm_y_list.append(utm_y)
        
        result = (utm_x_list, utm_y_list)
        
        # Debug UTM coordinate ranges
        if utm_x_list and utm_y_list:
            x_min, x_max = min(utm_x_list), max(utm_x_list)
            y_min, y_max = min(utm_y_list), max(utm_y_list)
            logger.debug(f"UTM trajectory bounds: X=[{x_min:.1f}, {x_max:.1f}], Y=[{y_min:.1f}, {y_max:.1f}]")
            
            # Verify transformation by checking if reference points are in the trajectory
            traj_a_found = False
            traj_b_found = False
            for i, (ux, uy) in enumerate(zip(utm_x_list, utm_y_list)):
                # Check if we're close to reference point A or B (within 2 meters)
                dist_a = ((ux - utm_point_a['x'])**2 + (uy - utm_point_a['y'])**2)**0.5
                dist_b = ((ux - utm_point_b['x'])**2 + (uy - utm_point_b['y'])**2)**0.5
                if dist_a < 2.0 and not traj_a_found:
                    logger.debug(f"✓ Found trajectory point near reference A: ({ux:.1f}, {uy:.1f}) vs expected ({utm_point_a['x']:.1f}, {utm_point_a['y']:.1f}), distance={dist_a:.2f}m")
                    traj_a_found = True
                if dist_b < 2.0 and not traj_b_found:
                    logger.debug(f"✓ Found trajectory point near reference B: ({ux:.1f}, {uy:.1f}) vs expected ({utm_point_b['x']:.1f}, {utm_point_b['y']:.1f}), distance={dist_b:.2f}m")
                    traj_b_found = True
        
        # Cache the result
        _last_transformation_cache = {
            'cache_key': cache_key,
            'result': result
        }
        
        logger.debug(f"Transformed trajectory: {len(utm_x_list)} points to UTM space")
        return result
        
    except Exception as e:
        logger.error(f"Error transforming trajectory to UTM: {e}")
        return None

def load_map_preview_image():
    """Load GeoTIFF image for map preview with resizing (cached)"""
    global _map_image_cache
    
    # Return cached image if available
    if _map_image_cache is not None:
        return _map_image_cache
    
    try:
        if not map_preview.MAP_IMAGE_PATH.exists():
            logger.warning(f"Map image file not found: {map_preview.MAP_IMAGE_PATH}")
            return None, None
        
        from PIL import Image
        import base64
        import io
        
        # Increase PIL's maximum image size limit for large GeoTIFF files (same as offline UI)
        Image.MAX_IMAGE_PIXELS = 500000000  # Allow up to 500 megapixels
        
        logger.info(f"Loading map image: {map_preview.MAP_IMAGE_PATH}")
        img = Image.open(map_preview.MAP_IMAGE_PATH)
        original_size = img.size
        current_pixels = img.width * img.height
        logger.info(f"Original image size: {original_size} ({current_pixels:,} pixels)")
        
        # Resize for small preview display
        max_display_pixels = 2000000  # 2 megapixels for small preview
        
        if current_pixels > max_display_pixels:
            # Calculate resize factor to bring it under the limit
            scale_factor = (max_display_pixels / current_pixels) ** 0.5
            new_width = int(img.width * scale_factor)
            new_height = int(img.height * scale_factor)
            
            logger.info(f"Resizing image for preview: {img.width}x{img.height} -> {new_width}x{new_height}")
            
            # Resize with high-quality resampling
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Convert to base64 for Plotly
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        logger.info(f"Map image processed successfully: {img.size}")
        
        # Cache the result
        result = f"data:image/png;base64,{img_str}", img.size
        _map_image_cache = result
        return result
        
    except Exception as e:
        logger.error(f"Error loading map image: {e}")
        return None, None

def create_map_preview():
    """Create a small map preview with GeoTIFF image and reference points"""
    try:
        map_image, img_size = load_map_preview_image()
        if map_image is None:
            return html.Div("No map image available", style={"color": "#ccc", "textAlign": "center"})
        
        # Extract GeoTIFF bounds for coordinate conversion
        geotiff_info = extract_geotiff_bounds(map_preview.MAP_IMAGE_PATH)
        
        # Create figure with satellite image background
        fig = go.Figure()
        
        # Add satellite image as background
        fig.add_layout_image(
            dict(
                source=map_image,
                xref="x", yref="y",
                x=0, y=0,
                sizex=img_size[0], 
                sizey=img_size[1],
                sizing="stretch",
                opacity=0.8,
                layer="below"
            )
        )
        
        # Convert UTM coordinates to pixel coordinates
        img_width, img_height = img_size
        
        if geotiff_info:
            # Convert MAP_POINT_A UTM coordinates to pixel coordinates
            point_a_x, point_a_y = utm_to_pixel_coordinates(
                map_preview.MAP_POINT_A['x'], 
                map_preview.MAP_POINT_A['y'], 
                geotiff_info, 
                img_size
            )
            
            # Convert MAP_POINT_B UTM coordinates to pixel coordinates
            point_b_x, point_b_y = utm_to_pixel_coordinates(
                map_preview.MAP_POINT_B['x'], 
                map_preview.MAP_POINT_B['y'], 
                geotiff_info, 
                img_size
            )
            
            logger.info(f"Point A UTM ({map_preview.MAP_POINT_A['x']}, {map_preview.MAP_POINT_A['y']}) -> Pixel ({point_a_x:.1f}, {point_a_y:.1f})")
            logger.info(f"Point B UTM ({map_preview.MAP_POINT_B['x']}, {map_preview.MAP_POINT_B['y']}) -> Pixel ({point_b_x:.1f}, {point_b_y:.1f})")
        else:
            # Fallback to relative positions if GeoTIFF bounds can't be extracted
            logger.warning("Could not extract GeoTIFF bounds, using fallback positions")
            point_a_x = img_width * 0.3   # 30% from left
            point_a_y = img_height * 0.3  # 30% from top
            point_b_x = img_width * 0.7   # 70% from left  
            point_b_y = img_height * 0.7  # 70% from top
        
        # Add reference points A and B
        fig.add_trace(go.Scatter(
            x=[point_a_x],
            y=[point_a_y],
            mode="markers+text",
            marker=dict(
                size=12,
                color=map_preview.POINT_A_COLOR,
                symbol="star",
                line=dict(width=2, color="white")
            ),
            text=["A"],
            textposition="middle center",
            textfont=dict(color="white", size=10, family="Arial Black"),
            name="Point A",
            showlegend=False
        ))
        
        fig.add_trace(go.Scatter(
            x=[point_b_x],
            y=[point_b_y],
            mode="markers+text", 
            marker=dict(
                size=12,
                color=map_preview.POINT_B_COLOR,
                symbol="star",
                line=dict(width=2, color="white")
            ),
            text=["B"],
            textposition="middle center",
            textfont=dict(color="white", size=10, family="Arial Black"),
            name="Point B",
            showlegend=False
        ))
        
        # Configure layout for small preview
        fig.update_layout(
            width=250,  # Slightly larger for better visibility
            height=180,
            margin=dict(l=5, r=5, t=5, b=5),
            xaxis=dict(range=[0, img_width], showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(range=[img_height, 0], showgrid=False, showticklabels=False, zeroline=False, scaleanchor="x", scaleratio=1),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            showlegend=False
        )
        
        return dcc.Graph(
            figure=fig,
            config={'displayModeBar': False},
            style={"height": "160px", "width": "100%"}
        )
    
    except Exception as e:
        logger.error(f"Error creating map preview: {e}")
        return html.Div("Error loading map", style={"color": "#f00", "textAlign": "center"})

# Map Preview Callback
@callback(
    Output("map-preview-container", "children"),
    Input("map-preview-container", "id")  # Trigger only once on component creation
)
def update_map_preview(_):
    """Load the map preview panel with GeoTIFF image and reference points (once at startup)"""
    return create_map_preview()

# Pin Point Calibration Callback
@callback(
    Output("pin-point-btn", "children"),
    Output("pin-point-status", "children"),
    Output("calibration-state", "data"),
    Output("calibration-point-a", "data"),
    Output("calibration-point-b", "data"),
    Input("pin-point-btn", "n_clicks"),
    State("calibration-state", "data"),
    State("calibration-point-a", "data"),
    State("calibration-point-b", "data"),
    prevent_initial_call=True
)
def handle_pin_point_button(n_clicks, current_state, point_a, point_b):
    """Handle pin point button clicks to store trajectory positions"""
    if n_clicks is None:
        return "📍 Pin Point A", "Click to set Point A", "pin_a", None, None
    
    # Get current trajectory position
    df = algo_manager.get_current_data()
    if df is None or df.empty:
        return "📍 Pin Point A", "No trajectory data available", "pin_a", point_a, point_b
    
    # Get the latest position
    current_x = df["X[m]"].iloc[-1]
    current_y = df["Y[m]"].iloc[-1]
    current_position = [current_x, current_y]
    
    logger.info(f"Pin point button clicked. Current state: {current_state}, Position: {current_position}")
    
    if current_state == "pin_a":
        # Set Point A and move to Point B state
        status_text = f"Point A set: ({current_x:.2f}, {current_y:.2f})\nClick to set Point B"
        return "📍 Pin Point B", status_text, "pin_b", current_position, point_b
        
    elif current_state == "pin_b":
        # Set Point B and move to Reset state
        status_text = f"Point A: ({point_a[0]:.2f}, {point_a[1]:.2f})\nPoint B: ({current_x:.2f}, {current_y:.2f})\nCalibration complete!"
        return "🔄 Reset", status_text, "reset", point_a, current_position
        
    else:  # current_state == "reset"
        # Reset and go back to Point A state
        return "📍 Pin Point A", "Click to set Point A", "pin_a", None, None

if __name__ == "__main__":
    logger.info("Starting Air Navigator UI...")
    logger.info(f"Available algorithms: {algo_manager.get_available_algorithms()}")
    logger.info(f"Default algorithm: {algorithms.DEFAULT_ALGORITHM}")
    logger.info(f"UI running on port: 8055")
    
    # Configure logging to reduce noise (if config has these settings)
    if hasattr(log_config, 'DISABLE_DASH_LOGS') and (getattr(log_config, 'DISABLE_DASH_LOGS', False) or getattr(log_config, 'DISABLE_WERKZEUG_LOGS', False)):
        import logging as python_logging
        
        if getattr(log_config, 'DISABLE_WERKZEUG_LOGS', False):
            # Disable Flask/Werkzeug logs (including HTTP requests)
            werkzeug_logger = python_logging.getLogger('werkzeug')
            werkzeug_logger.setLevel(python_logging.ERROR)
            
        if getattr(log_config, 'DISABLE_DASH_LOGS', False):
            # Disable Dash logs and Flask app errors for cleaner output
            dash_logger = python_logging.getLogger('dash')
            dash_logger.setLevel(python_logging.ERROR)
            
            # Also suppress Flask app errors when we want clean output
            flask_logger = python_logging.getLogger('app')
            flask_logger.setLevel(python_logging.ERROR)
    
    start_default_algorithm(algorithms.DEFAULT_ALGORITHM)
    app.run(debug=ui.DEBUG_MODE, host=ui.HOST, port=ui.PORT)