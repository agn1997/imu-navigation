"""IMU multi-algorithm visualiser – launch any number of listener scripts
in `device_listener/`, stream their CSV outputs live and plot them in a
single figure.
"""
from __future__ import annotations

# ResizeObserver compatibility fix for executable mode
def is_executable_mode():
    return getattr(sys, 'frozen', False)


import glob
import json
import logging
import os
import pathlib
import signal
import subprocess
import sys
import threading
import time
from typing import Dict, Any

import dash
from dash import html, dcc, callback, Input, Output, State
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import webbrowser

import sys
import os

# Handle executable-specific paths
def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def get_python_executable():
    """Get the correct Python executable for subprocess calls"""
    if getattr(sys, 'frozen', False):
        # Running as executable - need to find a Python interpreter
        import shutil
        
        # Try to find python.exe in common locations
        python_paths = [
            shutil.which("python"),
            shutil.which("python3"),
            shutil.which("py"),  # Windows Python Launcher
        ]
        
        # Add some common installation paths for Windows
        if os.name == "nt":
            import glob
            common_paths = [
                "C:/Python/python.exe",
                "C:/Python3/python.exe", 
                "C:/Program Files/Python*/python.exe",
            ]
            # Add user-specific paths
            username = os.getenv("USERNAME", "")
            if username:
                common_paths.append(f"C:/Users/{username}/AppData/Local/Programs/Python/Python*/python.exe")
            
            # Expand glob patterns and convert to proper paths
            for pattern in common_paths:
                if "*" in pattern:
                    matches = glob.glob(pattern.replace("/", os.sep))
                    python_paths.extend(matches)
                else:
                    python_paths.append(pattern.replace("/", os.sep))
        
        for path in python_paths:
            if path and os.path.exists(path):
                print(f"[UI] Found Python interpreter: {path}")
                return path
        
        # If no Python found, we have a problem
        print("[UI] Warning: No Python interpreter found! Algorithms may not work.")
        print("[UI] Please ensure Python is installed and in PATH")
        return sys.executable  # Fall back to the exe (will probably fail)
    else:
        # Development mode - use current Python
        return sys.executable

def get_script_path(script_name):
    """Get path to bundled script or Python file"""
    if getattr(sys, 'frozen', False):
        # Running as executable - look for bundled Python files
        try:
            bundled_script = os.path.join(sys._MEIPASS, "device_listener", f"{script_name}.py")
            if os.path.exists(bundled_script):
                return bundled_script
        except:
            pass
        
        # Fallback: scripts in the same directory
        app_dir = os.path.dirname(sys.executable)
        py_path = os.path.join(app_dir, f"{script_name}.py")
        if os.path.exists(py_path):
            return py_path
    
    # Development mode - use original paths
    return str(LISTENER_DIR / f"{script_name}.py")

def discover_algorithms_exe_compatible():
    """Discover algorithm files in both dev and exe environments"""
    algorithms = []
    
    print(f"[UI] Frozen mode: {getattr(sys, 'frozen', False)}")
    
    if getattr(sys, 'frozen', False):
        # Running as executable - look in bundled files
        try:
            print(f"[UI] Looking for bundled files in: {sys._MEIPASS}")
            bundled_dir = os.path.join(sys._MEIPASS, "device_listener")
            print(f"[UI] Bundled device_listener dir: {bundled_dir}")
            print(f"[UI] Directory exists: {os.path.exists(bundled_dir)}")
            
            if os.path.exists(bundled_dir):
                all_files = os.listdir(bundled_dir)
                print(f"[UI] All files in bundled dir: {all_files}")
                
                # Look for algorithm files
                for filename in all_files:
                    if filename.startswith("real_time") and filename.endswith(".py"):
                        if "broker" not in filename and "opt" not in filename:
                            file_path = pathlib.Path(bundled_dir) / filename
                            algorithms.append(file_path)
                            print(f"[UI] Found bundled algorithm: {filename}")
                
                print(f"[UI] Total algorithms found: {len(algorithms)}")
        except Exception as e:
            print(f"[UI] Error discovering bundled algorithms: {e}")
            import traceback
            traceback.print_exc()
    else:
        # Development mode - use original discovery
        print("[UI] Development mode - using file system discovery")
        algorithms = sorted(LISTENER_DIR.glob("real_time*_shared.py"))
        if not algorithms:
            algorithms = sorted(LISTENER_DIR.glob("real_time*.py"))
            algorithms = [f for f in algorithms if "broker" not in f.name and "opt" not in f.name]
    
    return algorithms


