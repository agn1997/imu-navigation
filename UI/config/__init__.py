"""
Air Navigator UI Configuration Module
====================================

This module provides centralized configuration for the Air Navigator UI system.
Configuration values can be overridden by config/config.json file.

Usage:
    from config import CONFIG, paths, algorithms, ui
    from config import get_algorithm_config, get_available_algorithm_names
    from config import get_config, get_config_value
"""

from .config import (
    # Configuration classes
    Paths, Algorithms, DemoMode, UI, Device, DataProcessing, Compass, Logging, Advanced, MapPreview,
    
    # Singleton instances  
    CONFIG, paths, algorithms, demo_mode, ui, device, data_processing, compass, logging, advanced, validator, map_preview,
    
    # Utility functions
    get_algorithm_config,
    get_available_algorithm_names, 
    get_algorithm_display_options,
    get_csv_output_path,
    validate_and_setup
)

from .config_loader import (
    # Configuration loader functions
    get_config, reload_config, get_config_value,
    get_map_config, get_ui_config, get_device_config, 
    get_demo_config, get_paths_config
)

__all__ = [
    # Classes
    'Paths', 'Algorithms', 'DemoMode', 'UI', 'Device', 'DataProcessing', 'Compass', 'Logging', 'Advanced', 'MapPreview',
    
    # Instances
    'CONFIG', 'paths', 'algorithms', 'demo_mode', 'ui', 'device', 'data_processing', 'compass', 'logging', 'advanced', 'validator', 'map_preview',
    
    # Functions
    'get_algorithm_config', 'get_available_algorithm_names', 'get_algorithm_display_options',
    'get_csv_output_path', 'validate_and_setup',
    
    # Config loader functions
    'get_config', 'reload_config', 'get_config_value',
    'get_map_config', 'get_ui_config', 'get_device_config', 
    'get_demo_config', 'get_paths_config'
]
