"""CSS Styles and Visual Constants for IMU Visualizer"""

# Color palette
COLORS = {
    'primary': '#28a745',      # Green
    'secondary': '#007bff',    # Blue  
    'warning': '#ffc107',      # Yellow
    'danger': '#dc3545',       # Red
    'muted': '#6c757d',        # Gray
    'success': '#28a745',      # Green
    'light': '#f8f9fa',        # Light gray
}

# Compass styles
COMPASS_STYLES = {
    'container': {
        "width": "100px", 
        "height": "100px", 
        "border": f"2px solid {COLORS['primary']}",
        "border-radius": "50%",
        "position": "relative",
        "margin": "10px auto",
        "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)"
    },
    'dual_compass': {
        "width": "85px",
        "height": "85px", 
        "border-radius": "50%",
        "position": "relative",
        "margin": "0 auto",
        "background": "linear-gradient(135deg, #e8f5e8 0%, #f8f9fa 100%)"
    },
    'cardinal_directions': {
        "position": "absolute",
        "font-weight": "bold",
        "font-size": "14px"
    },
    'needle': {
        "position": "absolute", 
        "top": "50%", 
        "left": "50%",
        "transform-origin": "center", 
        "font-size": "16px", 
        "color": COLORS['danger'],
        "transition": "transform 0.5s ease"
    }
}

# Button styles
BUTTON_STYLES = {
    'calibrate': {
        "width": "100%", 
        "marginTop": "10px"
    }
}

# Layout styles
LAYOUT_STYLES = {
    'header': {
        "padding": "2rem 1rem"
    },
    'title': {
        "textAlign": "center"
    },
    'no_data': {
        "textAlign": "center", 
        "color": COLORS['muted']
    }
}

# Plot configuration
PLOT_CONFIG = {
    "displayModeBar": True,
    "scrollZoom": True,
    "doubleClick": "autosize"
}

# Arrow configuration
ARROW_CONFIG = {
    'min_distance': 0.5,  # Minimum movement distance to show arrow
    'max_arrows': 8,      # Maximum number of arrows to display
    'arrow_color': '#ff6b6b',
    'arrow_size': 1.2,
    'arrow_width': 2.5
}