"""
Demo Algorithm for Air Navigator
===============================

This algorithm simulates live trajectory data by reading from a CSV file
and playing it back in real-time. No physical IMU device is required.

Usage:
    Configure demo settings in UI/config/config.py DemoMode class
    The demo CSV should have columns: Time from start[s], X[m], Y[m], Z[m]
"""

import time
import numpy
import pandas as pd
from collections import deque
from datetime import datetime
import signal, sys, threading
import os
from pathlib import Path

# Active demo state
demo_active = False
demo_thread = None
demo_paused = False

# Global variable for offline processing output path override
OFFLINE_OUTPUT_PATH = None

# Thread-safe flag for pause/resume control
pause_event = threading.Event()
pause_event.set()  # start in RUNNING state

DEBUG = False  # master switch for verbose logging

# Algorithm compatibility variables (required by algorithm manager)
sample_rate = 400
OUTPUT_FREQ_HZ = 5  # position output frequency
DECIMATE_STEP = int(sample_rate / OUTPUT_FREQ_HZ)
G = 9.80665  # gravity [m/s^2]

# Demo-specific configuration (will be set by config)
DEMO_CSV_PATH = None
PLAYBACK_SPEED = 1.0
LOOP_TRAJECTORY = True
UPDATE_INTERVAL_MS = 100

# Global queues (same as real algorithms)
position_queue = deque(maxlen=400)
main_queue = deque(maxlen=2000)
csv_filename = None
file_path = None

# Algorithm state variables (required by algorithm manager)
first_msg_flag = True
prev_time = 0.0
is_moving_flag = False
counter = 0
prev_position = numpy.zeros(3)
offset = None  # Will be set by algorithm manager
ahrs = None    # Will be set by algorithm manager

# Demo data
demo_data = None
demo_index = 0
demo_start_time = None
demo_last_update = None

# ---------------------------------------------------------------------------
# Signal handlers (Ctrl-C to stop, Ctrl-Break / SIGUSR1 to pause/resume)
# ---------------------------------------------------------------------------

def _handle_sigint(signum, frame):
    print("\n[🎬 Demo] Stopping demo mode...")
    stop_demo()
    sys.exit(0)

def _handle_break(signum, frame):
    global demo_paused
    if demo_paused:
        demo_paused = False
        print("[🎬 Demo] Resumed")
    else:
        demo_paused = True
        print("[🎬 Demo] Paused")

# Install signal handlers
signal.signal(signal.SIGINT, _handle_sigint)
try:
    signal.signal(signal.SIGBREAK, _handle_break)  # Windows
except AttributeError:
    signal.signal(signal.SIGUSR1, _handle_break)  # Unix/Linux/macOS

# ---------------------------------------------------------------------------
# Demo CSV file validation and loading
# ---------------------------------------------------------------------------

def validate_demo_csv(csv_path):
    """Validate that the demo CSV file has the required format"""
    try:
        # Check if file exists
        if not os.path.exists(csv_path):
            print(f"[🎬 Demo] ERROR: Demo CSV file not found: {csv_path}")
            return False
            
        # Check file size
        file_size = os.path.getsize(csv_path) / (1024 * 1024)  # MB
        if file_size > 50:  # 50MB limit from config
            print(f"[🎬 Demo] ERROR: Demo CSV file too large: {file_size:.1f}MB (max 50MB)")
            return False
            
        # Load and validate CSV structure
        df = pd.read_csv(csv_path)
        required_columns = ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]']
        
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            print(f"[🎬 Demo] ERROR: Missing required columns: {missing_columns}")
            print(f"[🎬 Demo] Available columns: {list(df.columns)}")
            return False
            
        # Check for reasonable data
        if len(df) < 2:
            print(f"[🎬 Demo] ERROR: Demo CSV must have at least 2 data points")
            return False
            
        # Check time column is monotonic
        time_col = df['Time from start[s]']
        if not time_col.is_monotonic_increasing:
            print(f"[🎬 Demo] WARNING: Time column is not strictly increasing - demo may behave unexpectedly")
            
        print(f"[🎬 Demo] ✅ CSV validated: {len(df)} data points, duration: {time_col.iloc[-1]:.1f}s")
        return True
        
    except Exception as e:
        print(f"[🎬 Demo] ERROR: Failed to validate CSV: {e}")
        return False

