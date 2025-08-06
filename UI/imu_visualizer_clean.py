"""IMU Visualizer - Clean separated version with embedded imports
Demonstrates clean separation between HTML layout and Python logic.
"""
import os
import pathlib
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
# UI STYLES AND CONFIGURATION (separated from logic)
# -------------------------------------------------------------

COLORS = {
    'primary': '#28a745',      # Green
    'secondary': '#007bff',    # Blue  
    'warning': '#ffc107',      # Yellow
    'danger': '#dc3545',       # Red
    'muted': '#6c757d',        # Gray
    'success': '#28a745',      # Green
    'light': '#f8f9fa',        # Light gray
}

ARROW_CONFIG = {
    'min_distance': 0.5,  # Minimum movement distance to show arrow
    'max_arrows': 8,      # Maximum number of arrows to display
    'arrow_color': '#ff6b6b',
    'arrow_size': 1.2,
    'arrow_width': 2.5
}

LAYOUT_STYLES = {
    'header': {"padding": "2rem 1rem"},
    'title': {"textAlign": "center"},
    'no_data': {"textAlign": "center", "color": COLORS['muted']}
}

BUTTON_STYLES = {
    'calibrate': {"width": "100%", "marginTop": "10px"}
}

# -------------------------------------------------------------
# UI LAYOUT COMPONENTS (separated from business logic)
# -------------------------------------------------------------

def create_header():
    """Create the main header section"""
    return html.Div([
        html.H1("Air Navigator Control Panel", 
               className="display-4 text-primary", 
               style=LAYOUT_STYLES['title']),
        html.P("Real-time IMU position tracking - Clean Separated Version", 
               className="lead text-center"),
        html.Hr()
    ], className="jumbotron jumbotron-fluid", 
       style=LAYOUT_STYLES['header'])


def create_algorithm_controls(algo_options: List[Dict[str, Any]]):
    """Create algorithm selection and control section"""
    return html.Div([
        html.H4("Algorithm Selection", className="mb-3"),
        dcc.Dropdown(
            id="algo-dropdown",
            options=algo_options,
            value=algo_options[0]["value"] if algo_options else None,
            placeholder="Select an algorithm...",
            className="mb-3"
        ),
        
        html.Div([
            html.Button("Start Algorithm", 
                       id="btn-start", 
                       className="btn btn-success btn-lg mr-2", 
                       disabled=False),
            html.Button("Stop Algorithm", 
                       id="btn-stop", 
                       className="btn btn-danger btn-lg mr-2", 
                       disabled=True),
        ], className="mb-3"),
        
        html.Div([
            html.Span("Status: ", className="font-weight-bold"),
            html.Span("Stopped", 
                     id="status-led", 
                     className="badge", 
                     style={"color": "white", "backgroundColor": COLORS['muted']})
        ])
    ], className="col-md-6")


def create_view_options():
    """Create view options and data display section"""
    return html.Div([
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
            html.H6("Live Data Points:", className="mb-2"),
            html.Span("0", id="data-count", className="badge badge-info")
        ]),
        
        html.Div([
            html.H6("Direction Arrows:", className="mb-2 mt-3"),
            dcc.Checklist(
                id="show-arrows",
                options=[{"label": "Show movement direction", "value": "arrows"}],
                value=["arrows"],
                className="mb-2"
            )
        ]),
        
        html.Div([
            html.H6("Navigation Compass:", className="mb-2 mt-3"),
            html.Div(id="compass-container"),
            html.Button(
                "📍 Calibrate North", 
                id="btn-calibrate-north", 
                className="btn btn-outline-primary btn-sm",
                style=BUTTON_STYLES['calibrate']
            ),
            html.Div([
                html.Small("Heading: ", className="text-muted"),
                html.Small("--°", id="current-heading", 
                          className="font-weight-bold text-primary")
            ], className="text-center mt-2")
        ])
    ], className="col-md-6")


