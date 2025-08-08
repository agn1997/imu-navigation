"""UI Layout Components - Separated from business logic"""

from dash import html, dcc
from typing import List, Dict, Any

# Import configuration
from config import ui

# Style constants from configuration
COLORS = ui.COLORS

def create_main_layout(algo_options: List[Dict[str, Any]]):
    return html.Div([
        dcc.Store(id="plot-mode", data=ui.DEFAULT_PLOT_MODE),
        dcc.Store(id="show-arrows", data=["arrows"] if ui.DEFAULT_SHOW_ARROWS else []),
        dcc.Store(id="data-count", data="0"), #can be deleted
        
        # Pin point calibration stores
        dcc.Store(id="calibration-state", data="pin_a"),  # "pin_a", "pin_b", "reset"
        dcc.Store(id="calibration-point-a", data=None),
        dcc.Store(id="calibration-point-b", data=None),
        # 👇 This makes sure it's rendered
        dcc.Interval(id="startup-check", interval=ui.STARTUP_CHECK_INTERVAL, n_intervals=0, max_intervals=1),
        dcc.Interval(id="on-init-trigger", interval=ui.INIT_TRIGGER_INTERVAL, n_intervals=0, max_intervals=1),
        dcc.Interval(id="timer", interval=ui.TIMER_INTERVAL, n_intervals=0),

        html.Div(id="plot-container", style={
            "flex": "1",
            "height": ui.PLOT_HEIGHT,
            "padding": ui.PLOT_PADDING,
            "boxSizing": "border-box",
            "overflow": "hidden"
        }),

        html.Div([
            html.Div([
                html.H4("📍 Positioning", style={
                    "marginBottom": "1vh",
                    "borderBottom": "0.2vh solid #888",
                    "color": "white"
                }),
                html.Div([
                    html.Small("Distance: ", style={"color": "#ccc", "fontSize": "12px"}),
                    html.Span(id="Distance-data", style={"color": "white", "fontSize": "16px", "fontWeight": "bold"})
                ], style={"marginBottom": "4px"}),
                
                html.Div([
                    html.Small("Duration: ", style={"color": "#ccc", "fontSize": "12px"}),
                    html.Span(id="Duration-data", style={"color": "white", "fontSize": "16px", "fontWeight": "bold"})
                ], style={"marginBottom": "8px"}),
                
                html.Button("📍 Pin Point A", 
                    id="pin-point-btn", 
                    className="btn btn-primary",
                    style={
                        "width": "100%",
                        "marginBottom": "8px",
                        "fontSize": "14px",
                        "fontWeight": "bold",
                        "padding": "8px 12px",
                        "minHeight": "35px"
                    }
                ),
                html.Div(id="pin-point-status", 
                    children="Click to set Point A",
                    style={
                        "color": "#ccc",
                        "fontSize": "11px",
                        "textAlign": "center",
                        "lineHeight": "1.3"
                    }
                )
            ], style={
                "backgroundColor": "#444",
                "padding": "2vh",
                "marginBottom": "2vh",
                "borderRadius": "1vh",
                "height": "20vh",
                "minHeight": "20vh",
                "flex": "1"
            }),

            html.Div([
                html.H4("🗺️ Map Preview", style={
                    "marginBottom": "1vh",
                    "borderBottom": "0.2vh solid #888",
                    "color": "white"
                }),
                html.Div(id="map-preview-container", 
                    children="Loading map...",
                    style={
                        "color": "white",
                        "textAlign": "center",
                        "height": "150px",
                        "display": "flex",
                        "alignItems": "center",
                        "justifyContent": "center"
                    }
                )
            ], style={
                "backgroundColor": "#444",
                "padding": "2vh",
                "marginBottom": "2vh",
                "borderRadius": "1vh",
                "height": "20vh",
                "minHeight": "20vh",
                "flex": "1"
            }),

            html.Div([
                html.H4("XIMU Status", style={
                    "marginBottom": "1vh",
                    "borderBottom": "0.2vh solid #888",
                    "color": "white"
                }),
                html.Div(html.Span("Stopped", id="ximu-status-led", className="badge",
                                   style={"color": "white", "backgroundColor": 'transparent'}))
            ], style={
                "backgroundColor": "#444",
                "padding": "2vh",
                "marginBottom": "2vh",
                "borderRadius": "1vh",
                "height": "20vh",
                "minHeight": "20vh",
                "flex": "1"
            }),



        ], style={
            "width": "20vw",
            "maxWidth": "25vw",
            "padding": "2vh",
            "marginTop": "5vh",
            "display": "flex",
            "flexDirection": "column",
            "gap": "2vh",
            "height": "95vh",
        })
    ], style={
        "display": "flex",
        "flexDirection": "row",
        "height": "100%",
        "backgroundColor": "#1e1e1e"
    })