def load_demo_data(csv_path):
    """Load demo trajectory data from CSV"""
    global demo_data
    
    try:
        demo_data = pd.read_csv(csv_path)
        print(f"[🎬 Demo] Loaded {len(demo_data)} trajectory points from {csv_path}")
        return True
    except Exception as e:
        print(f"[🎬 Demo] ERROR: Failed to load demo data: {e}")
        return False

# ---------------------------------------------------------------------------
# Demo playback simulation
# ---------------------------------------------------------------------------

def demo_playback_thread():
    """Main demo playback thread that simulates live trajectory data"""
    global demo_data, demo_index, demo_start_time, demo_last_update, demo_active
    global position_queue, PLAYBACK_SPEED, LOOP_TRAJECTORY, UPDATE_INTERVAL_MS
    
    print(f"[🎬 Demo] Starting trajectory playback...")
    print(f"[🎬 Demo] Speed: {PLAYBACK_SPEED}x, Loop: {LOOP_TRAJECTORY}, Update interval: {UPDATE_INTERVAL_MS}ms")
    
    demo_start_time = time.time()
    demo_last_update = demo_start_time
    demo_index = 0
    
    # Get the first timestamp to use as offset (normalize to start from 0)
    time_column = demo_data['Time from start[s]']
    first_timestamp = time_column.iloc[0]
    print(f"[🎬 Demo] Trajectory starts at {first_timestamp:.2f}s, normalizing to 0")
    
    while demo_active:
        try:
            # Handle pause
            if demo_paused:
                time.sleep(0.1)
                demo_start_time += 0.1  # Adjust start time to account for pause
                continue
                
            current_time = time.time()
            
            # Calculate elapsed time since demo started (adjusted for speed)
            elapsed_real_time = (current_time - demo_start_time) * PLAYBACK_SPEED
            
            # Convert elapsed real time to trajectory time (add the offset)
            target_trajectory_time = elapsed_real_time + first_timestamp
            
            # Find index of current position in trajectory
            while (demo_index < len(demo_data) - 1 and 
                   time_column.iloc[demo_index] <= target_trajectory_time):
                demo_index += 1
            
            # Check if we've reached the end of trajectory
            if demo_index >= len(demo_data) - 1:
                if LOOP_TRAJECTORY:
                    print(f"[🎬 Demo] 🔄 Looping trajectory (completed in {elapsed_real_time:.1f}s)")
                    demo_index = 0
                    demo_start_time = current_time
                    elapsed_real_time = 0
                else:
                    print(f"[🎬 Demo] ✅ Trajectory complete ({elapsed_real_time:.1f}s)")
                    break
            
            # Get current position data
            if demo_index < len(demo_data):
                row = demo_data.iloc[demo_index]
                
                # Create position data in the same format as real algorithms
                # Use elapsed_real_time (starting from 0) instead of original timestamp
                position_data = numpy.array([
                    elapsed_real_time,  # Time from start (normalized to 0)
                    row['X[m]'],        # X position
                    row['Y[m]'],        # Y position  
                    row['Z[m]']         # Z position
                ])
                
                # Add to position queue (same as real algorithms)
                position_queue.append(position_data)
                
                # Write PROGRESSIVELY to CSV file - build up trajectory over time
                if file_path:
                    try:
                        # For demo mode, we build up the CSV progressively
                        # So the UI sees the trajectory growing over time
                        append_to_csv(file_path, [position_data])
                    except Exception as e:
                        if DEBUG:
                            print(f"[🎬 Demo] Error writing to CSV: {e}")
                
                if DEBUG:
                    print(f"[🎬 Demo] t={elapsed_real_time:.2f}s, pos=({row['X[m]']:.2f}, {row['Y[m]']:.2f}, {row['Z[m]']:.2f})")
            
            # Sleep until next update
            sleep_time = UPDATE_INTERVAL_MS / 1000.0
            time.sleep(sleep_time)
            
        except Exception as e:
            print(f"[🎬 Demo] ERROR in playback thread: {e}")
            break
    
    print(f"[🎬 Demo] Playback thread stopped")