def create_compass_widget(title: str, heading: Optional[float], color: str = COLORS['primary'], size: str = "100px"):
    """Create a single compass widget"""
    compass_style = {
        "position": "relative", 
        "width": size, 
        "height": size,
        "border": f"2px solid {color}", 
        "border-radius": "50%",
        "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)",
        "margin": "0 auto"
    }
    
    if heading is None:
        # Inactive compass
        compass_content = html.Div([
            html.Div("N", style={
                "position": "absolute", "top": "5px", "left": "50%", 
                "transform": "translateX(-50%)", "font-weight": "bold", "color": "#666"
            }),
            html.Div("S", style={
                "position": "absolute", "bottom": "5px", "left": "50%", 
                "transform": "translateX(-50%)", "font-weight": "bold", "color": "#666"
            }),
            html.Div("E", style={
                "position": "absolute", "top": "50%", "right": "5px", 
                "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
            }),
            html.Div("W", style={
                "position": "absolute", "top": "50%", "left": "5px", 
                "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
            }),
            html.Div("🧭", style={
                "position": "absolute", "top": "50%", "left": "50%", 
                "transform": "translate(-50%, -50%)", "font-size": "20px", "opacity": "0.5"
            })
        ], style=compass_style)
        heading_display = "--°"
    else:
        # Active compass with needle
        compass_content = html.Div([
            html.Div("N", style={
                "position": "absolute", "top": "5px", "left": "50%", 
                "transform": "translateX(-50%)", "font-weight": "bold", "color": color
            }),
            html.Div("S", style={
                "position": "absolute", "bottom": "5px", "left": "50%", 
                "transform": "translateX(-50%)", "font-weight": "bold", "color": "#666"
            }),
            html.Div("E", style={
                "position": "absolute", "top": "50%", "right": "5px", 
                "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
            }),
            html.Div("W", style={
                "position": "absolute", "top": "50%", "left": "5px", 
                "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
            }),
            html.Div("📍", style={
                "position": "absolute", "top": "50%", "left": "50%", 
                "transform": f"translate(-50%, -50%) rotate({heading}deg)",
                "transform-origin": "center", "font-size": "16px", "color": COLORS['danger'],
                "transition": "transform 0.5s ease"
            })
        ], style=compass_style)
        heading_display = f"{heading:.0f}°"
    
    return html.Div([
        html.H6(title, className="text-center mb-2", style={"fontSize": "12px"}),
        compass_content,
        html.Div(heading_display, className="text-center mt-1", 
                style={"fontSize": "10px", "fontWeight": "bold", "color": color})
    ])


def create_dual_compass(sensor_heading: Optional[float], calibrated_heading: Optional[float]):
    """Create side-by-side dual compass display"""
    return html.Div([
        html.Div([
            create_compass_widget("Sensor", sensor_heading, COLORS['secondary'], "85px")
        ], className="col-6"),
        html.Div([
            create_compass_widget("Calibrated", calibrated_heading, COLORS['primary'], "85px")
        ], className="col-6")
    ], className="row")


def create_single_compass(title: str, heading: Optional[float], color: str = COLORS['primary']):
    """Create single compass display"""
    return create_compass_widget(title, heading, color, "100px")


def create_main_layout(algo_options: List[Dict[str, Any]]):
    """Create the complete main application layout"""
    return html.Div([
        # Header
        create_header(),
        
        # Control Panel
        html.Div([
            create_algorithm_controls(algo_options),
            create_view_options()
        ], className="row mb-4"),
        
        # Plot area
        html.Div(id="plot-container"),
        
        # Auto-refresh timer
        dcc.Interval(id="timer", interval=1000, n_intervals=0)  # 1 second refresh
    ], className="container-fluid")


def create_no_data_message():
    """Create no data available message"""
    return html.Div([
        html.H5("No data available", style=LAYOUT_STYLES['no_data'])
    ])


def create_plot_container(figure, algorithm_name: str = "None"):
    """Create plot container with graph and metadata"""
    return html.Div([
        dcc.Graph(
            figure=figure,
            config={
                "displayModeBar": True,
                "scrollZoom": True,
                "doubleClick": "autosize"
            }
        ),
        html.P(f"Algorithm: {algorithm_name}",
               style={"textAlign": "center", "color": COLORS['muted'], "fontSize": "12px"})
    ])


