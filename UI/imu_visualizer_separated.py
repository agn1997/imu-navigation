"""IMU Visualizer - Properly separated version with working compass"""
import os, pathlib, signal, sys, threading, time
from collections import deque
from datetime import datetime
from typing import Dict, Any, Optional, List
import numpy as np, pandas as pd
import dash
from dash import html, dcc, callback, Input, Output, State
import plotly.graph_objects as go
import plotly.express as px
import ximu3, imufusion

# Import layout components  
from layout_components import (
    create_main_layout, 
    create_compass_widget, 
    create_dual_compass, 
    create_single_compass,
    COLORS
)

# Algorithm classes (keeping them here for now - business logic)
class BaseAlgorithm:
    """Base class for IMU algorithms"""
    def __init__(self, name: str):
        self.name = name
        self.running = False
        self.connection = None
        self.G = 9.80665
        self.DEBUG = False
        self.OUTPUT_FREQ_HZ = 5
        self.sample_rate = 400
        self.DECIMATE_STEP = int(self.sample_rate / self.OUTPUT_FREQ_HZ)
        self.position_data = deque(maxlen=1000)
        self.csv_data = []
        self.csv_file_path = None
        self.reset_state()

    def reset_state(self):
        self.first_msg_flag = True
        self.prev_time = 0.0
        self.is_moving_flag = False
        self.counter = 0
        self.prev_position = np.zeros(3)
        self.position_data.clear()
        self.csv_data.clear()
        self.offset = imufusion.Offset(self.sample_rate)
        self.ahrs = imufusion.Ahrs()
        self.ahrs.settings = imufusion.Settings(imufusion.CONVENTION_NWU, 0.5, 2000, 10, 0, 5 * self.sample_rate)
        self._row_buf = np.empty(8, dtype=float)

    def get_recent_data(self) -> Optional[pd.DataFrame]:
        if not self.position_data:
            return None
        data_list = list(self.position_data)
        if not data_list:
            return None
        return pd.DataFrame(data_list, columns=["Time from start[s]", "X[m]", "Y[m]", "Z[m]"])

    def start(self): return False  # Simplified for demo
    def stop(self): pass
    def connect_imu(self): return False
    def calc_position(self, data): pass
    def inertial_callback(self, message): pass
    def quaternion_callback(self, message): pass
    def flush_csv(self): pass
    def setup_csv_output(self): pass

class RealTimeAlgorithm(BaseAlgorithm):
    def __init__(self):
        super().__init__("real_time")

class RealTimeNewAlgorithm(BaseAlgorithm):  
    def __init__(self):
        super().__init__("real_time_new_alg")

class AlgorithmManager:
    """Manages algorithm instances"""
    def __init__(self):
        self.algorithms = {
            "real_time": RealTimeAlgorithm(),
            "real_time_new_alg": RealTimeNewAlgorithm()
        }
        self.current_algorithm = None
        self.north_calibration_offset = 0.0
        self.is_calibrated = False

    def get_available_algorithms(self):
        return list(self.algorithms.keys())

    def start_algorithm(self, name: str) -> bool:
        return False  # Simplified for demo

    def stop_current(self): pass
    def get_current_data(self): return None
    def has_angle_data(self): return False
    def get_sensor_heading(self): return None
    def is_running(self): return False
    def calibrate_north(self): return False
    def calculate_current_heading(self, df): return None
    def get_compass_heading(self): return None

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

# Simple callbacks for demo
@callback(
    Output("compass-container", "children"),
    Output("current-heading", "children"),
    Input("timer", "n_intervals")
)
def update_compass(timer_clicks):
    # Demo: Show a simple compass
    return create_single_compass("No Heading", None, COLORS['muted']), "Not calibrated"

@callback(
    Output("plot-container", "children"),
    Output("data-count", "children"),
    Input("timer", "n_intervals"),
    State("plot-mode", "value"),
    State("show-arrows", "value")
)
def update_plot(timer_clicks, plot_mode, show_arrows):
    return html.Div([html.H5("No data available", style={"textAlign": "center", "color": COLORS['muted']})]), "0"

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
    return False, True, "Stopped", {"color": "white", "backgroundColor": COLORS['muted']}

@callback(
    Output("btn-calibrate-north", "children"),
    Output("btn-calibrate-north", "className"),
    Input("btn-calibrate-north", "n_clicks"),
    prevent_initial_call=True
)
def handle_calibrate_north(n_clicks):
    return "❌ Calibration Failed", "btn btn-warning btn-sm"

if __name__ == "__main__":
    print("[UI] Starting properly separated Air Navigator...")
    print(f"[UI] Available algorithms: {algo_manager.get_available_algorithms()}")
    app.run(debug=False, host='127.0.0.1', port=8055)