"""
Configuration Loader for Air Navigator
=====================================

Loads configuration from external config.json file with fallback to defaults.
This allows users to modify settings without rebuilding the application.
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional

def find_config_file() -> Optional[Path]:
    """
    Find config.json file in multiple possible locations:
    PRIORITY ORDER (user customization takes precedence):
    1. config/config.json (relative to executable directory) - USER CUSTOMIZATION
    2. config/config.json (relative to current working directory) 
    3. config/config.json (relative to script directory)
    
    This ensures that when built as executable, the config.json next to the .exe
    takes priority over any bundled configuration files.
    """
    
    # Determine base paths to search (in priority order)
    search_paths = []
    
    # 1. HIGHEST PRIORITY: Directory containing the executable (for user customization)
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller executable - prioritize executable directory
        exe_dir = Path(sys.executable).parent
        search_paths.append(exe_dir)
        search_paths.append(exe_dir.parent)  # In case exe is in subdirectory
    
    # 2. Current working directory 
    search_paths.append(Path.cwd())
    
    # 3. LOWEST PRIORITY: Script directory (development mode)
    if not getattr(sys, 'frozen', False):
        # Running as script
        script_dir = Path(__file__).parent.parent.parent  # Go up from UI/config/
        search_paths.append(script_dir)
    
    # Try each location in priority order
    for base_path in search_paths:
        config_path = base_path / "config" / "config.json"
        if config_path.exists():
            return config_path
    
    return None

def load_json_config() -> Dict[str, Any]:
    """
    Load configuration from config.json file.
    Returns empty dict if file not found or invalid.
    """
    config_path = find_config_file()
    
    if not config_path:
        print("📄 No config.json found, using defaults")
        return {}
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print(f"📄 Loaded config from: {config_path}")
        
        # Show if this is user customization or default
        if getattr(sys, 'frozen', False):
            exe_dir = Path(sys.executable).parent
            if config_path.parent.parent == exe_dir:
                print("✨ Using user-customized configuration")
        
        return config
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in config file {config_path}: {e}")
        print("📄 Using default configuration")
        return {}
    except Exception as e:
        print(f"❌ Error reading config file {config_path}: {e}")
        print("📄 Using default configuration")
        return {}

def get_nested_value(config: Dict[str, Any], path: str, default: Any = None) -> Any:
    """
    Get a nested value from config using dot notation.
    Example: get_nested_value(config, "ui.server.port", 8055)
    """
    keys = path.split('.')
    value = config
    
    try:
        for key in keys:
            value = value[key]
        return value
    except (KeyError, TypeError):
        return default

def merge_configs(default_config: Dict[str, Any], user_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively merge user config into default config.
    User config values override defaults.
    """
    result = default_config.copy()
    
    for key, value in user_config.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_configs(result[key], value)
        else:
            result[key] = value
    
    return result

def validate_config_paths(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and convert relative paths to absolute paths.
    Ensures paths work regardless of working directory.
    """
    # Find the project root (directory containing config.json)
    config_file = find_config_file()
    if config_file:
        project_root = config_file.parent.parent
    else:
        # Fallback to current directory
        project_root = Path.cwd()
    
    # Convert relative paths to absolute
    if 'map' in config and 'image_path' in config['map']:
        image_path = Path(config['map']['image_path'])
        if not image_path.is_absolute():
            config['map']['image_path'] = str(project_root / image_path)
    
    if 'demo_mode' in config and 'csv_path' in config['demo_mode']:
        csv_path = Path(config['demo_mode']['csv_path'])
        if not csv_path.is_absolute():
            config['demo_mode']['csv_path'] = str(project_root / csv_path)
    
    if 'paths' in config:
        for path_key in ['imu_positions_dir', 'offline_results_dir', 'raw_data_dir']:
            if path_key in config['paths']:
                path_value = Path(config['paths'][path_key])
                if not path_value.is_absolute():
                    config['paths'][path_key] = str(project_root / path_value)
    
    return config

# Global configuration cache
_cached_config: Optional[Dict[str, Any]] = None

def get_config() -> Dict[str, Any]:
    """
    Get the merged configuration (defaults + user overrides).
    Cached after first load for performance.
    """
    global _cached_config
    
    if _cached_config is None:
        # Load user configuration
        user_config = load_json_config()
        
        # Validate and convert paths
        user_config = validate_config_paths(user_config)
        
        # Cache the result
        _cached_config = user_config
    
    return _cached_config

def reload_config() -> Dict[str, Any]:
    """
    Force reload configuration from file.
    Useful for development or if config file changes.
    """
    global _cached_config
    _cached_config = None
    return get_config()

def get_config_value(path: str, default: Any = None) -> Any:
    """
    Get a specific configuration value using dot notation.
    Example: get_config_value("ui.server.port", 8055)
    """
    config = get_config()
    return get_nested_value(config, path, default)

# Convenience functions for common config access
def get_map_config() -> Dict[str, Any]:
    """Get map configuration"""
    return get_config_value("map", {})

def get_ui_config() -> Dict[str, Any]:
    """Get UI configuration"""
    return get_config_value("ui", {})

def get_device_config() -> Dict[str, Any]:
    """Get device configuration"""
    return get_config_value("device", {})

def get_demo_config() -> Dict[str, Any]:
    """Get demo mode configuration"""
    return get_config_value("demo_mode", {})

def get_paths_config() -> Dict[str, Any]:
    """Get paths configuration"""
    return get_config_value("paths", {})
