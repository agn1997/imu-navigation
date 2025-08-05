"""IMU single-algorithm visualizer – simplified version
Launch one algorithm at a time from `device_listener/` and plot its CSV output live.
"""
import glob
import json
import os
import pathlib
import signal
import subprocess
import sys
import threading
import time
from typing import Dict, Any, Optional

import dash
from dash import html, dcc, callback, Input, Output, State
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# Handle executable-specific paths
def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def get_python_executable():
    """Get the correct Python executable for subprocess calls"""
    if getattr(sys, 'frozen', False):
        # Running as executable - try to find python
        import shutil
        for cmd in ["python", "python3", "py"]:
            path = shutil.which(cmd)
            if path:
                return path
        return sys.executable
    else:
        return sys.executable

def get_script_path(script_name):
    """Get path to bundled script or Python file"""
    if getattr(sys, 'frozen', False):
        try:
            bundled_script = os.path.join(sys._MEIPASS, "device_listener", f"{script_name}.py")
            if os.path.exists(bundled_script):
                return bundled_script
        except:
            pass
    return str(LISTENER_DIR / f"{script_name}.py")

# -------------------------------------------------------------
# Paths & discovery
# -------------------------------------------------------------
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
LISTENER_DIR = BASE_DIR / "device_listener"
LOG_DIR = BASE_DIR / "IMU_positions_exp"

# Ensure directories exist
try:
    LOG_DIR.mkdir(exist_ok=True)
except Exception as e:
    print(f"[UI] Error creating LOG_DIR: {e}")
    LOG_DIR = pathlib.Path.cwd()

# Discover algorithms (only the two core ones)
def discover_algorithms():
    """Find real_time.py and real_time_new_alg.py"""
    algorithms = []
    target_files = ["real_time.py", "real_time_new_alg.py"]
    
    if getattr(sys, 'frozen', False):
        # Executable mode
        try:
            bundled_dir = os.path.join(sys._MEIPASS, "device_listener")
            for target in target_files:
                file_path = pathlib.Path(bundled_dir) / target
                if file_path.exists():
                    algorithms.append(file_path)
        except:
            pass
    else:
        # Development mode
        for target in target_files:
            file_path = LISTENER_DIR / target
            if file_path.exists():
                algorithms.append(file_path)
    
    return algorithms

ALGO_FILES = discover_algorithms()
print(f"[UI] Found algorithms: {[f.name for f in ALGO_FILES]}")

# -------------------------------------------------------------
# Process management
# -------------------------------------------------------------
IS_WIN = os.name == "nt"
SIG_STOP = signal.SIGINT

def spawn_algorithm(script_path: pathlib.Path, tag: str) -> subprocess.Popen:
    """Start a single algorithm"""
    env = os.environ.copy()
    env["LOG_TAG"] = tag
    
    script_name = script_path.stem
    
    if getattr(sys, 'frozen', False):
        full_script_path = str(script_path)
        python_exe = get_python_executable()
    else:
        full_script_path = get_script_path(script_name)
        python_exe = sys.executable
    
    print(f"[UI] Starting {script_name} from: {full_script_path}")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([python_exe, full_script_path], env=env, creationflags=flags)
    else:
        return subprocess.Popen([python_exe, full_script_path], env=env, preexec_fn=os.setsid)

def terminate_process(pid: int):
    """Terminate a process"""
    if not pid:
        return
    try:
        if IS_WIN:
            os.kill(pid, SIG_STOP)
        else:
            os.killpg(os.getpgid(pid), SIG_STOP)
        print(f"[UI] Terminated process {pid}")
    except (ProcessLookupError, OSError) as e:
        print(f"[UI] Process {pid} already gone or error: {e}")

# -------------------------------------------------------------
# Data loading
# -------------------------------------------------------------
def find_latest_csv(algorithm_name: str) -> Optional[pathlib.Path]:
    """Find the most recent CSV file for an algorithm"""
    patterns = [
        f"{algorithm_name}_IMU_positions_*.csv",
        f"IMU_positions_*.csv"  # Fallback for generic files
    ]
    
    latest_file = None
    latest_time = 0
    
    for pattern in patterns:
        for csv_file in LOG_DIR.glob(pattern):
            try:
                mtime = csv_file.stat().st_mtime
                if mtime > latest_time:
                    latest_time = mtime
                    latest_file = csv_file
            except OSError:
                continue
    
    return latest_file