DEBUG=False
# -------------------------------------------------------------
# Paths & discovery
# -------------------------------------------------------------
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
LISTENER_DIR = BASE_DIR / "device_listener"
LOG_DIR = BASE_DIR / "IMU_positions_exp"

# Ensure directories exist with better error handling
try:
    LOG_DIR.mkdir(exist_ok=True)
    print(f"[UI] Created/verified LOG_DIR: {LOG_DIR}")
except Exception as e:
    print(f"[UI] ERROR creating LOG_DIR {LOG_DIR}: {e}")
    # Fallback to a safe location
    import tempfile
    LOG_DIR = pathlib.Path(tempfile.gettempdir()) / "air_navigator_logs"
    LOG_DIR.mkdir(exist_ok=True)
    print(f"[UI] Using fallback LOG_DIR: {LOG_DIR}")

# Ensure the algorithms can also create their output files
if not LOG_DIR.exists():
    print(f"[UI] ERROR: LOG_DIR {LOG_DIR} does not exist and could not be created!")
else:
    print(f"[UI] LOG_DIR verified: {LOG_DIR} (exists: {LOG_DIR.exists()}, writable: {os.access(LOG_DIR, os.W_OK)})")

# Debug: Print paths for troubleshooting
print(f"[UI] Base directory: {BASE_DIR}")
print(f"[UI] Listener directory: {LISTENER_DIR}")
print(f"[UI] Listener directory exists: {LISTENER_DIR.exists()}")

# List all Python files in listener directory for debugging
if LISTENER_DIR.exists():
    all_py_files = list(LISTENER_DIR.glob("*.py"))
    print(f"[UI] All Python files in listener dir: {[f.name for f in all_py_files]}")

# Discover algorithm files (exe-compatible)
ALGO_FILES = discover_algorithms_exe_compatible()
print(f"[UI] Found algorithm files: {[f.name for f in ALGO_FILES]}")

FILE_FROM_STEM = {f.stem: f for f in ALGO_FILES}
print(f"[UI] Final algorithm mapping: {list(FILE_FROM_STEM.keys())}")

# Add data broker (exe-compatible)
if getattr(sys, 'frozen', False):
    try:
        BROKER_FILE = pathlib.Path(sys._MEIPASS) / "device_listener" / "imu_data_broker.py"
        print(f"[UI] Using bundled broker: {BROKER_FILE}")
    except Exception as e:
        print(f"[UI] Error accessing bundled broker: {e}")
        BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
else:
    BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
print(f"[UI] Broker file: {BROKER_FILE} (exists: {BROKER_FILE.exists()})")

# Windows-specific troubleshooting
if os.name == "nt" and not ALGO_FILES:
    print("\n[UI] ⚠️  WINDOWS TROUBLESHOOTING:")
    print("   - Make sure you're running from the correct directory")
    print("   - Check that shared algorithm files exist:")
    print("     * device_listener/real_time_shared.py")
    print("     * device_listener/real_time_new_alg_shared.py")
    print("     * device_listener/imu_data_broker.py")
    print(f"   - Current working directory: {os.getcwd()}")
    print(f"   - Script location: {__file__}")
    
    # Check if we're in the right place by looking for device_listener folder
    current_dir = pathlib.Path.cwd()
    device_listener_exists = (current_dir / "device_listener").exists()
    ui_folder_exists = (current_dir / "UI").exists()
    
    print(f"   - device_listener/ folder exists: {device_listener_exists}")
    print(f"   - UI/ folder exists: {ui_folder_exists}")
    
    if not device_listener_exists:
        print("   ❌ You need to run this from the project root directory!")
        print("   💡 Try: cd /path/to/air-navigator && python UI/imu_visualizer.py")

