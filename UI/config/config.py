"""
Air Navigator UI Configuration
=============================

Central configuration file for all UI parameters, paths, and system settings.
Configuration values can be overridden by config/config.json file.
"""

import os
from pathlib import Path
import pathlib
from typing import Dict, List, Any

# Import configuration loader
from .config_loader import get_config_value, get_config, get_map_config, get_ui_config, get_device_config, get_demo_config, get_paths_config

# ============================================================================
# PATH CONFIGURATION
# ============================================================================

class Paths:
    """File and directory path configuration"""
    
    # Base project directory (auto-detected relative to UI folder)
    PROJECT_ROOT = Path(__file__).parent.parent.parent
    
    # Device listener algorithms directory
    DEVICE_LISTENER_DIR = PROJECT_ROOT / "device_listener"
    
    # Data output directories
    IMU_POSITIONS_DIR = PROJECT_ROOT / "IMU_positions_exp"
    OFFLINE_RESULTS_DIR = PROJECT_ROOT / "offline_results"
    RAW_DATA_DIR = PROJECT_ROOT / "raw_data"
    
    # UI component directories
    UI_DIR = PROJECT_ROOT / "UI"
    TEMPLATES_DIR = UI_DIR / "templates"
    COMPONENTS_DIR = UI_DIR / "components"
    CONFIG_DIR = UI_DIR / "config"
    
    # Create directories if they don't exist
    @classmethod
    def ensure_directories(cls):
        """Create necessary directories if they don't exist"""
        directories = [
            cls.IMU_POSITIONS_DIR,
            cls.OFFLINE_RESULTS_DIR,
            cls.RAW_DATA_DIR
        ]
        for directory in directories:
            directory.mkdir(exist_ok=True)

# ============================================================================
# ALGORITHM CONFIGURATION
# ============================================================================

class Algorithms:
    """Algorithm configuration and selection"""
    
    # Available algorithms in device_listener/
    AVAILABLE_ALGORITHMS = {
        "real_time": {
            "module_name": "real_time",
            "display_name": "Real Time",
            "description": "Original algorithm with single threshold (9.0 m/s²)",
            "file_path": "real_time.py",
            "default_queues": {
                "queue40": 40,
                "main_queue": 2000,
                "position_queue": 400
            }
        },
        "real_time_new_alg": {
            "module_name": "real_time_new_alg", 
            "display_name": "Real Time New Algorithm",
            "description": "Enhanced algorithm with dual thresholds (6.25/1.0 m/s²)",
            "file_path": "real_time_new_alg.py",
            "default_queues": {
                "rest_queue": 120,
                "main_queue": 2000,
                "position_queue": 400
            }
        },
        "real_time_v2": {
            "module_name": "real_time_v2",
            "display_name": "Real Time V2",
            "description": "Algorithm variant v2 with experimental features",
            "file_path": "real_time_v2.py",
            "default_queues": {
                "main_queue": 2000,
                "position_queue": 400
            }
        },
        "real_time_v3": {
            "module_name": "real_time_v3",
            "display_name": "Real Time V3", 
            "description": "Algorithm variant v3 combining v2 and new_alg features",
            "file_path": "real_time_v3.py",
            "default_queues": {
                "rest_queue": 120,
                "main_queue": 2000,
                "position_queue": 400
            }
        },
        "demo_csv_playback": {
            "module_name": "demo_csv_playback",
            "display_name": "🎬 Demo CSV Playback",
            "description": "Simple CSV trajectory playback - no device required",
            "file_path": None,  # No module file needed
            "default_queues": {}
        }
    }


    # Default algorithm to start with (can be overridden by config.json)
    DEFAULT_ALGORITHM = get_config_value("algorithms.default", "demo_csv_playback")
    
    # Maximum data points to keep in memory for live plotting
    # Set to None for unlimited, or high value for large datasets
    MAX_LIVE_DATA_POINTS = get_config_value("algorithms.max_live_data_points", None)
    
    # CSV file naming pattern (can be overridden by config.json)
    CSV_FILENAME_PATTERN = get_config_value("data.csv.filename_pattern", "{algorithm}_IMU_positions_{timestamp}.csv")
    CSV_TIMESTAMP_FORMAT = get_config_value("data.csv.timestamp_format", "%d_%m_%Y-%H_%M_%S")
    
    # CSV column headers (can be overridden by config.json)
    CSV_HEADERS = get_config_value("data.csv.headers", ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])