def create_compass_widget(title, heading, color="#28a745", size="12vh"):
    if heading is None:
        return html.Div([
            html.H6(title, className="text-center mb-2", style={"fontSize": "1.2vh"}),
            html.Div([
                html.Div("N", style={
                    "position": "absolute", "top": "5%", "left": "50%",
                    "transform": "translateX(-50%)", "font-weight": "bold", "color": "#666"
                }),
                html.Div("S", style={
                    "position": "absolute", "bottom": "5%", "left": "50%",
                    "transform": "translateX(-50%)", "font-weight": "bold", "color": "#666"
                }),
                html.Div("E", style={
                    "position": "absolute", "top": "50%", "right": "5%",
                    "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
                }),
                html.Div("W", style={
                    "position": "absolute", "top": "50%", "left": "5%",
                    "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
                }),
                html.Div("🧭", style={
                    "position": "absolute", "top": "50%", "left": "50%",
                    "transform": "translate(-50%, -50%)", "font-size": "2vh", "opacity": "0.5"
                })
            ], style={
                "position": "relative", "width": size, "height": size,
                "border": f"2px solid {color}", "border-radius": "50%",
                "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)",
                "margin": "0 auto"
            }),
            html.Div("--°", className="text-center mt-1", style={"fontSize": "1vh", "color": "#666"})
        ])
    else:
        return html.Div([
            html.H6(title, className="text-center mb-2", style={"fontSize": "1.2vh"}),
            html.Div([
                html.Div("N", style={
                    "position": "absolute", "top": "5%", "left": "50%",
                    "transform": "translateX(-50%)", "font-weight": "bold", "color": color
                }),
                html.Div("S", style={
                    "position": "absolute", "bottom": "5%", "left": "50%",
                    "transform": "translateX(-50%)", "font-weight": "bold", "color": "#666"
                }),
                html.Div("E", style={
                    "position": "absolute", "top": "50%", "right": "5%",
                    "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
                }),
                html.Div("W", style={
                    "position": "absolute", "top": "50%", "left": "5%",
                    "transform": "translateY(-50%)", "font-weight": "bold", "color": "#666"
                }),
                html.Div("📍", style={
                    "position": "absolute", "top": "50%", "left": "50%",
                    "transform": f"translate(-50%, -50%) rotate({heading}deg)",
                    "transform-origin": "center", "font-size": "2vh", "color": "#dc3545",
                    "transition": "transform 0.5s ease"
                })
            ], style={
                "position": "relative", "width": size, "height": size,
                "border": f"2px solid {color}", "border-radius": "50%",
                "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)",
                "margin": "0 auto"
            }),
            html.Div(f"{heading:.0f}°", className="text-center mt-1", style={"fontSize": "1vh", "fontWeight": "bold", "color": color})
        ])

def create_dual_compass(sensor_heading, calibrated_heading):
    return html.Div([
        html.Div([
            create_compass_widget("Sensor", sensor_heading, COLORS['secondary'], "10vh")
        ], className="col-6"),
        html.Div([
            create_compass_widget("Calibrated", calibrated_heading, COLORS['primary'], "10vh")
        ], className="col-6")
    ], className="row")

def create_single_compass(title, heading, color=COLORS['primary']):
    return create_compass_widget(title, heading, color, "12vh")


