"""IMU multi-algorithm visualiser – launch any number of listener scripts
in `device_listener/`, stream their CSV outputs live and plot them in a
single figure.
"""
from __future__ import annotations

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

# -------------------------------------------------------------
# Paths & discovery
# -------------------------------------------------------------
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
LISTENER_DIR = BASE_DIR / "device_listener"
LOG_DIR = BASE_DIR / "IMU_positions_exp"
LOG_DIR.mkdir(exist_ok=True)

# Discover shared algorithm files (excluding the data broker)
ALGO_FILES = sorted(LISTENER_DIR.glob("real_time*_shared.py"))  # auto-discover shared versions
FILE_FROM_STEM = {f.stem: f for f in ALGO_FILES}

# Add data broker
BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"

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
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([sys.executable, str(script)], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([sys.executable, str(script)], env=env, preexec_fn=os.setsid)

def spawn_broker() -> subprocess.Popen:
    """Start the IMU data broker"""
    env = os.environ.copy()
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([sys.executable, str(BROKER_FILE)], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([sys.executable, str(BROKER_FILE)], env=env, preexec_fn=os.setsid)

def is_broker_running():
    """Check if the data broker is currently running"""
    status_file = LOG_DIR / "broker_status.json"
    try:
        with open(status_file, 'r') as f:
            status = json.load(f)
            pid = status.get('pid')
            if pid:
                # Check if process is still alive
                try:
                    os.kill(pid, 0)  # Send signal 0 to check if process exists
                    return True
                except ProcessLookupError:
                    pass
    except (FileNotFoundError, json.JSONDecodeError):
        pass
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
        dcc.Checklist(
            id="algos-check",
            options=[{"label": f.stem, "value": f.stem} for f in ALGO_FILES],
            value=[],
            inline=True,
        ),
        html.Br(),
        html.Button("Start selected", id="btn-start"),
        html.Button("Pause / Resume", id="btn-toggle", disabled=True),
        html.Button("Restart", id="btn-restart", disabled=True),
        html.Span(id="status-led", style={"marginLeft": "1rem", "fontWeight": "bold"}),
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
    ]
)

# -------------------------------------------------------------
# Callback: process management
# -------------------------------------------------------------

def _status(store: Dict[str, Any]):
    if not store:
        return "Stopped", {"color": "silver"}
    if any(v.get("paused") for v in store.values()):
        return "Paused", {"color": "goldenrod"}
    return "Running", {"color": "green"}

@callback(
    Output("proc-store", "data"),
    Output("broker-store", "data"),
    Output("btn-toggle", "disabled"),
    Output("btn-restart", "disabled"),
    Output("status-led", "children"),
    Output("status-led", "style"),
    Input("btn-start", "n_clicks"),
    Input("btn-toggle", "n_clicks"),
    Input("btn-restart", "n_clicks"),
    State("algos-check", "value"),
    State("proc-store", "data"),
    State("broker-store", "data"),
    prevent_initial_call=True,
)

def manage(start, toggle, restart, selected, store, broker_store):
    ctx = dash.callback_context.triggered_id
    store = store or {}
    broker_store = broker_store or {}

    # START
    if ctx == "btn-start":
        # Start broker if not already running and we have selected algorithms
        if selected and not is_broker_running():
            try:
                broker_proc = spawn_broker()
                broker_store = {"pid": broker_proc.pid, "running": True}
                time.sleep(2)  # Give broker time to start up
                print("[UI] Started data broker")
            except Exception as e:
                print(f"[UI] Failed to start broker: {e}")
                return store, broker_store, not bool(store), not bool(store), "Error starting broker", {"color": "red"}
        
        # Start selected algorithms
        for stem in selected:
            if stem in store:
                continue
            colour = COLOR_CYCLE[len(store) % len(COLOR_CYCLE)]
            try:
                proc = spawn_listener(FILE_FROM_STEM[stem], stem)
                store[stem] = {"pid": proc.pid, "color": colour, "paused": False}
            except Exception as e:
                print(f"[UI] Failed to start {stem}: {e}")
        
        return store, broker_store, not bool(store), not bool(store), *_status(store)

    # PAUSE / RESUME
    if ctx == "btn-toggle" and store:
        paused_now = not any(v["paused"] for v in store.values())
        
        # Pause/resume broker first
        if broker_store.get("pid"):
            send_signal(broker_store["pid"], SIG_PAUSE)
        
        # Then pause/resume algorithms
        for v in store.values():
            send_signal(v["pid"], SIG_PAUSE)
            v["paused"] = paused_now
            
        return store, broker_store, False, False, *_status(store)

    # RESTART
    if ctx == "btn-restart" and store:
        # Stop all algorithms first
        for stem, info in store.items():
            send_signal(info["pid"], SIG_STOP)
        time.sleep(0.5)
        
        # Stop and restart broker
        if broker_store.get("pid"):
            send_signal(broker_store["pid"], SIG_STOP)
            time.sleep(0.5)
            
        try:
            broker_proc = spawn_broker()
            broker_store = {"pid": broker_proc.pid, "running": True}
            time.sleep(2)  # Give broker time to start up
        except Exception as e:
            print(f"[UI] Failed to restart broker: {e}")
            
        # Restart algorithms
        for stem, info in store.items():
            try:
                proc = spawn_listener(FILE_FROM_STEM[stem], stem)
                info.update(pid=proc.pid, paused=False)
            except Exception as e:
                print(f"[UI] Failed to restart {stem}: {e}")
                
        return store, broker_store, False, False, *_status(store)

    return store, broker_store, dash.no_update, dash.no_update, *_status(store)

# -------------------------------------------------------------
# CSV streaming helpers
# -------------------------------------------------------------

def _update_cache(tag: str, entry: Dict[str, Any]):
    pattern = LOG_DIR / f"{tag}_IMU_positions_*.csv"
    try:
        latest = max(glob.glob(str(pattern)), key=os.path.getmtime)
    except ValueError:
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
    State("proc-store", "data"),
    State("csv-cache", "data"),
)

def refresh_plot(_, mode, proc_store, cache):
    children = []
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
                    config={"displayModeBar": False, "staticPlot": False},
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
    app.run()