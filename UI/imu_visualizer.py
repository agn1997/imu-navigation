import pathlib

import dash
from dash import dcc, html
from dash.dependencies import Output, Input, State
import pandas as pd
import plotly.graph_objects as go
import webbrowser
import threading
import glob
import os

# Automatically open the browser
def open_browser():
    webbrowser.get("windows-default").open("http://localhost:8050")

threading.Timer(1, open_browser).start()

# Define the Dash app
app = dash.Dash(__name__)
app.title = 'Live 3D IMU Plot'

# App layout with hidden state store
app.layout = html.Div([
    html.H2("Live IMU Trajectory Viewer"),
    dcc.RadioItems(
        id='plot-mode',
        options=[
            {'label': '2-D', 'value': '2d'},
            {'label': '3-D', 'value': '3d'},
        ],
        value='2d',
        inline=True,
        style={'marginBottom': '10px'}
    ),
    dcc.Graph(id='live-3d-plot'),
    dcc.Store(id='csv-state', data={
        'path': None,
        'pos': 0,
        'header': None,
        'accum': {'X[m]': [], 'Y[m]': [], 'Z[m]': []}
    }),
    dcc.Interval(id='interval-component', interval=2000, n_intervals=0)
])

def read_new_data(state):
    # Find the latest CSV file matching pattern
    base_dir = pathlib.Path(__file__).resolve().parent.parent  # project root
    csv_candidates = glob.glob(str(base_dir / "IMU_positions_exp" / "IMU_positions_*.csv"))
    # print(csv_candidates)
    if not csv_candidates:
        return state, None
    path = max(csv_candidates, key=os.path.getmtime)

    # Initialize header and accumulated data on first load
    if state['path'] != path:
        state['path'] = path
        state['pos'] = 0
        with open(path, 'r') as f:
            header_line = f.readline().strip().split(',')
        state['header'] = header_line
        state['accum'] = {col: [] for col in header_line}

    new_rows = []
    with open(state['path'], 'r') as f:
        f.seek(state['pos'])
        if state['pos'] == 0:
            # Skip header row
            f.readline()
        for line in f:
            new_rows.append(line.strip().split(','))
        # Update file pointer position
        state['pos'] = f.tell()

    if not new_rows:
        return state, None

    # Convert new rows to DataFrame
    df_new = pd.DataFrame(new_rows, columns=state['header']).astype(float)
    # Update accumulated data
    for col in state['header']:
        state['accum'][col].extend(df_new[col].tolist())

    return state, df_new

# Update the graph callback
@app.callback(
    Output('live-3d-plot', 'figure'),
    Output('csv-state', 'data'),
    Input('interval-component', 'n_intervals'),
    Input('plot-mode', 'value'),
    State('csv-state', 'data'),
    State('live-3d-plot', 'relayoutData')
)
def update_graph(n, mode, state_data, relayout_data):
    # Read only new data from CSV
    state, df_new = read_new_data(state_data.copy())
    # If no new rows and not first interval, keep existing figure
    if df_new is None and n > 0:
        return dash.no_update, state

    # Create DataFrame from all accumulated data
    df_accum = pd.DataFrame(state['accum'])
    x, y, z = df_accum['X[m]'], df_accum['Y[m]'], df_accum['Z[m]']

    if mode == '3d':
        # Preserve camera position if user rotated the view
        camera = None
        if isinstance(relayout_data, dict):
            for key, val in relayout_data.items():
                if key.startswith('scene.camera'):
                    camera = val
                    break
        if camera is None:
            camera = dict(eye=dict(x=1.5, y=1.5, z=1.5))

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
            margin=dict(l=0, r=0, b=0, t=40),
            height=700,
            showlegend=False
        )
    else:
        fig = go.Figure(data=[go.Scatter(
            x=x, y=y,
            mode='lines+markers',
            line=dict(color='blue', width=3),
            marker=dict(size=3)
        )])
        # Preserve axis ranges if zoomed
        if isinstance(relayout_data, dict):
            xr = relayout_data.get('xaxis.range')
            yr = relayout_data.get('yaxis.range')
            if xr:
                fig.update_xaxes(range=xr)
            if yr:
                fig.update_yaxes(range=yr)
        fig.update_layout(
            xaxis_title='X (m)',
            yaxis_title='Y (m)',
            margin=dict(l=40, r=20, b=40, t=40),
            height=600,
            showlegend=False
        )

    return fig, state

# Run the server
if __name__ == '__main__':
    app.run()
