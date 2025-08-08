"""
Air Navigator UI Configuration
=============================

Central configuration file for all UI parameters, paths, and system settings.
Modify these values to customize the behavior of the Air Navigator UI system.
"""

import os
from pathlib import Path
import pathlib
from typing import Dict, List, Any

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


    # Default algorithm to start with
    DEFAULT_ALGORITHM = "demo_csv_playback"
    
    # Maximum data points to keep in memory for live plotting
    # Set to None for unlimited, or high value for large datasets
    MAX_LIVE_DATA_POINTS = None  # Unlimited - can handle 10K+ points
    
    # CSV file naming pattern
    CSV_FILENAME_PATTERN = "{algorithm}_IMU_positions_{timestamp}.csv"
    CSV_TIMESTAMP_FORMAT = "%d_%m_%Y-%H_%M_%S"
    
    # CSV column headers
    CSV_HEADERS = ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]']

# ============================================================================
# DEMO MODE CONFIGURATION
# ============================================================================

class DemoMode:
    """Demo mode configuration for simulating live trajectory without device"""
    
    # Enable/disable demo mode functionality
    ENABLED = True
    
    # Path to demo CSV file (relative to project root or absolute)
    DEMO_CSV_PATH = Paths.PROJECT_ROOT / "demo_data" / "2025-08-05_13-34-11_RealTimeV2_positions.csv"
    
    # Demo playback settings
    PLAYBACK_SPEED_MULTIPLIER = 1.0  # 1.0 = real-time, 2.0 = 2x speed, 0.5 = half speed
    LOOP_TRAJECTORY = True           # Restart from beginning when trajectory ends
    START_PAUSED = False             # Whether to start demo in paused state
    
    # Time settings for simulation
    UPDATE_INTERVAL_MS = 100         # How often to update position (milliseconds)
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
    DEBUG_MODE = False
    
    # Server configuration
    HOST = "127.0.0.1"
    PORT = 8055
    
    # Update intervals (milliseconds)
    TIMER_INTERVAL = 1000          # Main update timer
    STARTUP_CHECK_INTERVAL = 100   # Startup initialization
    INIT_TRIGGER_INTERVAL = 500    # Initial trigger
    
    # Plot configuration
    PLOT_HEIGHT = "80vh"
    PLOT_PADDING = "2vh"
    
    # Default plot mode ("2d" or "3d")
    DEFAULT_PLOT_MODE = "2d"
    
    # Show direction arrows by default
    DEFAULT_SHOW_ARROWS = True
    
    # Auto-follow navigation settings (GPS-style following)
    AUTO_FOLLOW_ENABLED = True          # Enable auto-follow to use FOLLOW_WINDOW_SIZE
    FOLLOW_WINDOW_SIZE = 40.0           # Meters around current position (25m = 50m total view)
    TRAIL_POINTS_COUNT = 150           # More trail points for better visibility at larger scale
    TRAIL_PADDING = 3.0                # Padding around trail (meters)
    
    # Arrow configuration settings - ADAPTIVE SIZING
    ARROW_ADAPTIVE = True               # Enable adaptive arrow sizing based on window size
    ARROW_SCALE_FACTOR = 0.08           # Arrow size as percentage of window radius (12% = good balance!)
    ARROW_MIN_SIZE = 0.5                # Minimum arrow size in meters (for very small windows)
    ARROW_MAX_SIZE = 10.0               # Maximum arrow size in meters (for very large windows)
    ARROW_HEAD_SIZE = 25.0              # Arrow head size (visual scale) - good visibility
    ARROW_WIDTH = 1                     # Arrow line width (pixels) - thin but visible
    
    # Color scheme
    COLORS = {
        'primary': '#28a745',
        'secondary': '#007bff', 
        'warning': '#ffc107',
        'danger': '#dc3545',
        'muted': '#6c757d',
        'success': '#28a745'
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
    
    # Connection preferences (USB first, then Bluetooth)
    CONNECTION_PRIORITY = ["USB", "BLUETOOTH"]
    
    # Connection timeout settings (seconds)
    CONNECTION_TIMEOUT = 10.0
    SCAN_TIMEOUT = 5.0
    
    # Device search settings
    AUTO_CONNECT = True
    PREFER_FIRST_FOUND = True
    
    # Sample rates
    INERTIAL_SAMPLE_RATE = 400  # Hz
    QUATERNION_SAMPLE_RATE = 50  # Hz
    
    # IMU processing settings
    GRAVITY_CONSTANT = 9.80665  # m/s²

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
    
    # Map file path (GeoTIFF satellite image for preview)
    MAP_IMAGE_PATH = pathlib.Path("demo_data/Cinema_City_Glilot_Parking_Lot.tif")
    
    # Reference points on the map (UTM coordinates)
    MAP_POINT_A = {
        'x': 670261.6,
        'y': 3558248.8,
        'label': 'Point A'
    }
    
    MAP_POINT_B = {
        'x': 670242.6, 
        'y': 3558259.8,
        'label': 'Point B'
    }
    
    # Map display settings
    MAP_PREVIEW_WIDTH = 200      # Width in pixels for preview
    MAP_PREVIEW_HEIGHT = 150     # Height in pixels for preview
    POINT_MARKER_SIZE = 8        # Size of reference point markers
    TRAJECTORY_COLOR = "#007bff" # Color for trajectory line
    POINT_A_COLOR = "#28a745"    # Green for Point A
    POINT_B_COLOR = "#dc3545"    # Red for Point B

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