# ============================================================================
# DEMO MODE CONFIGURATION
# ============================================================================

class DemoMode:
    """Demo mode configuration for simulating live trajectory without device"""
    
    # Enable/disable demo mode functionality (can be overridden by config.json)
    ENABLED = get_config_value("demo_mode.enabled", True)
    
    # Path to demo CSV file (can be overridden by config.json)
    _csv_path = get_config_value("demo_mode.csv_path", "demo_data/2025-08-05_13-34-11_RealTimeV2_positions.csv")
    DEMO_CSV_PATH = Path(_csv_path) if _csv_path else Paths.PROJECT_ROOT / "demo_data" / "2025-08-05_13-34-11_RealTimeV2_positions.csv"
    
    # Demo playback settings (can be overridden by config.json)
    PLAYBACK_SPEED_MULTIPLIER = get_config_value("demo_mode.playback_speed", 1.0)
    LOOP_TRAJECTORY = get_config_value("demo_mode.loop_trajectory", True)
    START_PAUSED = get_config_value("demo_mode.start_paused", False)
    
    # Time settings for simulation (can be overridden by config.json)
    UPDATE_INTERVAL_MS = get_config_value("demo_mode.update_interval_ms", 100)
    TIME_COLUMN = 'Time from start[s]'  # Column name for time data
    
    # Demo data validation
    REQUIRED_COLUMNS = ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]']
    MAX_DEMO_FILE_SIZE_MB = 50       # Maximum allowed demo file size
    
    # Demo UI indicators
    DEMO_STATUS_PREFIX = "🎬 DEMO:"
    DEMO_ALGORITHM_SUFFIX = " (Demo)"

# ============================================================================
# UI CONFIGURATION
# ============================================================================

class UI:
    """User interface configuration"""
    
    # Application settings
    APP_TITLE = "Air Navigator Control"
    DEBUG_MODE = get_config_value("ui.server.debug_mode", False)
    
    # Server configuration (can be overridden by config.json)
    HOST = get_config_value("ui.server.host", "127.0.0.1")
    PORT = get_config_value("ui.server.port", 8055)
    
    # Update intervals (milliseconds) (can be overridden by config.json)
    TIMER_INTERVAL = get_config_value("ui.intervals.timer_interval", 1000)
    STARTUP_CHECK_INTERVAL = get_config_value("ui.intervals.startup_check_interval", 100)
    INIT_TRIGGER_INTERVAL = get_config_value("ui.intervals.init_trigger_interval", 500)
    
    # Plot configuration (can be overridden by config.json)
    PLOT_HEIGHT = get_config_value("ui.plot.height", "80vh")
    PLOT_PADDING = get_config_value("ui.plot.padding", "2vh")
    
    # Default plot mode ("2d" or "3d") (can be overridden by config.json)
    DEFAULT_PLOT_MODE = get_config_value("ui.plot.default_mode", "2d")
    
    # Show direction arrows by default (can be overridden by config.json)
    DEFAULT_SHOW_ARROWS = get_config_value("ui.plot.default_show_arrows", True)
    
    # Auto-follow navigation settings (can be overridden by config.json)
    AUTO_FOLLOW_ENABLED = get_config_value("ui.navigation.auto_follow_enabled", True)
    FOLLOW_WINDOW_SIZE = get_config_value("ui.navigation.follow_window_size", 40.0)
    TRAIL_POINTS_COUNT = get_config_value("ui.navigation.trail_points_count", 150)
    TRAIL_PADDING = get_config_value("ui.navigation.trail_padding", 3.0)
    
    # Arrow configuration settings (can be overridden by config.json)
    ARROW_ADAPTIVE = get_config_value("ui.arrow.adaptive", True)
    ARROW_SCALE_FACTOR = get_config_value("ui.arrow.scale_factor", 0.08)
    ARROW_MIN_SIZE = get_config_value("ui.arrow.min_size", 0.5)
    ARROW_MAX_SIZE = get_config_value("ui.arrow.max_size", 10.0)
    ARROW_HEAD_SIZE = get_config_value("ui.arrow.head_size", 25.0)
    ARROW_WIDTH = get_config_value("ui.arrow.width", 1)
    
    # Color scheme (can be overridden by config.json)
    COLORS = {
        'primary': get_config_value("ui.colors.primary", '#28a745'),
        'secondary': get_config_value("ui.colors.secondary", '#007bff'), 
        'warning': get_config_value("ui.colors.warning", '#ffc107'),
        'danger': get_config_value("ui.colors.danger", '#dc3545'),
        'muted': get_config_value("ui.colors.muted", '#6c757d'),
        'success': get_config_value("ui.colors.success", '#28a745')
    }
    
    # External stylesheets
    EXTERNAL_STYLESHEETS = [
        "https://stackpath.bootstrapcdn.com/bootstrap/4.5.2/css/bootstrap.min.css"
    ]

