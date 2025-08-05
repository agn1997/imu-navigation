"""IMU integrated visualizer – runs algorithm directly in the same process
No subprocesses needed - algorithm runs in background thread with direct data sharing.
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

import dash
from dash import html, dcc, callback, Input, Output, State
import plotly.graph_objects as go
import plotly.express as px

# IMU imports
import ximu3
import imufusion

# -------------------------------------------------------------
# Algorithm Classes
# -------------------------------------------------------------

class BaseAlgorithm:
    """Base class for IMU algorithms"""
    
    def __init__(self, name: str):
        self.name = name
        self.running = False
        self.connection = None
        
        # Configuration (must be set before reset_state)
        self.G = 9.80665
        self.DEBUG = False
        self.OUTPUT_FREQ_HZ = 5
        self.sample_rate = 400
        self.DECIMATE_STEP = int(self.sample_rate / self.OUTPUT_FREQ_HZ)
        
        # Data storage
        self.position_data = deque(maxlen=1000)  # Recent positions for live plotting
        self.csv_data = []  # All positions for CSV export
        
        # File output
        self.csv_file_path = None
        
        # Algorithm state (must be called after sample_rate is set)
        self.reset_state()
        
    def reset_state(self):
        """Reset algorithm internal state"""
        self.first_msg_flag = True
        self.prev_time = 0.0
        self.is_moving_flag = False
        self.counter = 0
        self.prev_position = np.zeros(3)
        
        # Clear data
        self.position_data.clear()
        self.csv_data.clear()
        
        # Initialize AHRS
        self.offset = imufusion.Offset(self.sample_rate)
        self.ahrs = imufusion.Ahrs()
        self.ahrs.settings = imufusion.Settings(
            imufusion.CONVENTION_NWU,
            0.5,  # gain
            2000,  # gyroscope range
            10,  # acceleration rejection
            0,  # magnetic rejection
            5 * self.sample_rate  # rejection timeout = 5 seconds
        )
        
        # Pre-allocated buffer
        self._row_buf = np.empty(8, dtype=float)
        
    def setup_csv_output(self):
        """Setup CSV file for output"""
        output_dir = pathlib.Path("IMU_positions_exp")
        output_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%d_%m_%Y-%H_%M_%S")
        self.csv_file_path = output_dir / f"{self.name}_IMU_positions_{timestamp}.csv"
        
        # Write header
        with open(self.csv_file_path, 'w') as f:
            f.write("Time from start[s],X[m],Y[m],Z[m]\n")
    
    def start(self):
        """Start the algorithm"""
        if self.running:
            return False
            
        print(f"[{self.name}] Starting algorithm...")
        
        # Reset state
        self.reset_state()
        
        # Setup CSV output
        self.setup_csv_output()
        
        # Connect to IMU
        if not self.connect_imu():
            return False
            
        self.running = True
        print(f"[{self.name}] Algorithm started successfully")
        return True
    
    def stop(self):
        """Stop the algorithm"""
        if not self.running:
            return
            
        print(f"[{self.name}] Stopping algorithm...")
        self.running = False
        
        # Close IMU connection
        if self.connection:
            try:
                self.connection.close()
                self.connection = None
            except Exception as e:
                print(f"[{self.name}] Error closing connection: {e}")
        
        # Save any remaining data to CSV
        self.flush_csv()
        print(f"[{self.name}] Algorithm stopped")
    
    # Removed pause/resume functionality - using only start/stop
    
    def connect_imu(self):
        """Connect to X-IMU3 device"""
        print(f"[{self.name}] Searching for devices...")
        
        # Try USB first
        devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_USB)
        if devices:
            dev = devices[0]
            print(f"[{self.name}] USB device found: {dev.device_name} {dev.serial_number}")
            self.connection = ximu3.Connection(dev.connection_info)
        else:
            # Try Bluetooth
            bt_devices = ximu3.PortScanner.scan_filter(ximu3.CONNECTION_TYPE_BLUETOOTH)
            if bt_devices:
                dev = bt_devices[0]
                print(f"[{self.name}] Bluetooth device found: {dev.device_name} {dev.serial_number}")
                self.connection = ximu3.Connection(dev.connection_info)
            else:
                print(f"[{self.name}] No X-IMU3 devices found")
                return False
        
        # Register callbacks
        self.connection.add_inertial_callback(self.inertial_callback)
        self.connection.add_quaternion_callback(self.quaternion_callback)
        
        # Open connection
        if self.connection.open() != ximu3.RESULT_OK:
            print(f"[{self.name}] Unable to open connection")
            return False
            
        return True
    
    def get_recent_data(self) -> Optional[pd.DataFrame]:
        """Get recent position data for plotting"""
        if not self.position_data:
            return None
            
        data_list = list(self.position_data)
        if not data_list:
            return None
            
        df = pd.DataFrame(data_list, columns=["Time from start[s]", "X[m]", "Y[m]", "Z[m]"])
        return df
    
    def flush_csv(self):
        """Write any pending data to CSV"""
        if not self.csv_data or not self.csv_file_path:
            return
            
        with open(self.csv_file_path, 'a') as f:
            for row in self.csv_data:
                line = ','.join(map(str, row))
                f.write(line + '\n')
        
        self.csv_data.clear()
    
    def calc_position(self, data):
        """Override in subclasses"""
        raise NotImplementedError
    
    def inertial_callback(self, message):
        """Override in subclasses"""
        raise NotImplementedError
    
    def quaternion_callback(self, message):
        """Flush data to CSV periodically"""
        if self.csv_data:
            self.flush_csv()


class RealTimeAlgorithm(BaseAlgorithm):
    """Original real-time algorithm"""
    
    def __init__(self):
        super().__init__("real_time")
        self.MOTION_THRESHOLD_SQ = 9.0  # 3 m/s^2 magnitude squared
        self.queue40 = deque(maxlen=40)
        self.main_queue = deque(maxlen=2000)
        
    def reset_state(self):
        super().reset_state()
        self.queue40 = deque(maxlen=40)
        self.main_queue = deque(maxlen=2000)
    
    def calc_position(self, data):
        """Double-integrate linear acceleration segment → position (vectorised)"""
        if data.size == 0:
            return

        delta_t = data[:, 0]
        real_time = data[:, 1]
        acc = data[:, 2:5]

        # Velocity (Euler integration)
        velocity = np.cumsum(delta_t[:, None] * acc, axis=0)

        # Linear drift removal
        alpha = (real_time - real_time[0]) / (real_time[-1] - real_time[0])
        velocity -= velocity[0] + alpha[:, None] * (velocity[-1] - velocity[0])

        # Position
        position = self.prev_position + np.cumsum(delta_t[:, None] * velocity, axis=0)
        self.prev_position[:] = position[-1]

        # Enqueue down-sampled data
        position_data = np.column_stack((real_time, position))
        decimated_data = position_data[::self.DECIMATE_STEP]
        
        # Add to both live data and CSV data
        for row in decimated_data:
            self.position_data.append(row)
            self.csv_data.append(row)

        if self.DEBUG:
            print(position_data[-1])

    def inertial_callback(self, message):
        if not self.running:
            return
            
        # Reuse pre-allocated buffer
        row = self._row_buf
        row[1] = message.timestamp * 1e-6  # real time [s]
        row[2] = message.gyroscope_x
        row[3] = message.gyroscope_y
        row[4] = message.gyroscope_z
        row[5] = message.accelerometer_x
        row[6] = message.accelerometer_y
        row[7] = message.accelerometer_z
        gyro = row[2:5]
        acc = row[5:8]
        
        if self.first_msg_flag:
            row[0] = 0.0
            self.first_msg_flag = False
            self.prev_time = row[1]
        else:
            row[0] = row[1] - self.prev_time
            self.prev_time = row[1]
            
        gyro = self.offset.update(gyro)
        self.ahrs.update_no_magnetometer(gyro, acc, row[0])
        acceleration = self.G * self.ahrs.earth_acceleration

        # new_row contains delta_time,real_time,acceleration(x,y,z)
        sub_row = row[0:2]
        new_row = np.hstack((sub_row, acceleration))
        
        if self.is_moving_flag:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq > self.MOTION_THRESHOLD_SQ:
                self.main_queue.append(new_row)
                self.counter = 0
            elif self.counter < 40:
                self.main_queue.append(new_row)
                self.counter = self.counter + 1
            else:
                step_data = np.vstack(self.main_queue)
                self.main_queue.clear()
                self.calc_position(step_data)
                self.queue40.append(new_row)
                self.is_moving_flag = False
        else:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq < self.MOTION_THRESHOLD_SQ:
                self.queue40.append(new_row)
            else:
                self.main_queue.extend(self.queue40)
                self.main_queue.append(new_row)
                self.queue40.clear()
                self.is_moving_flag = True


class RealTimeNewAlgorithm(BaseAlgorithm):
    """Enhanced real-time algorithm with improved motion detection"""
    
    def __init__(self):
        super().__init__("real_time_new_alg")
        self.MOTION_START_SQ = 6.25  # (2.5 m/s²)² – start moving
        self.MOTION_STOP_SQ = 1.0   # (1.0 m/s²)² – declare rest
        self.STOP_GRACE_SAMPLES = 80  # samples below stop threshold before rest
        self.rest_queue = deque(maxlen=120)
        self.main_queue = deque(maxlen=2000)
        
    def reset_state(self):
        super().reset_state()
        self.rest_queue = deque(maxlen=120)
        self.main_queue = deque(maxlen=2000)
    
    def calc_position(self, data):
        """Double-integrate linear acceleration segment → position (vectorised)"""
        if data.size == 0:
            return

        delta_t = data[:, 0]
        real_time = data[:, 1]
        acc = data[:, 2:5]

        # Velocity (Euler integration)
        velocity = np.cumsum(delta_t[:, None] * acc, axis=0)

        # Linear drift removal
        alpha = (real_time - real_time[0]) / (real_time[-1] - real_time[0])
        velocity -= velocity[0] + alpha[:, None] * (velocity[-1] - velocity[0])

        # Position
        position = self.prev_position + np.cumsum(delta_t[:, None] * velocity, axis=0)
        self.prev_position[:] = position[-1]

        # Enqueue down-sampled data
        position_data = np.column_stack((real_time, position))
        decimated_data = position_data[::self.DECIMATE_STEP]
        
        # Add to both live data and CSV data
        for row in decimated_data:
            self.position_data.append(row)
            self.csv_data.append(row)

        if self.DEBUG:
            print(position_data[-1])

    def inertial_callback(self, message):
        if not self.running:
            return
            
        # Reuse pre-allocated buffer
        row = self._row_buf
        row[1] = message.timestamp * 1e-6  # real time [s]
        row[2] = message.gyroscope_x
        row[3] = message.gyroscope_y
        row[4] = message.gyroscope_z
        row[5] = message.accelerometer_x
        row[6] = message.accelerometer_y
        row[7] = message.accelerometer_z
        gyro = row[2:5]
        acc = row[5:8]
        
        if self.first_msg_flag:
            row[0] = 0.0
            self.first_msg_flag = False
            self.prev_time = row[1]
        else:
            row[0] = row[1] - self.prev_time
            self.prev_time = row[1]
            
        gyro = self.offset.update(gyro)
        self.ahrs.update_no_magnetometer(gyro, acc, row[0])
        acceleration = self.G * self.ahrs.earth_acceleration

        # new_row contains delta_time,real_time,acceleration(x,y,z)
        sub_row = row[0:2]
        new_row = np.hstack((sub_row, acceleration))
        
        if self.is_moving_flag:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq > self.MOTION_START_SQ:
                self.main_queue.append(new_row)
                self.counter = 0
            elif acc_mag_sq < self.MOTION_STOP_SQ and self.counter < self.STOP_GRACE_SAMPLES:
                self.main_queue.append(new_row)
                self.counter += 1
            else:
                step_data = np.vstack(self.main_queue)
                self.main_queue.clear()
                self.calc_position(step_data)
                self.rest_queue.append(new_row)
                self.is_moving_flag = False
        else:
            acc_mag_sq = acceleration.dot(acceleration)
            if acc_mag_sq < self.MOTION_STOP_SQ:
                self.rest_queue.append(new_row)
            else:
                self.main_queue.extend(self.rest_queue)
                self.main_queue.append(new_row)
                self.rest_queue.clear()
                self.is_moving_flag = True


# -------------------------------------------------------------
# Algorithm Manager
# -------------------------------------------------------------

class AlgorithmManager:
    """Manages algorithm instances"""
    
    def __init__(self):
        self.algorithms = {
            "real_time": RealTimeAlgorithm(),
            "real_time_new_alg": RealTimeNewAlgorithm()
        }
        self.current_algorithm = None
        
    def get_available_algorithms(self):
        """Get list of available algorithms"""
        return list(self.algorithms.keys())
    
    def start_algorithm(self, name: str) -> bool:
        """Start an algorithm"""
        if self.current_algorithm:
            self.stop_current()
            
        if name not in self.algorithms:
            return False
            
        algorithm = self.algorithms[name]
        if algorithm.start():
            self.current_algorithm = algorithm
            return True
        return False
    
    def stop_current(self):
        """Stop current algorithm"""
        if self.current_algorithm:
            self.current_algorithm.stop()
            self.current_algorithm = None
    
    # Removed pause/resume functionality
    
    def get_current_data(self) -> Optional[pd.DataFrame]:
        """Get current algorithm data"""
        if not self.current_algorithm:
            return None
        return self.current_algorithm.get_recent_data()
    
    def is_running(self) -> bool:
        """Check if an algorithm is running"""
        return self.current_algorithm is not None and self.current_algorithm.running
    
    # Removed pause functionality


# -------------------------------------------------------------
# Dash app
# -------------------------------------------------------------

# Global algorithm manager
algo_manager = AlgorithmManager()

app = dash.Dash(
    __name__,
    external_stylesheets=[
        "https://stackpath.bootstrapcdn.com/bootstrap/4.5.2/css/bootstrap.min.css"
    ]
)
app.title = "Air Navigator Control"

# Create algorithm options
algo_options = []
for algo_name in algo_manager.get_available_algorithms():
    display_name = algo_name.replace("_", " ").title()
    algo_options.append({"label": display_name, "value": algo_name})

app.layout = html.Div([
    # Header
    html.Div([
        html.H1("Air Navigator Control Panel", className="display-4 text-primary", style={"textAlign": "center"}),
        html.P("Real-time IMU position tracking - Integrated Version", className="lead text-center"),
        html.Hr()
    ], className="jumbotron jumbotron-fluid", style={"padding": "2rem 1rem"}),
    
    # Control Panel
    html.Div([
        html.Div([
            html.H4("Algorithm Selection", className="mb-3"),
            dcc.Dropdown(
                id="algo-dropdown",
                options=algo_options,
                value=algo_options[0]["value"] if algo_options else None,
                placeholder="Select an algorithm...",
                className="mb-3"
            ),
            
            html.Div([
                html.Button("Start Algorithm", id="btn-start", className="btn btn-success btn-lg mr-2", disabled=False),
                html.Button("Stop Algorithm", id="btn-stop", className="btn btn-danger btn-lg mr-2", disabled=True),
            ], className="mb-3"),
            
            html.Div([
                html.Span("Status: ", className="font-weight-bold"),
                html.Span("Stopped", id="status-led", className="badge", style={"color": "white", "backgroundColor": "#6c757d"})
            ])
        ], className="col-md-6"),
        
        html.Div([
            html.H4("Data Source", className="mb-3"),
            
            html.Div([
                html.Label("Source Mode:", className="form-label"),
                dcc.RadioItems(
                    id="source-mode",
                    options=[
                        {"label": "Real-time (Live)", "value": "realtime"},
                        {"label": "Historical (Offline)", "value": "historical"}
                    ],
                    value="realtime",
                    className="form-check mb-3"
                )
            ]),
            
            html.Div([
                html.Label("Historical Data:", className="form-label"),
                dcc.Dropdown(
                    id="historical-dropdown",
                    placeholder="Select offline results...",
                    className="mb-3",
                    disabled=True
                )
            ], id="historical-section"),
            
            html.H4("View Options", className="mb-3"),
            dcc.RadioItems(
                id="plot-mode",
                options=[
                    {"label": "2D View", "value": "2d"},
                    {"label": "3D View", "value": "3d"}
                ],
                value="2d",
                className="mb-3"
            ),
            
            html.Div([
                html.H6("Data Points:", className="mb-2"),
                html.Span("0", id="data-count", className="badge badge-info")
            ])
        ], className="col-md-6")
    ], className="row mb-4"),
    
    # Plot area
    html.Div(id="plot-container"),
    
    # Auto-refresh timer
    dcc.Interval(id="timer", interval=1000, n_intervals=0)  # 1 second refresh
], className="container-fluid")

# -------------------------------------------------------------
# Helper Functions
# -------------------------------------------------------------

def get_historical_files():
    """Get list of available historical CSV files"""
    historical_files = []
    
    # Check offline_results folder
    offline_dir = Path("offline_results")
    if offline_dir.exists():
        for csv_file in offline_dir.glob("*.csv"):
            historical_files.append({
                "label": csv_file.stem.replace("_", " ").title(),
                "value": str(csv_file)
            })
    
    # Check IMU_positions_exp folder
    exp_dir = Path("UI/IMU_positions_exp")
    if exp_dir.exists():
        for csv_file in exp_dir.glob("*_positions_*.csv"):
            historical_files.append({
                "label": f"Experiment: {csv_file.stem.replace('_', ' ').title()}",
                "value": str(csv_file)
            })
    
    return sorted(historical_files, key=lambda x: x["label"])

def load_historical_data(file_path):
    """Load historical position data from CSV"""
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return pd.DataFrame()

# -------------------------------------------------------------
# Callbacks
# -------------------------------------------------------------

@callback(
    Output("historical-dropdown", "options"),
    Output("historical-dropdown", "disabled"),
    Input("source-mode", "value"),
    prevent_initial_call=False
)
def update_historical_options(source_mode):
    """Update historical dropdown based on source mode"""
    if source_mode == "historical":
        historical_files = get_historical_files()
        return historical_files, False
    else:
        return [], True

@callback(
    Output("btn-start", "disabled"),
    Output("btn-stop", "disabled"),
    Output("status-led", "children"),
    Output("status-led", "style"),
    Input("btn-start", "n_clicks"),
    Input("btn-stop", "n_clicks"),
    State("algo-dropdown", "value"),
    State("source-mode", "value"),
    prevent_initial_call=True
)
def manage_algorithm(start_clicks, stop_clicks, selected_algo, source_mode):
    ctx = dash.callback_context.triggered_id
    
    if ctx == "btn-start":
        if source_mode == "historical":
            return True, False, "Historical Mode", {"color": "white", "backgroundColor": "#007bff"}
        
        if not selected_algo:
            return False, True, "No algorithm selected", {"color": "white", "backgroundColor": "#ffc107"}
        
        if algo_manager.start_algorithm(selected_algo):
            return True, False, "Running", {"color": "white", "backgroundColor": "#28a745"}
        else:
            return False, True, "Failed to start", {"color": "white", "backgroundColor": "#dc3545"}
    
    elif ctx == "btn-stop":
        if source_mode == "realtime":
            algo_manager.stop_current()
        return False, True, "Stopped", {"color": "white", "backgroundColor": "#6c757d"}
    
    # Default state
    if source_mode == "historical":
        return True, False, "Historical Mode", {"color": "white", "backgroundColor": "#007bff"}
    elif algo_manager.is_running():
        return True, False, "Running", {"color": "white", "backgroundColor": "#28a745"}
    else:
        return False, True, "Stopped", {"color": "white", "backgroundColor": "#6c757d"}

@callback(
    Output("plot-container", "children"),
    Output("data-count", "children"),
    Input("timer", "n_intervals"),
    Input("source-mode", "value"),
    Input("historical-dropdown", "value"),
    State("plot-mode", "value")
)
def update_plot(timer_clicks, source_mode, historical_file, plot_mode):
    df = None
    source_text = "Real-time"
    algorithm_name = "None"
    
    if source_mode == "historical" and historical_file:
        # Load historical data
        df = load_historical_data(historical_file)
        source_text = "Historical"
        
        # Extract algorithm name from filename
        filename = Path(historical_file).stem
        if "RealTime" in filename:
            algorithm_name = "RealTime" if "NewAlg" not in filename else "RealTimeNewAlg"
    else:
        # Get current real-time data from algorithm manager
        df = algo_manager.get_current_data()
        algorithm_name = algo_manager.current_algorithm.name if algo_manager.current_algorithm else 'None'
    
    if df is None or df.empty:
        return html.Div([
            html.H5("No data available", style={"textAlign": "center", "color": "#6c757d"})
        ]), "0"
    
    # Handle different column naming conventions
    if "Time from start[s]" in df.columns:
        # Historical data format
        x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
    else:
        # Real-time data format
        x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
    
    data_count = len(df)
    
    # Choose color based on source
    color = "#007bff" if source_mode == "historical" else "#28a745"
    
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
            title=f"{source_text} IMU Position Tracking (3D)",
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
            title=f"{source_text} IMU Position Tracking (2D)",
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
        html.P(f"Algorithm: {algorithm_name} | Source: {source_text}", 
               style={"textAlign": "center", "color": "#6c757d", "fontSize": "12px"})
    ]), str(data_count)

# -------------------------------------------------------------
# Cleanup on exit
# -------------------------------------------------------------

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

# -------------------------------------------------------------
if __name__ == "__main__":
    print("[UI] Starting integrated Air Navigator...")
    print(f"[UI] Available algorithms: {algo_manager.get_available_algorithms()}")
    app.run(debug=False, host='127.0.0.1', port=8050)