def load_csv_safe(file_path: pathlib.Path) -> Optional[pd.DataFrame]:
    """Safely load CSV file"""
    try:
        if not file_path.exists():
            return None
        
        df = pd.read_csv(file_path)
        if df.empty:
            return None
            
        # Ensure required columns exist
        required_cols = ["Time from start[s]", "X[m]", "Y[m]", "Z[m]"]
        if not all(col in df.columns for col in required_cols):
            print(f"[UI] Missing required columns in {file_path}")
            return None
            
        return df
    except Exception as e:
        print(f"[UI] Error loading {file_path}: {e}")
        return None

# -------------------------------------------------------------
# Dash app
# -------------------------------------------------------------
app = dash.Dash(
    __name__,
    external_stylesheets=[
        "https://stackpath.bootstrapcdn.com/bootstrap/4.5.2/css/bootstrap.min.css"
    ]
)
app.title = "Air Navigator Control"

# Create algorithm options
algo_options = []
if ALGO_FILES:
    for algo_file in ALGO_FILES:
        display_name = algo_file.stem.replace("_", " ").title()
        algo_options.append({"label": display_name, "value": algo_file.stem})

app.layout = html.Div([
    # Stores
    dcc.Store(id="proc-store", data={}),
    dcc.Store(id="file-cache", data={}),
    
    # Header
    html.Div([
        html.H1("Air Navigator Control Panel", className="display-4 text-primary", style={"textAlign": "center"}),
        html.P("Real-time IMU position tracking", className="lead text-center"),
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
                html.Button("Show Last Results", id="btn-show-last", className="btn btn-info btn-lg", disabled=False),
            ], className="mb-3"),
            
            html.Div([
                html.Span("Status: ", className="font-weight-bold"),
                html.Span("Stopped", id="status-led", className="badge", style={"color": "white", "backgroundColor": "#6c757d"})
            ])
        ], className="col-md-6"),
        
        html.Div([
            html.H4("View Options", className="mb-3"),
            dcc.RadioItems(
                id="plot-mode",
                options=[
                    {"label": "2D View", "value": "2d"},
                    {"label": "3D View", "value": "3d"}
                ],
                value="2d",
                className="mb-3"
            )
        ], className="col-md-6")
    ], className="row mb-4"),
    
    # Plot area
    html.Div(id="plot-container"),
    
    # Auto-refresh timer
    dcc.Interval(id="timer", interval=2000, n_intervals=0)  # 2 second refresh
], className="container-fluid")

# -------------------------------------------------------------
# Callbacks
# -------------------------------------------------------------

@callback(
    Output("proc-store", "data"),
    Output("btn-start", "disabled"),
    Output("btn-stop", "disabled"),
    Output("status-led", "children"),
    Output("status-led", "style"),
    Input("btn-start", "n_clicks"),
    Input("btn-stop", "n_clicks"),
    State("algo-dropdown", "value"),
    State("proc-store", "data"),
    prevent_initial_call=True
)
def manage_process(start_clicks, stop_clicks, selected_algo, proc_store):
    ctx = dash.callback_context.triggered_id
    proc_store = proc_store or {}
    
    if ctx == "btn-start":
        # Stop any existing process
        if proc_store.get("pid"):
            terminate_process(proc_store["pid"])
            time.sleep(0.5)
        
        if not selected_algo:
            return {}, False, True, "No algorithm selected", {"color": "white", "backgroundColor": "#ffc107"}
        
        # Find the algorithm file
        algo_file = None
        for af in ALGO_FILES:
            if af.stem == selected_algo:
                algo_file = af
                break
        
        if not algo_file:
            return {}, False, True, "Algorithm not found", {"color": "white", "backgroundColor": "#dc3545"}
        
        try:
            # Start the algorithm
            proc = spawn_algorithm(algo_file, selected_algo)
            new_store = {"pid": proc.pid, "algorithm": selected_algo, "running": True}
            return new_store, True, False, "Running", {"color": "white", "backgroundColor": "#28a745"}
        except Exception as e:
            print(f"[UI] Failed to start {selected_algo}: {e}")
            return {}, False, True, "Failed to start", {"color": "white", "backgroundColor": "#dc3545"}
    
    elif ctx == "btn-stop":
        if proc_store.get("pid"):
            terminate_process(proc_store["pid"])
        return {}, False, True, "Stopped", {"color": "white", "backgroundColor": "#6c757d"}
    
    # Default state
    if proc_store.get("running"):
        return proc_store, True, False, "Running", {"color": "white", "backgroundColor": "#28a745"}
    else:
        return {}, False, True, "Stopped", {"color": "white", "backgroundColor": "#6c757d"}

