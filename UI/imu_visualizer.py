"""Dash UI – multi-algorithm launcher & viewer for IMU logs."""
from __future__ import annotations

import glob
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
from dash import dcc, html, callback, Output, Input, State
import pandas as pd
import plotly.graph_objects as go
import webbrowser

# -------------------------------------------------------------------
# Config & paths
# -------------------------------------------------------------------
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
LISTENER_DIR = BASE_DIR / "device_listener"
LOG_DIR = BASE_DIR / "IMU_positions_exp"
LOG_DIR.mkdir(exist_ok=True)

IS_WINDOWS = os.name == "nt"
PAUSE_SIG = signal.CTRL_BREAK_EVENT if IS_WINDOWS else signal.SIGUSR1
STOP_SIG = signal.SIGINT
COLOR_CYCLE = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
]

# -------------------------------------------------------------------
# Utils for process handling
# -------------------------------------------------------------------

def spawn_listener(script: pathlib.Path, color: str) -> subprocess.Popen:
    env = os.environ.copy()
    env["LOG_TAG"] = script.stem
    cmd = [sys.executable, str(script)]
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if IS_WINDOWS else 0
    return subprocess.Popen(cmd, env=env, creationflags=flags)


def send(pid: int, sig: int):
    try:
        if IS_WINDOWS and sig == signal.CTRL_BREAK_EVENT:
            os.kill(pid, signal.CTRL_BREAK_EVENT)
        else:
            os.kill(pid, sig)
    except ProcessLookupError:
        pass

# -------------------------------------------------------------------
# Discover available algorithms automatically
# -------------------------------------------------------------------
ALGO_FILES = sorted(LISTENER_DIR.glob("real_time*.py"))
ALGO_OPTIONS = [{"label": f.stem, "value": f.stem} for f in ALGO_FILES]
FILE_FROM_STEM = {f.stem: f for f in ALGO_FILES}

# -------------------------------------------------------------------
# Dash app
# -------------------------------------------------------------------
logging.getLogger("werkzeug").setLevel(logging.ERROR)
app = dash.Dash(__name__)

# auto open browser
threading.Timer(1, lambda: webbrowser.open_new("http://localhost:8050")).start()

app.layout = html.Div(
    [
        html.H3("IMU Multi-Algorithm Visualizer"),
        dcc.Checklist(id="algos", options=ALGO_OPTIONS, value=[], inline=True),
        html.Button("Start selected", id="btn-start"),
        html.Button("Pause/Resume", id="btn-pause", disabled=True),
        html.Button("Restart", id="btn-restart", disabled=True),
        html.Span(id="status-span", style={"marginLeft": "1rem"}),
        html.Hr(),
        dcc.RadioItems(id="plot-mode", options=[{"label": "2-D", "value": "2d"}, {"label": "3-D", "value": "3d"}], value="2d", inline=True),
        dcc.Graph(id="live-plot", style={"height": "650px"}),
        dcc.Interval(id="tick", interval=1000, n_intervals=0),  # 1 Hz refresh
        dcc.Store(id="proc-store", data={}),
        dcc.Store(id="csv-cache", data={}),
    ]
)

# -------------------------------------------------------------------
# Callback: process control
# -------------------------------------------------------------------

@callback(
    Output("proc-store", "data"),
    Output("btn-pause", "disabled"),
    Output("btn-restart", "disabled"),
    Output("status-span", "children"),
    Output("status-span", "style"),
    Input("btn-start", "n_clicks"),
    Input("btn-pause", "n_clicks"),
    Input("btn-restart", "n_clicks"),
    State("algos", "value"),
    State("proc-store", "data"),
    prevent_initial_call=True,
)