def start_demo(csv_path, playback_speed=1.0, loop=True, update_interval=100):
    """Start demo mode with specified settings"""
    global demo_active, demo_thread, DEMO_CSV_PATH, PLAYBACK_SPEED, LOOP_TRAJECTORY, UPDATE_INTERVAL_MS
    
    # Set demo configuration
    DEMO_CSV_PATH = csv_path
    PLAYBACK_SPEED = playback_speed
    LOOP_TRAJECTORY = loop
    UPDATE_INTERVAL_MS = update_interval
    
    # Validate and load demo data
    if not validate_demo_csv(csv_path):
        return False
        
    if not load_demo_data(csv_path):
        return False
    
    # Start demo thread
    demo_active = True
    demo_thread = threading.Thread(target=demo_playback_thread, daemon=True)
    demo_thread.start()
    
    print(f"[🎬 Demo] Demo mode started successfully")
    return True

def stop_demo():
    """Stop demo mode"""
    global demo_active, demo_thread
    
    if demo_active:
        demo_active = False
        if demo_thread and demo_thread.is_alive():
            demo_thread.join(timeout=1.0)
        print(f"[🎬 Demo] Demo mode stopped")

def is_demo_running():
    """Check if demo is currently running"""
    return demo_active and demo_thread and demo_thread.is_alive()

# ---------------------------------------------------------------------------
# CSV output functions (same interface as real algorithms)
# ---------------------------------------------------------------------------

def write_headline_to_csv(filepath, headers):
    """Write CSV header to file (required by algorithm manager)"""
    try:
        with open(filepath, 'w') as f:
            f.write(','.join(headers) + '\n')
    except Exception as e:
        print(f"[🎬 Demo] Error writing CSV header: {e}")

def append_to_csv(filepath, data):
    """Append position data to CSV file (same as real algorithms)"""
    # Create header if file doesn't exist
    if not os.path.exists(filepath):
        with open(filepath, 'w') as f:
            f.write("Time from start[s],X[m],Y[m],Z[m]\n")
    
    # Append data
    with open(filepath, 'a') as f:
        for row in data:
            f.write(f"{row[0]:.6f},{row[1]:.6f},{row[2]:.6f},{row[3]:.6f}\n")

def quaternion_callback(message=None):
    """Callback function that saves position data to CSV (same interface as real algorithms)"""
    global position_queue, file_path
    
    if position_queue and file_path:
        positions_data = numpy.vstack(position_queue)
        append_to_csv(file_path, positions_data)
        position_queue.clear()

# ---------------------------------------------------------------------------
# Main entry point (same interface as real algorithms)
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    # Initialize queues and variables (same as real algorithms)
    position_queue = deque(maxlen=400)
    main_queue = deque(maxlen=2000)
    
    # Load demo configuration from environment or use defaults
    demo_csv = os.environ.get('DEMO_CSV_PATH', '../raw_data/demo_trajectory.csv')
    playback_speed = float(os.environ.get('DEMO_PLAYBACK_SPEED', '1.0'))
    loop_mode = os.environ.get('DEMO_LOOP', 'true').lower() == 'true'
    update_interval = int(os.environ.get('DEMO_UPDATE_MS', '100'))
    
    print(f"[🎬 Demo] Starting demo algorithm...")
    print(f"[🎬 Demo] CSV: {demo_csv}")
    print(f"[🎬 Demo] Speed: {playback_speed}x")
    print(f"[🎬 Demo] Loop: {loop_mode}")
    
    # Start demo mode
    if start_demo(demo_csv, playback_speed, loop_mode, update_interval):
        print(f"[🎬 Demo] Demo running. Press Ctrl+C to stop.")
        
        try:
            while is_demo_running():
                time.sleep(1.0)
        except KeyboardInterrupt:
            pass
    else:
        print(f"[🎬 Demo] Failed to start demo mode")
        sys.exit(1)
