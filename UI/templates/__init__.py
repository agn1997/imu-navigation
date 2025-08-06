"""Templates package for IMU Visualizer UI components"""

from layout import (
    create_header,
    create_algorithm_controls,
    create_view_options, 
    create_main_layout,
    create_no_data_message,
    create_plot_container
)

from styles import COLORS, COMPASS_STYLES, BUTTON_STYLES, LAYOUT_STYLES, PLOT_CONFIG, ARROW_CONFIG

__all__ = [
    'create_header',
    'create_algorithm_controls', 
    'create_view_options',
    'create_main_layout',
    'create_no_data_message',
    'create_plot_container',
    'COLORS',
    'COMPASS_STYLES', 
    'BUTTON_STYLES',
    'LAYOUT_STYLES',
    'PLOT_CONFIG',
    'ARROW_CONFIG'
]