def control(start, pause, restart, selected_algos, store):
    ctx = dash.callback_context.triggered_id
    store = store or {}

    # helper to build status
    def build_status(st):
        color = {"Running": "green", "Paused": "goldenrod", "Stopped": "silver"}[st]
        return st, {"color": color, "fontWeight": "bold"}

    # START -----------------------------------------------------------------
    if ctx == "btn-start":
        for stem in selected_algos:
            if stem in store:  # already running
                continue
            color = COLOR_CYCLE[len(store) % len(COLOR_CYCLE)]
            proc = spawn_listener(FILE_FROM_STEM[stem], color)
            store[stem] = {"pid": proc.pid, "color": color, "paused": False}
        btn_disable = len(store) == 0
        return store, btn_disable, btn_disable, *build_status("Running" if store else "Stopped")

    # PAUSE/RESUME -----------------------------------------------------------
    if ctx == "btn-pause" and store:
        # toggle all
        any_paused = any(v["paused"] for v in store.values())
        new_state = not any_paused
        for v in store.values():
            send(v["pid"], PAUSE_SIG)
            v["paused"] = new_state
        status = "Paused" if new_state else "Running"
        return store, False, False, *build_status(status)

    # RESTART ----------------------------------------------------------------
    if ctx == "btn-restart" and store:
        for stem, info in store.items():
            send(info["pid"], STOP_SIG)
            time.sleep(0.5)
            proc = spawn_listener(FILE_FROM_STEM[stem], info["color"])
            info["pid"] = proc.pid
            info["paused"] = False
        return store, False, False, *build_status("Running")

    # default
    status = "Paused" if any(v.get("paused") for v in store.values()) else ("Running" if store else "Stopped")
    return store, dash.no_update, dash.no_update, *build_status(status)

# -------------------------------------------------------------------
# CSV incremental reader per algorithm
# -------------------------------------------------------------------

def read_algo(tag: str, cache_entry: Dict[str, Any]):
    pattern = str(LOG_DIR / f"{tag}_IMU_positions_*.csv")
    try:
        latest = max(glob.glob(pattern), key=os.path.getmtime)
    except ValueError:
        return cache_entry, None

    if cache_entry.get("path") != latest:
        cache_entry = {"path": latest, "pos": 0, "header": None, "data": {}}

    with open(latest, "r") as f:
        if cache_entry["pos"] == 0:
            cache_entry["header"] = f.readline().strip().split(',')
            cache_entry["data"] = {c: [] for c in cache_entry["header"]}
            cache_entry["pos"] = f.tell()
        f.seek(cache_entry["pos"])
        lines = f.readlines()
        cache_entry["pos"] = f.tell()

    if not lines:
        return cache_entry, None
    df = pd.DataFrame([l.strip().split(',') for l in lines], columns=cache_entry["header"]).astype(float)
    for c in cache_entry["header"]:
        cache_entry["data"][c].extend(df[c].tolist())
    return cache_entry, df

# -------------------------------------------------------------------
# Plot callback
# -------------------------------------------------------------------

@callback(
    Output("live-plot", "figure"),
    Output("csv-cache", "data"),
    Input("tick", "n_intervals"),
    Input("plot-mode", "value"),
    State("proc-store", "data"),
    State("csv-cache", "data"),
    State("live-plot", "relayoutData"),
)

def refresh(_, mode, proc_store, cache, relayout):
    cache = cache or {}
    fig = go.Figure()

    if not proc_store:
        return fig, cache

    for stem, info in proc_store.items():
        cache_entry = cache.get(stem, {})
        cache_entry, _ = read_algo(stem, cache_entry)
        cache[stem] = cache_entry
        if not cache_entry.get("data"):
            continue
        df = pd.DataFrame(cache_entry["data"])
        x, y, z = df["X[m]"], df["Y[m]"], df["Z[m]"]
        if mode == "3d":
            fig.add_trace(go.Scatter3d(x=x, y=y, z=z, mode="lines", line=dict(color=info["color"]), name=stem))
        else:
            fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=info["color"]), name=stem))

    fig.update_layout(margin=dict(l=40, r=20, b=40, t=40))
    return fig, cache

# -------------------------------------------------------------------
if __name__ == "__main__":
    app.run()
