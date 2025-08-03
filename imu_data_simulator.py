import dash
from dash import dcc, html
from dash.dependencies import Output, Input, State
import pandas as pd
import plotly.graph_objects as go
import webbrowser
import threading
import glob, os, pathlib

# --- פתיחת דפדפן אוטומטית ---
def open_browser():
    webbrowser.get("windows-default").open("http://localhost:8050")

threading.Timer(1, open_browser).start()

# --- הגדרת אפליקציית Dash ---
app = dash.Dash(__name__)
app.title = 'Live 3D IMU Plot'

app.layout = html.Div([
    html.H2("Live 3D Trajectory from IMU"),
    dcc.Graph(id='live-3d-plot'),
    dcc.Interval(id='interval-component', interval=2000, n_intervals=0)
])

# --- עדכון גרף ---
@app.callback(
    Output('live-3d-plot', 'figure'),
    Input('interval-component', 'n_intervals'),
    State('live-3d-plot', 'relayoutData')
)
def update_graph(n, relayout_data):
    # Locate latest CSV anywhere under current directory
    csv_candidates = glob.glob("**/IMU_positions_*.csv", recursive=True)
    if not csv_candidates:
        return go.Figure()  # no data yet
    latest_csv = max(csv_candidates, key=os.path.getmtime)

    df = pd.read_csv(latest_csv)
    x = df['X[m]']
    y = df['Y[m]']
    z = df['Z[m]']

    # שמירת מצלמה נוכחית (אם קיימת)
    camera = None
    if isinstance(relayout_data, dict):
        for key in relayout_data:
            if key.startswith('scene.camera'):
                camera = relayout_data[key]
                break
    if not camera:
        camera = dict(eye=dict(x=1.5, y=1.5, z=1.5))  # זווית התחלתית

    # ציור הגרף
    fig = go.Figure(data=[go.Scatter3d(
        x=x, y=y, z=z,
        mode='lines+markers',
        line=dict(color='blue', width=4),
        marker=dict(size=2)
    )])

    fig.update_layout(
        scene=dict(
            xaxis_title='X (m)',
            yaxis_title='Y (m)',
            zaxis_title='Z (m)',
            camera=camera
        ),
        margin=dict(l=0, r=0, b=0, t=40)
    )

    return fig

# --- הרצת השרת ---
if __name__ == '__main__':
    app.run()