# ============================================================================
# DEVICE CONFIGURATION  
# ============================================================================

class Device:
    """X-IMU3 device connection configuration"""
    
    # Connection preferences (can be overridden by config.json)
    CONNECTION_PRIORITY = get_config_value("device.connection.priority", ["USB", "BLUETOOTH"])
    
    # Connection timeout settings (can be overridden by config.json)
    CONNECTION_TIMEOUT = get_config_value("device.connection.timeout", 10.0)
    SCAN_TIMEOUT = get_config_value("device.connection.scan_timeout", 5.0)
    
    # Device search settings (can be overridden by config.json)
    AUTO_CONNECT = get_config_value("device.connection.auto_connect", True)
    PREFER_FIRST_FOUND = get_config_value("device.connection.prefer_first_found", True)
    
    # Sample rates (can be overridden by config.json)
    INERTIAL_SAMPLE_RATE = get_config_value("device.sample_rates.inertial", 400)
    QUATERNION_SAMPLE_RATE = get_config_value("device.sample_rates.quaternion", 50)
    
    # IMU processing settings (can be overridden by config.json)
    GRAVITY_CONSTANT = get_config_value("device.processing.gravity_constant", 9.80665)

# ============================================================================
# DATA PROCESSING CONFIGURATION
# ============================================================================

class DataProcessing:
    """Data processing and analysis configuration"""
    
    # File discovery patterns
    CSV_FILE_PATTERNS = [
        "*_IMU_positions_*.csv",
        "IMU_positions_*.csv"
    ]
    
    # Data loading settings
    MAX_FILE_SIZE_MB = 100  # Maximum CSV file size to load
    DATA_CHUNK_SIZE = 1000  # Rows to process at once
    
    # Historical data settings
    KEEP_RECENT_SESSIONS = 10  # Number of recent sessions to show
    AUTO_LOAD_LAST_SESSION = True
    
    # Performance settings
    UPDATE_BATCH_SIZE = 100  # Data points to update at once
    MEMORY_LIMIT_POINTS = 10000  # Maximum points in memory

# ============================================================================
# COMPASS CONFIGURATION
# ============================================================================

