#!/usr/bin/env python3
"""
Executable wrapper for IMU Visualizer
"""

import sys
import os
import subprocess
import shutil

# Fix the subprocess issue in executable mode
original_popen = subprocess.Popen

def fixed_popen(*args, **kwargs):
    """Fixed Popen that uses system Python instead of the exe"""
    if args and len(args[0]) > 0:
        first_arg = args[0][0]
        # If first argument is our exe, replace with system Python
        if first_arg.endswith('.exe') and 'IMU_Visualizer' in first_arg:
            # Find system Python
            python_exe = shutil.which('python') or shutil.which('python3') or shutil.which('py')
            if python_exe:
                print(f"[WRAPPER] Redirecting to Python: {python_exe}")
                new_args = list(args)
                new_args[0][0] = python_exe
                args = tuple(new_args)
    
    return original_popen(*args, **kwargs)

# Monkey patch subprocess.Popen
subprocess.Popen = fixed_popen

# Now import and run the original visualizer
if __name__ == "__main__":
    # Add the bundled directory to Python path
    if getattr(sys, 'frozen', False):
        bundled_dir = os.path.join(sys._MEIPASS, 'UI')
        sys.path.insert(0, bundled_dir)
    
    # Import and run the original visualizer
    try:
        from imu_visualizer import app
        app.run_server(debug=False, host='127.0.0.1', port=8050)
    except ImportError:
        # Fallback: run as subprocess
        import pathlib
        if getattr(sys, 'frozen', False):
            viz_script = os.path.join(sys._MEIPASS, 'UI', 'imu_visualizer.py')
        else:
            viz_script = str(pathlib.Path(__file__).parent / 'UI' / 'imu_visualizer.py')
        
        python_exe = shutil.which('python') or shutil.which('python3') or sys.executable
        subprocess.run([python_exe, viz_script])