# -------------------------------------------------------------
# ALGORITHM CLASSES (Business Logic - unchanged)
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
# ALGORITHM MANAGER (Business Logic)
# -------------------------------------------------------------

class AlgorithmManager:
    """Manages algorithm instances"""

    def __init__(self):
        self.algorithms = {
            "real_time": RealTimeAlgorithm(),
            "real_time_new_alg": RealTimeNewAlgorithm()
        }
        self.current_algorithm = None
        # Compass calibration
        self.north_calibration_offset = 0.0  # Degrees offset from movement direction to true north
        self.is_calibrated = False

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

    def get_current_data(self) -> Optional[pd.DataFrame]:
        """Get current algorithm data"""
        if not self.current_algorithm:
            return None
        return self.current_algorithm.get_recent_data()
    
    def has_angle_data(self) -> bool:
        """Check if current data includes angle/heading column"""
        df = self.get_current_data()
        if df is None or df.empty:
            return False
        # Check for common angle column names
        angle_columns = ['Angle[deg]', 'Heading[deg]', 'Bearing[deg]', 'Yaw[deg]', 'Angle', 'Heading']
        return any(col in df.columns for col in angle_columns)
    
    def get_sensor_heading(self) -> Optional[float]:
        """Get heading from sensor data (if available in CSV)"""
        df = self.get_current_data()
        if df is None or df.empty:
            return None
        
        # Find angle column
        angle_columns = ['Angle[deg]', 'Heading[deg]', 'Bearing[deg]', 'Yaw[deg]', 'Angle', 'Heading']
        angle_col = None
        for col in angle_columns:
            if col in df.columns:
                angle_col = col
                break
        
        if angle_col and len(df) > 0:
            # Return most recent angle value
            return df.iloc[-1][angle_col]
        
        return None

    def is_running(self) -> bool:
        """Check if an algorithm is running"""
        return self.current_algorithm is not None and self.current_algorithm.running

    def calibrate_north(self):
        """Calibrate north direction based on current movement heading"""
        if not self.current_algorithm:
            return False
        
        df = self.get_current_data()
        if df is None or len(df) < 2:
            return False
        
        # Calculate current movement direction
        current_heading = self.calculate_current_heading(df)
        if current_heading is not None:
            # Set this direction as north (0 degrees)
            self.north_calibration_offset = -current_heading
            self.is_calibrated = True
            return True
        return False
    
    def calculate_current_heading(self, df) -> Optional[float]:
        """Calculate current heading from recent movement (returns degrees from east, CCW)"""
        if df is None or len(df) < 2:
            return None
        
        # Use recent significant movement for heading calculation
        min_distance = 0.3  # Minimum movement for reliable heading
        
        # Look for the most recent significant movement
        for i in range(len(df) - 1, 0, -1):
            x1, y1 = df.iloc[i-1]["X[m]"], df.iloc[i-1]["Y[m]"]
            x2, y2 = df.iloc[i]["X[m]"], df.iloc[i]["Y[m]"]
            
            dx, dy = x2 - x1, y2 - y1
            distance = np.sqrt(dx**2 + dy**2)
            
            if distance >= min_distance:
                # Calculate heading in degrees (0° = East, 90° = North, CCW)
                heading_rad = np.arctan2(dy, dx)
                heading_deg = np.degrees(heading_rad)
                return heading_deg
        
        return None
    
    def get_compass_heading(self) -> Optional[float]:
        """Get current compass heading (0° = North) after calibration"""
        if not self.is_calibrated:
            return None
        
        df = self.get_current_data()
        current_heading = self.calculate_current_heading(df)
        
        if current_heading is not None:
            # Apply calibration offset and convert to compass heading (0° = North)
            compass_heading = (current_heading + self.north_calibration_offset + 90) % 360
            return compass_heading
        
        return None


# -------------------------------------------------------------
# DASH APP SETUP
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

# Set the main layout using our separated layout functions
app.layout = create_main_layout(algo_options)