class Compass:
    """Compass widget configuration"""
    
    # Compass display settings
    SIZE = 200  # Pixels
    SHOW_DEGREES = True
    SHOW_CARDINAL_DIRECTIONS = True
    
    # Calibration settings
    ENABLE_NORTH_CALIBRATION = True
    CALIBRATION_SAMPLES = 50
    
    # Visual settings
    NEEDLE_COLOR = "#dc3545"  # Red
    BACKGROUND_COLOR = "#f8f9fa"  # Light gray
    TICK_COLOR = "#6c757d"  # Muted gray

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

class Logging:
    """Logging and debug configuration"""
    
    # Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
    LOG_LEVEL = "INFO"              # Default log level
    LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    
    # File logging (optional)
    ENABLE_FILE_LOGGING = False     # Set to True to enable log files
    LOG_FILE_PATH = "logs/air_navigator.log"
    MAX_LOG_SIZE_MB = 10           # Maximum log file size in MB
    LOG_BACKUP_COUNT = 5           # Number of backup log files to keep
    
    # Console logging
    ENABLE_CONSOLE_LOGGING = True   # Always show logs in console
    
    # Arrow debugging (can be disabled after development)
    DEBUG_ARROW_SIZING = False      # Set to True to see arrow size calculations
    
    # Console output levels
    VERBOSE_LOGGING = False
    SHOW_ALGORITHM_STATUS = True
    SHOW_CONNECTION_STATUS = True
    SHOW_DATA_UPDATES = False
    
    # Dash/Flask logging control
    DISABLE_DASH_LOGS = True           # Disable Dash HTTP request logs
    DISABLE_WERKZEUG_LOGS = True       # Disable Flask server logs
    
    # Log file settings (optional)
    ENABLE_FILE_LOGGING = False
    LOG_FILE_PATH = Paths.PROJECT_ROOT / "logs" / "ui.log"
    MAX_LOG_SIZE_MB = 10

# ============================================================================
# ADVANCED CONFIGURATION
# ============================================================================

class Advanced:
    """Advanced and experimental settings"""
    
    # Performance optimizations
    ENABLE_DATA_CACHING = True
    CACHE_SIZE_LIMIT = 1000  # Number of data frames to cache
    
    # Experimental features
    ENABLE_MULTI_ALGORITHM = False  # Run multiple algorithms simultaneously
    ENABLE_ALGORITHM_COMPARISON = True  # Show comparison features
    
    # Signal handling
    GRACEFUL_SHUTDOWN_TIMEOUT = 5.0  # Seconds to wait for cleanup
    
    # Development features
    ENABLE_DEBUG_PANEL = False
    SHOW_PERFORMANCE_METRICS = False

# ============================================================================
# CONFIGURATION VALIDATION AND UTILITIES
# ============================================================================

class ConfigValidator:
    """Configuration validation and utilities"""
    
    @staticmethod
    def validate_paths():
        """Validate that all required paths exist or can be created"""
        try:
            Paths.ensure_directories()
            return True
        except Exception as e:
            print(f"Path validation failed: {e}")
            return False
    
    @staticmethod
    def validate_algorithms():
        """Validate that all configured algorithms exist"""
        missing_algorithms = []
        for algo_name, config in Algorithms.AVAILABLE_ALGORITHMS.items():
            algo_path = Paths.DEVICE_LISTENER_DIR / config["file_path"]
            if not algo_path.exists():
                missing_algorithms.append(f"{algo_name}: {algo_path}")
        
        if missing_algorithms:
            print("Warning: Missing algorithm files:")
            for missing in missing_algorithms:
                print(f"  - {missing}")
            return False
        return True
    
    @staticmethod
    def validate_config():
        """Validate entire configuration"""
        print("Validating Air Navigator UI configuration...")
        
        path_valid = ConfigValidator.validate_paths()
        algo_valid = ConfigValidator.validate_algorithms()
        
        if path_valid and algo_valid:
            print("✅ Configuration validation successful")
            return True
        else:
            print("❌ Configuration validation failed")
            return False

# ============================================================================
# CONFIG EXPORT (for easy importing)
# ============================================================================

