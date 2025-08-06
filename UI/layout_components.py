"""UI Layout Components - Separated from business logic"""

from dash import html, dcc
from typing import List, Dict, Any

# Style constants
COLORS = {
    'primary': '#28a745', 'secondary': '#007bff', 'warning': '#ffc107', 
    'danger': '#dc3545', 'muted': '#6c757d', 'success': '#28a745'
}

def create_main_layout(algo_options: List[Dict[str, Any]]):
    return html.Div([
        dcc.Store(id="plot-mode", data="2d"),
        dcc.Store(id="show-arrows", data=["arrows"]),
        dcc.Store(id="data-count", data="0"),
        # 👇 This makes sure it’s rendered
        dcc.Interval(id="startup-check", interval=100, n_intervals=0, max_intervals=1),
        dcc.Interval(id="on-init-trigger", interval=500, n_intervals=0, max_intervals=1),
        dcc.Interval(id="timer", interval=1000, n_intervals=0),

        html.Div(id="plot-container", style={
            "flex": "1",
            "height": "80vh",  # ✅ יתפוס תמיד 80% מגובה המסך
            "padding": "20px",
            "boxSizing": "border-box",
            "overflow": "hidden"
        }),

        html.Div([
            html.Div([
                html.H4("Distance", style={
                    "marginBottom": "10px",
                    "borderBottom": "2px solid #888",
                    "color": "white"
                }),
                html.Div("Data goes here", id="box-a-content", style={"color": "white"})
            ], style={
                "backgroundColor": "#444",
                "padding": "20px",
                "marginBottom": "20px",
                "borderRadius": "10px",
                "height": "20vh",
                "minHeight": "20vh",
                "flex": "1"
                }),

            html.Div([
                html.H4("Duration", style={
                    "marginBottom": "10px",
                    "borderBottom": "2px solid #888",
                    "color": "white"
                }),
                html.Div("Data goes here", id="box-b-content", style={"color": "white"})
            ], style={
                "backgroundColor": "#444",
                "padding": "20px",
                "marginBottom": "20px",
                "borderRadius": "10px",
                "height": "20vh",
                "minHeight": "20vh",
                "flex": "1"
                }),


            html.Div([
                html.H4("XIMU Status", style={
                    "marginBottom": "10px",
                    "borderBottom": "2px solid #888",
                    "color": "white"
                }),
                html.Div(html.Span("Stopped", id="status-led", className="badge",
                                   style={"color": "white", "backgroundColor": 'transparent'}))
            ], style={
                "backgroundColor": "#444",
                "padding": "20px",
                "marginBottom": "20px",
                "borderRadius": "10px",
                "height": "20vh",

                "minHeight": "20vh",
                "flex": "1"
                }),

        ], style={
            "width": "300px",
            "maxWidth": "20%",
            "padding": "20px",
            "marginTop": "5vh",
            "display": "flex",
            "flexDirection": "column",
            "gap": "20px",
            "height": "100vh",

        })
    ], style={
        "display": "flex",
        "flexDirection": "row",
        "height": "100vh",
        "backgroundColor": "#1e1e1e"
    })

    """Create the complete application layout"""
    # return html.Div([
        # Header
        # html.Div([
        #     html.H1("Air Navigator Control Panel", className="display-4 text-primary", style={"textAlign": "center"}),
        #     html.P("Real-time IMU position tracking - Integrated Version", className="lead text-center"),
        #     html.Hr()
        # ], className="jumbotron jumbotron-fluid", style={"padding": "2rem 1rem"}),

        # Control Panel
        # html.Div([
            # html.Div([
                # html.H4("Algorithm Selection", className="mb-3"),
                # dcc.Dropdown(
                #     id="algo-dropdown",
                #     options=algo_options,
                #     value=algo_options[0]["value"] if algo_options else None,
                #     placeholder="Select an algorithm...",
                #     className="mb-3"
                # ),
                # html.Div([
                #     html.Button("Start Algorithm", id="btn-start", className="btn btn-success btn-lg mr-2", disabled=False),
                #     html.Button("Stop Algorithm", id="btn-stop", className="btn btn-danger btn-lg mr-2", disabled=True),
                # ], className="mb-3"),
                # html.Div([
                #     html.Span("Status: ", className="font-weight-bold"),
                #     html.Span("Stopped", id="status-led", className="badge",
                #              style={"color": "white", "backgroundColor": COLORS['muted']})
                # ])
            # ], className="col-md-6"),

            # html.Div([
            #     html.H4("View Options", className="mb-3"),
            #     dcc.RadioItems(
            #         id="plot-mode",
            #         options=[{"label": "2D View", "value": "2d"}, {"label": "3D View", "value": "3d"}],
            #         value="2d", className="mb-3"
            #     ),
            #     html.Div([
            #         html.H6("Live Data Points:", className="mb-2"),
            #         html.Span("0", id="data-count", className="badge badge-info")
            #     ]),
            #     html.Div([
            #         html.H6("Direction Arrows:", className="mb-2 mt-3"),
            #         dcc.Checklist(
            #             id="show-arrows",
            #             options=[{"label": "Show movement direction", "value": "arrows"}],
            #             value=["arrows"], className="mb-2"
            #         )
            #     ]),
            # ], className="col-md-6")
        # ], className="row mb-4"),

        # Plot area
        # html.Div(id="plot-container"),
        # Auto-refresh timer
        # dcc.Interval(id="timer", interval=1000, n_intervals=0)
    # ], className="container-fluid")


def create_compass_widget(title, heading, color="#28a745", size="100px"):
    """Create a single compass widget"""
    if heading is None:
        # No data compass
        return html.Div([
            html.H6(title, className="text-center mb-2", style={"fontSize": "12px"}),
            html.Div([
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
            ], style={
                "position": "relative", "width": size, "height": size,
                "border": f"2px solid {color}", "border-radius": "50%",
                "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)",
                "margin": "0 auto"
            }),
            html.Div("--°", className="text-center mt-1", style={"fontSize": "10px", "color": "#666"})
        ])
    else:
        # Active compass with needle
        return html.Div([
            html.H6(title, className="text-center mb-2", style={"fontSize": "12px"}),
            html.Div([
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
                    "transform-origin": "center", "font-size": "16px", "color": "#dc3545",
                    "transition": "transform 0.5s ease"
                })
            ], style={
                "position": "relative", "width": size, "height": size,
                "border": f"2px solid {color}", "border-radius": "50%",
                "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)",
                "margin": "0 auto"
            }),
            html.Div(f"{heading:.0f}°", className="text-center mt-1", style={"fontSize": "10px", "fontWeight": "bold", "color": color})
        ])


def create_dual_compass(sensor_heading, calibrated_heading):
    """Create side-by-side dual compass display"""
    return html.Div([
        html.Div([
            create_compass_widget("Sensor", sensor_heading, COLORS['secondary'], "85px")
        ], className="col-6"),
        html.Div([
            create_compass_widget("Calibrated", calibrated_heading, COLORS['primary'], "85px")
        ], className="col-6")
    ], className="row")


def create_single_compass(title, heading, color=COLORS['primary']):
    """Create single compass display"""
    return create_compass_widget(title, heading, color, "100px")