"""Compass Component for IMU Visualizer"""

from dash import html
from typing import Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from templates.styles import COLORS, COMPASS_STYLES


def create_compass_widget(title: str, heading: Optional[float], color: str = COLORS['primary'], size: str = "100px"):
    """Create a single compass widget
    
    Args:
        title: Title to display above compass
        heading: Current heading in degrees (None for inactive compass)
        color: Border and highlight color
        size: Size of compass (e.g., "100px", "85px")
    
    Returns:
        html.Div: Complete compass widget
    """
    
    compass_style = {
        "position": "relative", 
        "width": size, 
        "height": size,
        "border": f"2px solid {color}", 
        "border-radius": "50%",
        "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)",
        "margin": "0 auto"
    }
    
    if heading is None:
        # Inactive compass
        compass_content = html.Div([
            # Cardinal directions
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
            # Inactive compass icon
            html.Div("🧭", style={
                "position": "absolute", "top": "50%", "left": "50%", 
                "transform": "translate(-50%, -50%)", "font-size": "20px", "opacity": "0.5"
            })
        ], style=compass_style)
        
        heading_display = "--°"
        
    else:
        # Active compass with needle
        compass_content = html.Div([
            # Cardinal directions (N highlighted when active)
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
            # Compass needle
            html.Div("📍", style={
                "position": "absolute", "top": "50%", "left": "50%", 
                "transform": f"translate(-50%, -50%) rotate({heading}deg)",
                "transform-origin": "center", "font-size": "16px", "color": COLORS['danger'],
                "transition": "transform 0.5s ease"
            })
        ], style=compass_style)
        
        heading_display = f"{heading:.0f}°"
    
    return html.Div([
        html.H6(title, className="text-center mb-2", style={"fontSize": "12px"}),
        compass_content,
        html.Div(heading_display, className="text-center mt-1", 
                style={"fontSize": "10px", "fontWeight": "bold", "color": color})
    ])


def create_dual_compass(sensor_heading: Optional[float], calibrated_heading: Optional[float]):
    """Create side-by-side dual compass display
    
    Args:
        sensor_heading: Heading from sensor data
        calibrated_heading: Heading after user calibration
        
    Returns:
        html.Div: Dual compass layout
    """
    return html.Div([
        html.Div([
            create_compass_widget("Sensor", sensor_heading, COLORS['secondary'], "85px")
        ], className="col-6"),
        html.Div([
            create_compass_widget("Calibrated", calibrated_heading, COLORS['primary'], "85px")
        ], className="col-6")
    ], className="row")


def create_single_compass(title: str, heading: Optional[float], color: str = COLORS['primary']):
    """Create single compass display
    
    Args:
        title: Compass title
        heading: Current heading
        color: Compass color theme
        
    Returns:
        html.Div: Single compass widget
    """
    return create_compass_widget(title, heading, color, "100px")