# Create singleton instances for easy importing
paths = Paths()
algorithms = Algorithms()
demo_mode = DemoMode()
ui = UI()
device = Device()
data_processing = DataProcessing()
compass = Compass()
logging = Logging()
advanced = Advanced()
validator = ConfigValidator()

# ============================================================================
# MAP PREVIEW CONFIGURATION
# ============================================================================

class MapPreview:
    """Map preview configuration for the UI panel"""
    
    # Map file path (can be overridden by config.json)
    _map_path = get_config_value("map.image_path", "demo_data/Cinema_City_Glilot_Parking_Lot.tif")
    MAP_IMAGE_PATH = pathlib.Path(_map_path)
    
    # Reference points on the map (can be overridden by config.json)
    MAP_POINT_A = get_config_value("map.reference_points.point_a", {
        'x': 670261.6,
        'y': 3558248.8,
        'label': 'Point A'
    })
    
    MAP_POINT_B = get_config_value("map.reference_points.point_b", {
        'x': 670245.6,
        'y': 3558261.8,
        'label': 'Point B'
    })
    
    # Map display settings (can be overridden by config.json)
    MAP_PREVIEW_WIDTH = get_config_value("map.preview.width", 200)
    MAP_PREVIEW_HEIGHT = get_config_value("map.preview.height", 150)
    POINT_MARKER_SIZE = get_config_value("map.preview.point_marker_size", 8)
    TRAJECTORY_COLOR = get_config_value("map.colors.trajectory", "#007bff")
    POINT_A_COLOR = get_config_value("map.colors.point_a", "#28a745")
    POINT_B_COLOR = get_config_value("map.colors.point_b", "#dc3545")

# Singleton instance
map_preview = MapPreview()

# Quick configuration access
CONFIG = {
    'paths': paths,
    'algorithms': algorithms,
    'ui': ui,
    'device': device,
    'data_processing': data_processing,
    'compass': compass,
    'logging': logging,
    'advanced': advanced,
    'validator': validator,
    'map_preview': map_preview
}

# ============================================================================
# CONFIGURATION FUNCTIONS
# ============================================================================

def get_algorithm_config(algorithm_name: str) -> Dict[str, Any]:
    """Get configuration for a specific algorithm"""
    return algorithms.AVAILABLE_ALGORITHMS.get(algorithm_name, {})

def get_available_algorithm_names() -> List[str]:
    """Get list of available algorithm names"""
    return list(algorithms.AVAILABLE_ALGORITHMS.keys())

def get_algorithm_display_options() -> List[Dict[str, str]]:
    """Get algorithm options formatted for UI dropdown"""
    options = []
    for algo_name, config in algorithms.AVAILABLE_ALGORITHMS.items():
        options.append({
            "label": config["display_name"],
            "value": algo_name
        })
    return options

def get_csv_output_path(algorithm_name: str) -> Path:
    """Get the output CSV path for an algorithm"""
    from datetime import datetime
    timestamp = datetime.now().strftime(algorithms.CSV_TIMESTAMP_FORMAT)
    filename = algorithms.CSV_FILENAME_PATTERN.format(
        algorithm=algorithm_name,
        timestamp=timestamp
    )
    return paths.IMU_POSITIONS_DIR / filename

def validate_and_setup():
    """Validate configuration and setup required directories"""
    return validator.validate_config()

# ============================================================================
# INITIALIZATION
# ============================================================================

# Auto-validate configuration on import (can be disabled)
AUTO_VALIDATE_ON_IMPORT = True

if AUTO_VALIDATE_ON_IMPORT:
    # Run basic validation when config is imported
    try:
        Paths.ensure_directories()
        print(f"📁 Air Navigator UI config loaded - Default algorithm: {algorithms.DEFAULT_ALGORITHM}")
    except Exception as e:
        print(f"⚠️  Config initialization warning: {e}")