@callback(
    Output("plot-container", "children"),
    Input("timer", "n_intervals"),
    Input("btn-show-last", "n_clicks"),
    State("proc-store", "data"),
    State("plot-mode", "value"),
    State("algo-dropdown", "value")
)
def update_plot(timer_clicks, show_last_clicks, proc_store, plot_mode, selected_algo):
    ctx = dash.callback_context.triggered_id
    
    # Determine which algorithm to show data for
    if ctx == "btn-show-last":
        # Show historical data for selected algorithm
        algorithm_name = selected_algo
        title_suffix = " (Historical)"
        color = "#17a2b8"  # Blue for historical
    else:
        # Show live data for running algorithm
        if not proc_store.get("running"):
            return html.Div([
                html.H5("No algorithm running", style={"textAlign": "center", "color": "#6c757d"})
            ])
        algorithm_name = proc_store.get("algorithm")
        title_suffix = " (Live)"
        color = "#28a745"  # Green for live
    
    if not algorithm_name:
        return html.Div([
            html.H5("No algorithm selected", style={"textAlign": "center", "color": "#6c757d"})
        ])
    
    # Load data
    csv_file = find_latest_csv(algorithm_name)
    if not csv_file:
        return html.Div([
            html.H5(f"No data file found for {algorithm_name}", style={"textAlign": "center", "color": "#dc3545"})
        ])
    
    df = load_csv_safe(csv_file)
    if df is None or df.empty:
        return html.Div([
            html.H5(f"No data available for {algorithm_name}", style={"textAlign": "center", "color": "#ffc107"})
        ])
    
    # Create plot
    x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
    
    if plot_mode == "3d":
        fig = go.Figure([go.Scatter3d(
            x=x, y=y, z=z,
            mode="lines+markers",
            line=dict(color=color, width=3),
            marker=dict(size=2, color=color),
            name=algorithm_name
        )])
        fig.update_layout(
            scene=dict(
                xaxis_title="X[m]",
                yaxis_title="Y[m]",
                zaxis_title="Z[m]",
                aspectmode='cube'
            ),
            title=f"{algorithm_name}{title_suffix}",
            showlegend=False,
            height=600
        )
    else:
        fig = go.Figure([go.Scatter(
            x=x, y=y,
            mode="lines+markers",
            line=dict(color=color, width=3),
            marker=dict(size=4, color=color),
            name=algorithm_name
        )])
        fig.update_layout(
            xaxis_title="X[m]",
            yaxis_title="Y[m]",
            title=f"{algorithm_name}{title_suffix}",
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
        html.P(f"Data file: {csv_file.name}", style={"textAlign": "center", "color": "#6c757d", "fontSize": "12px"})
    ])

# -------------------------------------------------------------
if __name__ == "__main__":
    if not ALGO_FILES:
        print("[UI] ERROR: No algorithm files found!")
        print("[UI] Make sure you have:")
        print("  - device_listener/real_time.py")
        print("  - device_listener/real_time_new_alg.py")
        sys.exit(1)
    
    print(f"[UI] Starting with {len(ALGO_FILES)} algorithms available")
    app.run(debug=False, host='127.0.0.1', port=8050)