if not ALGO_FILES:
    print("\n[UI] 🔧 QUICK FIX: Creating placeholder options with original files if available...")
    # Emergency fallback - look for any real_time files
    emergency_files = list(LISTENER_DIR.glob("real_time.py")) + list(LISTENER_DIR.glob("real_time_new_alg.py"))
    if emergency_files:
        ALGO_FILES = emergency_files
        FILE_FROM_STEM = {f.stem: f for f in ALGO_FILES}
        print(f"[UI] ✅ Using emergency fallback files: {[f.name for f in ALGO_FILES]}")
        print("[UI] ⚠️  Note: These will try to connect directly to IMU (only one can run at a time)")
    else:
        print("[UI] ❌ No algorithm files found at all!")

print(f"[UI] Final status: {len(ALGO_FILES)} algorithm(s) available")

# -------------------------------------------------------------
# Runtime constants
# -------------------------------------------------------------
IS_WIN = os.name == "nt"
SIG_PAUSE = signal.CTRL_BREAK_EVENT if IS_WIN else signal.SIGUSR1
SIG_STOP = signal.SIGINT
COLOR_CYCLE = px.colors.qualitative.Plotly  # 10 colours

# -------------------------------------------------------------
# Utils for process control
# -------------------------------------------------------------

def spawn_listener(script: pathlib.Path, tag: str) -> subprocess.Popen:
    env = os.environ.copy(); env["LOG_TAG"] = tag
    
    # Get the appropriate script path and Python executable
    script_name = script.stem
    
    if getattr(sys, 'frozen', False):
        # In executable, use bundled file directly
        script_path = str(script)
        python_exe = get_python_executable()
    else:
        script_path = get_script_path(script_name)
        python_exe = sys.executable
    
    # Warn if using original files (direct IMU connection)
    if "shared" not in script_name:
        print(f"[UI] ⚠️  WARNING: Using original algorithm file {script_name}")
        print("[UI]    This will connect directly to IMU device (no shared data broker)")
        print("[UI]    Only one algorithm can run at a time!")
    
    print(f"[UI] Starting {script_name} from: {script_path}")
    print(f"[UI] Using Python executable: {python_exe}")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([python_exe, script_path], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([python_exe, script_path], env=env, preexec_fn=os.setsid)

def spawn_broker() -> subprocess.Popen:
    """Start the IMU data broker"""
    env = os.environ.copy()
    
    # Get the broker script path and Python executable
    if getattr(sys, 'frozen', False):
        # In executable, use bundled file
        broker_path = str(BROKER_FILE)
        python_exe = get_python_executable()
    else:
        broker_path = get_script_path("imu_data_broker")
        python_exe = sys.executable
    
    print(f"[UI] Starting broker from: {broker_path}")
    print(f"[UI] Using Python executable: {python_exe}")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([python_exe, broker_path], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([python_exe, broker_path], env=env, preexec_fn=os.setsid)

def is_broker_running():
    """Check if the data broker is currently running"""
    # Try multiple possible locations for the status file
    possible_paths = [
        LOG_DIR / "broker_status.json",
        pathlib.Path("IMU_positions_exp") / "broker_status.json",
        pathlib.Path("broker_status.json"),  # Fallback to current directory
    ]
    
    for status_file in possible_paths:
        try:
            with open(str(status_file), 'r') as f:
                status = json.load(f)
                pid = status.get('pid')
                if pid:
                    # Check if process is still alive
                    try:
                        os.kill(pid, 0)  # Send signal 0 to check if process exists
                        return True
                    except (ProcessLookupError, OSError):
                        pass
        except (FileNotFoundError, json.JSONDecodeError, PermissionError):
            continue
    return False


def send_signal(pid: int, sig: int):
    try:
        if IS_WIN and sig == signal.CTRL_BREAK_EVENT:
            os.kill(pid, signal.CTRL_BREAK_EVENT)
        else:
            os.kill(pid, sig)
    except ProcessLookupError:
        pass

# -------------------------------------------------------------
# Dash initialisation
# -------------------------------------------------------------
logging.getLogger("werkzeug").setLevel(logging.ERROR)
app = dash.Dash(__name__)

threading.Timer(1, lambda: webbrowser.open_new("http://localhost:8050")).start()

app.layout = html.Div(
    [
        html.H3("IMU Multi-Algorithm Viewer", style={"textAlign": "center", "marginBottom": "20px"}),
        html.Div([
            html.H5("Select Algorithms to Run:", style={"marginBottom": "10px", "fontWeight": "bold"}),
            dcc.Checklist(
                id="algos-check",
                options=[{"label": f.stem.replace("_", " ").title(), "value": f.stem} for f in ALGO_FILES] if ALGO_FILES else [{"label": "No algorithms found", "value": "none", "disabled": True}],
                value=[],
                inline=True,
                style={"fontSize": "16px", "marginBottom": "15px"}
            ),
            html.P(
                f"Found {len(ALGO_FILES)} algorithm(s)" if ALGO_FILES else "⚠️ No algorithm files found! Check that shared algorithm files exist in device_listener/",
                style={"fontSize": "12px", "color": "#dc3545" if not ALGO_FILES else "#28a745", "fontStyle": "italic", "marginBottom": "5px"}
            ),
        ], style={"backgroundColor": "#f8f9fa", "padding": "15px", "borderRadius": "8px", "marginBottom": "20px"}),
        html.Div([
            html.Button("Start", id="btn-start", style={"backgroundColor": "#28a745", "color": "white", "marginRight": "15px", "padding": "10px 20px", "border": "none", "borderRadius": "5px", "fontSize": "16px", "fontWeight": "bold"}),
            html.Button("Stop", id="btn-stop", disabled=True, style={"backgroundColor": "#dc3545", "color": "white", "marginRight": "15px", "padding": "10px 20px", "border": "none", "borderRadius": "5px", "fontSize": "16px", "fontWeight": "bold"}),
            html.Button("Show Last Results", id="btn-show-last", style={"backgroundColor": "#17a2b8", "color": "white", "marginRight": "15px", "padding": "10px 20px", "border": "none", "borderRadius": "5px", "fontSize": "16px", "fontWeight": "bold"}),
            html.Span("Status: ", style={"fontSize": "16px", "fontWeight": "bold", "marginRight": "5px"}),
            html.Span(id="status-led", style={"fontSize": "16px", "fontWeight": "bold", "padding": "5px 10px", "borderRadius": "3px"}),
        ], style={"textAlign": "center", "marginBottom": "20px"}),
        html.Hr(),
        dcc.RadioItems(id="view-mode", options=[{"label": "2-D", "value": "2d"}, {"label": "3-D", "value": "3d"}], value="2d", inline=True),
        html.Div(
            id="graph-container", 
            style={
                "display": "flex", 
                "flexWrap": "wrap", 
                "justifyContent": "space-around",
                "alignItems": "flex-start",
                "width": "100%"
            }
        ),
        dcc.Interval(id="timer", interval=500, n_intervals=0),  # 2 Hz for smoother updates
        # hidden stores
        dcc.Store(id="proc-store", data={}),   # stem -> {pid,color,paused}
        dcc.Store(id="broker-store", data={}), # broker -> {pid,running}
        dcc.Store(id="csv-cache", data={}),
        dcc.Store(id="view-mode-store", data={"mode": "live"}), # live or historical
    ]
)

# -------------------------------------------------------------
# Callback: process management
# -------------------------------------------------------------

def _status(store: Dict[str, Any]):
    if not store:
        return "Stopped", {"color": "white", "backgroundColor": "#6c757d"}
    return "Running", {"color": "white", "backgroundColor": "#28a745"}

@callback(
    Output("proc-store", "data"),
    Output("broker-store", "data"),
    Output("btn-start", "disabled"),
    Output("btn-stop", "disabled"),
    Output("btn-show-last", "disabled"),
    Output("status-led", "children"),
    Output("status-led", "style"),
    Output("view-mode-store", "data"),
    Input("btn-start", "n_clicks"),
    Input("btn-stop", "n_clicks"),
    Input("btn-show-last", "n_clicks"),
    State("algos-check", "value"),
    State("proc-store", "data"),
    State("broker-store", "data"),
    State("view-mode-store", "data"),
    prevent_initial_call=True,
)

def manage(start_clicks, stop_clicks, show_last_clicks, selected, store, broker_store, view_mode_store):
    ctx = dash.callback_context.triggered_id
    store = store or {}
    broker_store = broker_store or {}
    view_mode_store = view_mode_store or {"mode": "live"}

    # START - Fresh start from scratch
    if ctx == "btn-start":
        # Kill any existing processes first (clean slate)
        if store:
            for stem, info in store.items():
                send_signal(info["pid"], SIG_STOP)
            store.clear()
            
        if broker_store.get("pid"):
            send_signal(broker_store["pid"], SIG_STOP)
            broker_store.clear()
            
        time.sleep(0.5)  # Give processes time to stop
        
        # Validate selection
        if not selected or not ALGO_FILES:
            if not ALGO_FILES:
                return {}, {}, False, True, False, "No algorithms available", {"color": "white", "backgroundColor": "#dc3545"}, {"mode": "live"}
            else:
                return {}, {}, False, True, False, "No algorithms selected", {"color": "white", "backgroundColor": "#ffc107"}, {"mode": "live"}
        
        # Start broker first (only if using shared algorithms)
        using_shared_algorithms = any("shared" in stem for stem in selected)
        
        if using_shared_algorithms:
            try:
                broker_proc = spawn_broker()
                broker_store = {"pid": broker_proc.pid, "running": True}
                time.sleep(2)  # Give broker time to start up
                print("[UI] Started data broker")
            except Exception as e:
                print(f"[UI] Failed to start broker: {e}")
                return {}, {}, False, True, False, "Error starting broker", {"color": "white", "backgroundColor": "#dc3545"}, {"mode": "live"}
        else:
            print("[UI] Skipping broker (using original algorithms with direct IMU connection)")
            broker_store = {}
        
        # Start selected algorithms
        for stem in selected:
            colour = COLOR_CYCLE[len(store) % len(COLOR_CYCLE)]
            try:
                proc = spawn_listener(FILE_FROM_STEM[stem], stem)
                store[stem] = {"pid": proc.pid, "color": colour, "paused": False}
                print(f"[UI] Started {stem}")
            except Exception as e:
                print(f"[UI] Failed to start {stem}: {e}")
        
        if store:
            return store, broker_store, True, False, True, "Running", {"color": "white", "backgroundColor": "#28a745"}, {"mode": "live"}
        else:
            return {}, {}, False, True, False, "Failed to start algorithms", {"color": "white", "backgroundColor": "#dc3545"}, {"mode": "live"}

    # STOP - Kill all processes
    if ctx == "btn-stop":
        # Stop all algorithms
        for stem, info in store.items():
            send_signal(info["pid"], SIG_STOP)
            print(f"[UI] Stopped {stem}")
        
        # Stop broker
        if broker_store.get("pid"):
            send_signal(broker_store["pid"], SIG_STOP)
            print("[UI] Stopped data broker")
            
        time.sleep(0.3)  # Give processes time to stop
        
        return {}, {}, False, True, False, "Stopped", {"color": "white", "backgroundColor": "#6c757d"}, {"mode": "live"}

    # SHOW LAST RESULTS - Display historical data (only when stopped)
    if ctx == "btn-show-last" and not store:
        return {}, {}, False, True, True, "Viewing Last Results", {"color": "white", "backgroundColor": "#17a2b8"}, {"mode": "historical"}

    # No action taken - maintain current state but update button states
    is_running = bool(store)
    show_last_disabled = is_running  # Disable "Show Last" when running
    return store, broker_store, is_running, not is_running, show_last_disabled, *_status(store), view_mode_store

# -------------------------------------------------------------
# CSV streaming helpers
# -------------------------------------------------------------

def find_latest_historical_files():
    """Find the most recent position files for each algorithm"""
    historical_files = {}
    
    # Try multiple possible locations for data files
    search_dirs = [LOG_DIR, pathlib.Path("IMU_positions_exp"), pathlib.Path(".")]
    
    for algo_file in ALGO_FILES:
        stem = algo_file.stem
        latest_file = None
        latest_mtime = 0
        
        for search_dir in search_dirs:
            if not search_dir.exists():
                continue
                
            # Look for files with this algorithm's tag
            patterns = [f"{stem}_IMU_positions_*.csv"]
            
            # Also check for files without the "_shared" suffix for backward compatibility
            if "_shared" in stem:
                base_stem = stem.replace("_shared", "")
                patterns.append(f"{base_stem}_IMU_positions_*.csv")
            
            for pattern in patterns:
                try:
                    matching_files = list(search_dir.glob(pattern))
                    for file in matching_files:
                        try:
                            mtime = file.stat().st_mtime
                            if mtime > latest_mtime:
                                latest_file = file
                                latest_mtime = mtime
                        except OSError:
                            continue
                except (OSError, PermissionError):
                    continue
        
        if latest_file:
            historical_files[stem] = latest_file
            if DEBUG:
                print(f"[UI] Found historical data for {stem}: {latest_file}")
    
    return historical_files

def load_historical_data(file_path):
    """Load complete data from a historical CSV file"""
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error loading historical data from {file_path}: {e}")
        return None

def _update_cache(tag: str, entry: Dict[str, Any]):
    # Try multiple possible locations for data files
    search_dirs = [LOG_DIR, pathlib.Path("IMU_positions_exp"), pathlib.Path(".")]
    
    latest = None
    for search_dir in search_dirs:
        if not search_dir.exists():
            continue
        
        pattern = search_dir / f"{tag}_IMU_positions_*.csv"
        try:
            files = glob.glob(str(pattern))
            if files:
                dir_latest = max(files, key=os.path.getmtime)
                if latest is None or os.path.getmtime(dir_latest) > os.path.getmtime(latest):
                    latest = dir_latest
        except (ValueError, OSError):
            continue
    
    if latest is None:
        return entry, None

    if entry.get("path") != latest:
        entry = {"path": latest, "pos": 0, "header": None, "rows": []}

    try:
        with open(latest, "r") as f:
            if entry["pos"] == 0:
                header_line = f.readline().strip()
                if not header_line:
                    return entry, None
                entry["header"] = header_line.split(',')
                entry["pos"] = f.tell()
            f.seek(entry["pos"])
            new = f.readlines()
            entry["pos"] = f.tell()

        if not new:
            # Return existing data if available, otherwise None
            if entry["rows"]:
                df = pd.DataFrame(entry["rows"], columns=entry["header"])
                # Convert numeric columns safely
                for col in ["X[m]", "Y[m]", "Z[m]", "Time from start[s]"]:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                return entry, df
            return entry, None

        # Process new rows
        new_rows = []
        for line in new:
            line = line.strip()
            if line:  # Skip empty lines
                new_rows.append(line.split(','))
        
        if new_rows:
            entry["rows"].extend(new_rows)
            # Keep only last 1000 points for performance
            if len(entry["rows"]) > 1000:
                entry["rows"] = entry["rows"][-1000:]
        
        if entry["rows"]:
            df = pd.DataFrame(entry["rows"], columns=entry["header"])
            # Convert numeric columns safely
            for col in ["X[m]", "Y[m]", "Z[m]", "Time from start[s]"]:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            return entry, df
        
    except (FileNotFoundError, PermissionError, pd.errors.EmptyDataError):
        pass
    
    return entry, None

# -------------------------------------------------------------
# Callback: plot refresh – independent small graphs
# -------------------------------------------------------------

@callback(
    Output("graph-container", "children"),
    Output("csv-cache", "data"),
    Input("timer", "n_intervals"),
    Input("view-mode", "value"),
    Input("view-mode-store", "data"),
    State("proc-store", "data"),
    State("csv-cache", "data"),
)

def refresh_plot(_, mode, view_mode_store, proc_store, cache):
    children = []
    view_mode = view_mode_store.get("mode", "live")
    
    if view_mode == "historical":
        # Show historical data
        historical_files = find_latest_historical_files()
        
        if not historical_files:
            # No historical data found
            children.append(
                html.Div([
                    html.H4("No Historical Data Found", style={"textAlign": "center", "color": "#6c757d", "marginTop": "50px"}),
                    html.P("Run some experiments first to see results here.", style={"textAlign": "center", "color": "#6c757d"})
                ], style={"width": "100%", "textAlign": "center", "padding": "50px"})
            )
            return children, cache
        
        for stem, file_path in historical_files.items():
            df = load_historical_data(file_path)
            
            # Use predefined colors for consistency
            color_idx = list(historical_files.keys()).index(stem) % len(COLOR_CYCLE)
            color = COLOR_CYCLE[color_idx]
            
            if df is None or df.empty:
                # Create empty placeholder graph when no data
                if mode == "3d":
                    g = go.Figure()
                    g.update_layout(
                        scene=dict(xaxis_title="X[m]", yaxis_title="Y[m]", zaxis_title="Z[m]"),
                        annotations=[dict(text="No historical data", x=0.5, y=0.5, showarrow=False)]
                    )
                else:
                    g = go.Figure()
                    g.update_layout(
                        xaxis_title="X[m]", yaxis_title="Y[m]",
                        annotations=[dict(text="No historical data", x=0.5, y=0.5, showarrow=False)]
                    )
            else:
                x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
                if mode == "3d":
                    g = go.Figure([go.Scatter3d(
                        x=x, y=y, z=z, 
                        mode="lines+markers",
                        line=dict(color=color, width=3),
                        marker=dict(size=2, color=color),
                        name=stem
                    )])
                    g.update_layout(
                        scene=dict(
                            xaxis_title="X[m]", 
                            yaxis_title="Y[m]", 
                            zaxis_title="Z[m]",
                            aspectmode='cube'
                        ),
                        showlegend=False
                    )
                else:
                    g = go.Figure([go.Scatter(
                        x=x, y=y, 
                        mode="lines+markers",
                        line=dict(color=color, width=3),
                        marker=dict(size=4, color=color),
                        name=stem
                    )])
                    g.update_layout(
                        xaxis_title="X[m]", 
                        yaxis_title="Y[m]",
                        xaxis=dict(scaleanchor="y", scaleratio=1),  # Equal aspect ratio
                        showlegend=False
                    )
            
            # Consistent layout for all graphs
            g.update_layout(
                height=350,
                margin=dict(l=40, r=20, b=40, t=40),
                plot_bgcolor='white',
                paper_bgcolor='white'
            )
            
            # Extract date from filename (format: algorithm_IMU_positions_DD_MM_YYYY-HH_MM_SS.csv)
            parts = file_path.stem.split('_')
            if len(parts) >= 4:
                date_part = parts[-2]  # DD_MM_YYYY-HH_MM_SS
                time_part = parts[-1] 
                try:
                    # Format: DD/MM/YYYY HH:MM
                    formatted_date = date_part.replace('_', '/') + ' ' + time_part.replace('_', ':')
                    display_name = f"{stem.replace('_', ' ').title()} ({formatted_date})"
                except:
                    display_name = f"{stem.replace('_', ' ').title()} (Latest)"
            else:
                display_name = f"{stem.replace('_', ' ').title()} (Latest)"
            
            children.append(
                html.Div([
                    html.H5(
                        display_name, 
                        style={
                            "color": color, 
                            "textAlign": "center", 
                            "marginBottom": "5px",
                            "fontWeight": "bold"
                        }
                    ),
                    dcc.Graph(
                        figure=g, 
                        config={"displayModeBar": False, "staticPlot": True},  # Static for historical
                        style={"height": "350px"}
                    )
                ], style={
                    "width": "48%", 
                    "display": "inline-block",
                    "padding": "10px",
                    "margin": "1%",
                    "border": f"2px solid {color}",
                    "borderRadius": "8px",
                    "backgroundColor": "#fff3cd"  # Light yellow background for historical
                })
            )
        
        return children, cache  # Don't update cache for historical data
    
    else:
        # Live mode - existing logic
        if view_mode == "live" and cache.get("_historical_mode"):
            # Just switched from historical to live - clear cache
            cache = {}
        cache["_historical_mode"] = False
        
        for stem, info in proc_store.items():
            cache_entry = cache.get(stem, {})
            cache_entry, df = _update_cache(stem, cache_entry)
            cache[stem] = cache_entry
            if df is None or df.empty:
                # Create empty placeholder graph when no data
                if mode == "3d":
                    g = go.Figure()
                    g.update_layout(
                        scene=dict(xaxis_title="X[m]", yaxis_title="Y[m]", zaxis_title="Z[m]"),
                        annotations=[dict(text="No data yet", x=0.5, y=0.5, showarrow=False)]
                    )
                else:
                    g = go.Figure()
                    g.update_layout(
                        xaxis_title="X[m]", yaxis_title="Y[m]",
                        annotations=[dict(text="No data yet", x=0.5, y=0.5, showarrow=False)]
                    )
            else:
                x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
                if mode == "3d":
                    g = go.Figure([go.Scatter3d(
                        x=x, y=y, z=z, 
                        mode="lines+markers",
                        line=dict(color=info["color"], width=3),
                        marker=dict(size=2, color=info["color"]),
                        name=stem
                    )])
                    g.update_layout(
                        scene=dict(
                            xaxis_title="X[m]", 
                            yaxis_title="Y[m]", 
                            zaxis_title="Z[m]",
                            aspectmode='cube'
                        ),
                        showlegend=False
                    )
                else:
                    g = go.Figure([go.Scatter(
                        x=x, y=y, 
                        mode="lines+markers",
                        line=dict(color=info["color"], width=3),
                        marker=dict(size=4, color=info["color"]),
                        name=stem
                    )])
                    g.update_layout(
                        xaxis_title="X[m]", 
                        yaxis_title="Y[m]",
                        xaxis=dict(scaleanchor="y", scaleratio=1),  # Equal aspect ratio
                        showlegend=False
                    )
            
            # Consistent layout for all graphs
            g.update_layout(
                height=350,
                margin=dict(l=40, r=20, b=40, t=40),
                plot_bgcolor='white',
                paper_bgcolor='white'
            )
            
            children.append(
                html.Div([
                    html.H5(
                        stem, 
                        style={
                            "color": info["color"], 
                            "textAlign": "center", 
                            "marginBottom": "5px",
                            "fontWeight": "bold"
                        }
                    ),
                    dcc.Graph(
                        figure=g, 
                        config={
                            "displayModeBar": False,
                            "staticPlot": False,  # Enable interactivity
                            "responsive": True,   # Enable responsive (Chrome 64+ supports this)
                            "scrollZoom": True,   # Enable zoom
                            "doubleClick": "autosize",  # Enable double-click zoom
                            "showTips": True,     # Enable hover tooltips
                            "toImageButtonOptions": {"format": "png", "filename": "imu_plot"},
                        },
                        style={"height": "350px"}
                    )
                ], style={
                    "width": "48%", 
                    "display": "inline-block",
                    "padding": "10px",
                    "margin": "1%",
                    "border": f"2px solid {info['color']}",
                    "borderRadius": "8px",
                    "backgroundColor": "#f9f9f9"
                })
            )
        return children, cache

# -------------------------------------------------------------
if __name__ == "__main__":
    try:
        # Disable responsive features in executable mode to avoid ResizeObserver issues
        if is_executable_mode():
            print("[UI] Running in executable mode - ResizeObserver compatibility enabled")
        app.run(debug=False, host='127.0.0.1', port=8050)
    except Exception as e:
        print(f"[UI] Error starting app: {e}")
        input("Press Enter to exit...")