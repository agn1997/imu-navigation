"""HTML Layout Templates for IMU Visualizer"""

from dash import html, dcc
from typing import List, Dict, Any
from styles import COLORS, LAYOUT_STYLES, BUTTON_STYLES


def create_header():
    """Create the main header section"""
    return html.Div([
        html.H1("Air Navigator Control Panel", 
               className="display-4 text-primary", 
               style=LAYOUT_STYLES['title']),
        html.P("Real-time IMU position tracking - Integrated Version", 
               className="lead text-center"),
        html.Hr()
    ], className="jumbotron jumbotron-fluid", 
       style=LAYOUT_STYLES['header'])


def create_algorithm_controls(algo_options: List[Dict[str, Any]]):
    """Create algorithm selection and control section
    
    Args:
        algo_options: List of algorithm options for dropdown
        
    Returns:
        html.Div: Algorithm control section
    """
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


def create_main_layout(algo_options: List[Dict[str, Any]]):
    """Create the complete main application layout
    
    Args:
        algo_options: List of algorithm options
        
    Returns:
        html.Div: Complete application layout
    """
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
    """Create plot container with graph and metadata
    
    Args:
        figure: Plotly figure object
        algorithm_name: Name of current algorithm
        
    Returns:
        html.Div: Plot container with graph
    """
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