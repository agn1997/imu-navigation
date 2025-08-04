#!/usr/bin/env python3
"""
Quick Build Script - Minimal approach to avoid string issues

This creates a simple PyInstaller build with minimal modifications.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def install_pyinstaller():
    """Install PyInstaller if not present"""
    try:
        import PyInstaller  # type: ignore
        return True
    except ImportError:
        print("Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"])
        return True

def create_simple_wrapper():
    """Create a minimal wrapper that just fixes the subprocess issue"""
    wrapper_content = '''#!/usr/bin/env python3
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
            # Find system Python (Windows-optimized order)
            python_candidates = [
                shutil.which('py'),      # Windows Python Launcher (best)
                shutil.which('python'),  # Standard Python
                shutil.which('python3'), # Alternative name
            ]
            
            # Add common Windows Python paths as fallback
            if os.name == 'nt':
                import glob
                common_paths = [
                    'C:/Python*/python.exe',
                    'C:/Program Files/Python*/python.exe',
                    f'C:/Users/{os.getenv("USERNAME", "")}/AppData/Local/Programs/Python/Python*/python.exe'
                ]
                for pattern in common_paths:
                    python_candidates.extend(glob.glob(pattern))
            
            python_exe = None
            for candidate in python_candidates:
                if candidate and os.path.exists(candidate):
                    python_exe = candidate
                    break
            
            if python_exe:
                print(f"[WRAPPER] Redirecting to Python: {python_exe}")
                new_args = list(args)
                new_args[0][0] = python_exe
                args = tuple(new_args)
            else:
                print("[WRAPPER] WARNING: No Python found! Process may fail.")
    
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
'''
    
    with open("wrapper_main.py", "w") as f:
        f.write(wrapper_content)
    
    print("✅ Created wrapper_main.py")

def build_quick_exe():
    """Build with minimal changes"""
    print("🏗️ Building quick executable...")
    
    data_separator = ";" if os.name == "nt" else ":"
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--console", 
        "--name", "IMU_Visualizer_Quick",
        "--add-data", f"UI{data_separator}UI",
        "--add-data", f"device_listener{data_separator}device_listener", 
        "--add-data", f"utils{data_separator}utils",
        "--hidden-import", "dash",
        "--hidden-import", "plotly",
        "--hidden-import", "pandas",
        "--hidden-import", "numpy", 
        "--hidden-import", "ximu3",
        "--hidden-import", "imufusion",
        "--hidden-import", "asyncio",
        "--hidden-import", "asyncio.windows_events",
        "--hidden-import", "asyncio.windows_utils",
        "--hidden-import", "asyncio.selector_events",
        "--hidden-import", "asyncio.proactor_events",
        "--distpath", "dist_quick",
        "--clean",
        "wrapper_main.py"
    ]
    
    print(f"Running PyInstaller...")
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        print("✅ Build successful!")
        
        # Create distribution
        dist_folder = Path("IMU_Visualizer_Quick")
        if dist_folder.exists():
            shutil.rmtree(dist_folder)
        dist_folder.mkdir()
        
        # Copy executable
        if os.name == "nt":
            exe_source = Path("dist_quick/IMU_Visualizer_Quick.exe")
            exe_dest = dist_folder / "IMU_Visualizer_Quick.exe"
        else:
            exe_source = Path("dist_quick/IMU_Visualizer_Quick")
            exe_dest = dist_folder / "IMU_Visualizer_Quick"
        
        shutil.copy2(exe_source, exe_dest)
        
        # Create launcher
        if os.name == "nt":
            launcher = '''@echo off
echo Starting IMU Visualizer (Quick Build)...
echo.
echo Make sure Python is installed on this system.
echo.
"%~dp0IMU_Visualizer_Quick.exe"
pause
'''
            with open(dist_folder / "Start_Quick_Visualizer.bat", "w") as f:
                f.write(launcher)
        
        print(f"✅ Quick build ready: {dist_folder}/")
        return True
    else:
        print("❌ Build failed!")
        return False

def main():
    """Main build process"""
    print("🚀 Quick IMU Visualizer Builder")
    print("=" * 35)
    print("This creates a simple build with monkey-patched subprocess.")
    print()
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ Run from project root")
        return False
    
    if not install_pyinstaller():
        return False
    
    create_simple_wrapper()
    
    if not build_quick_exe():
        return False
    
    print("\n🎉 SUCCESS!")
    print("This version uses monkey-patching to fix the subprocess issue.")
    print("It requires Python to be installed on the target system.")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)