# -------------------------------------------------------------
# DASH CALLBACKS (Business Logic Only)
# -------------------------------------------------------------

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
        return create_no_data_message(), "0"

    # Create plot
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
        
        # Add 3D direction markers for significant movements
        if show_direction_arrows and len(df) >= 2:
            min_distance = ARROW_CONFIG['min_distance']
            max_arrows = ARROW_CONFIG['max_arrows']
            
            # Get significant movements
            movements = []
            for i in range(1, len(df)):
                start_x, start_y, start_z = df.iloc[i-1]["X[m]"], df.iloc[i-1]["Y[m]"], df.iloc[i-1]["Z[m]"]
                end_x, end_y, end_z = df.iloc[i]["X[m]"], df.iloc[i]["Y[m]"], df.iloc[i]["Z[m]"]
                distance = np.sqrt((end_x - start_x)**2 + (end_y - start_y)**2 + (end_z - start_z)**2)
                
                if distance >= min_distance:
                    # Arrow at midpoint
                    mid_x, mid_y, mid_z = (start_x + end_x) / 2, (start_y + end_y) / 2, (start_z + end_z) / 2
                    movements.append((mid_x, mid_y, mid_z, distance))
            
            if movements:
                # Sort by distance and take largest
                movements.sort(key=lambda x: x[3], reverse=True)
                movements = movements[:max_arrows]
                
                arrows_x, arrows_y, arrows_z, arrows_text = zip(*[
                    (mx, my, mz, f"→ {dist:.1f}m") for mx, my, mz, dist in movements
                ])
                
                fig.add_trace(go.Scatter3d(
                    x=arrows_x, y=arrows_y, z=arrows_z,
                    mode="markers+text",
                    marker=dict(size=10, color=ARROW_CONFIG['arrow_color'], symbol="arrow"),
                    text=arrows_text,
                    textposition="top center",
                    name="Direction",
                    showlegend=False
                ))
        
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
        
        # Add 2D arrows using annotations
        if show_direction_arrows and len(df) >= 2:
            # Calculate movement vectors for arrows
            annotations = []
            min_distance = ARROW_CONFIG['min_distance']
            max_arrows = ARROW_CONFIG['max_arrows']
            
            # Get recent significant movements
            movements = []
            for i in range(1, len(df)):
                start_x, start_y = df.iloc[i-1]["X[m]"], df.iloc[i-1]["Y[m]"]
                end_x, end_y = df.iloc[i]["X[m]"], df.iloc[i]["Y[m]"]
                distance = np.sqrt((end_x - start_x)**2 + (end_y - start_y)**2)
                
                if distance >= min_distance:
                    movements.append((i, start_x, start_y, end_x, end_y, distance))
            
            # Sort by distance and take the largest movements
            movements.sort(key=lambda x: x[5], reverse=True)
            movements = movements[:max_arrows]
            
            # Sort by index to maintain temporal order
            movements.sort(key=lambda x: x[0])
            
            for _, start_x, start_y, end_x, end_y, distance in movements:
                # Create arrow annotation
                annotations.append(dict(
                    x=end_x, y=end_y,        # Arrow head position
                    ax=start_x, ay=start_y,   # Arrow tail position
                    xref='x', yref='y',
                    axref='x', ayref='y',
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=ARROW_CONFIG['arrow_size'],
                    arrowwidth=ARROW_CONFIG['arrow_width'],
                    arrowcolor=ARROW_CONFIG['arrow_color'],
                    text=f"→ {distance:.1f}m",
                    textangle=0,
                    font=dict(color=ARROW_CONFIG['arrow_color'], size=9),
                    bgcolor="rgba(255, 255, 255, 0.9)",
                    bordercolor=ARROW_CONFIG['arrow_color'],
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

    algorithm_name = algo_manager.current_algorithm.name if algo_manager.current_algorithm else "None"
    return create_plot_container(fig, algorithm_name), str(data_count)

# -------------------------------------------------------------
# CLEANUP AND SIGNAL HANDLING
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
# MAIN ENTRY POINT
# -------------------------------------------------------------

if __name__ == "__main__":
    print("[UI] Starting Clean Separated Air Navigator...")
    print(f"[UI] Available algorithms: {algo_manager.get_available_algorithms()}")
    app.run(debug=False, host='127.0.0.1', port=8052)  # Different port to avoid conflicts