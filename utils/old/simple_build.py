#!/usr/bin/env python3
"""
Simple Windows Executable Builder for IMU Visualizer

This is a simplified version that creates a single executable with all dependencies.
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
        print(f"✅ PyInstaller {PyInstaller.__version__} found")
        return True
    except ImportError:
        print("📦 Installing PyInstaller...")
        result = subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ PyInstaller installed")
            return True
        else:
            print("❌ Failed to install PyInstaller")
            print(result.stderr)
            return False

def create_exe_compatible_visualizer():
    """Create a version of the visualizer that works in an executable"""
    print("🔧 Creating executable-compatible visualizer...")
    
    # Read original file
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Add exe compatibility code at the top
    exe_imports = '''
import sys
import os

# Handle executable-specific paths
def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def get_python_executable():
    """Get the correct Python executable for subprocess calls"""
    if getattr(sys, 'frozen', False):
        # Running as executable - need to find a Python interpreter
        import shutil
        
        # Try to find python.exe in common locations
        python_paths = [
            shutil.which("python"),
            shutil.which("python3"),
            shutil.which("py"),  # Windows Python Launcher
        ]
        
        # Add some common installation paths for Windows
        if os.name == "nt":
            import glob
            common_paths = [
                "C:/Python/python.exe",
                "C:/Python3/python.exe", 
                "C:/Program Files/Python*/python.exe",
            ]
            # Add user-specific paths
            username = os.getenv("USERNAME", "")
            if username:
                common_paths.append(f"C:/Users/{username}/AppData/Local/Programs/Python/Python*/python.exe")
            
            # Expand glob patterns and convert to proper paths
            for pattern in common_paths:
                if "*" in pattern:
                    matches = glob.glob(pattern.replace("/", os.sep))
                    python_paths.extend(matches)
                else:
                    python_paths.append(pattern.replace("/", os.sep))
        
        for path in python_paths:
            if path and os.path.exists(path):
                print(f"[UI] Found Python interpreter: {path}")
                return path
        
        # If no Python found, we have a problem
        print("[UI] Warning: No Python interpreter found! Algorithms may not work.")
        print("[UI] Please ensure Python is installed and in PATH")
        return sys.executable  # Fall back to the exe (will probably fail)
    else:
        # Development mode - use current Python
        return sys.executable

def get_script_path(script_name):
    """Get path to bundled script or Python file"""
    if getattr(sys, 'frozen', False):
        # Running as executable - look for bundled Python files
        try:
            bundled_script = os.path.join(sys._MEIPASS, "device_listener", f"{script_name}.py")
            if os.path.exists(bundled_script):
                return bundled_script
        except:
            pass
        
        # Fallback: scripts in the same directory
        app_dir = os.path.dirname(sys.executable)
        py_path = os.path.join(app_dir, f"{script_name}.py")
        if os.path.exists(py_path):
            return py_path
    
    # Development mode - use original paths
    return str(LISTENER_DIR / f"{script_name}.py")

def discover_algorithms_exe_compatible():
    """Discover algorithm files in both dev and exe environments"""
    algorithms = []
    
    print(f"[UI] Frozen mode: {getattr(sys, 'frozen', False)}")
    
    if getattr(sys, 'frozen', False):
        # Running as executable - look in bundled files
        try:
            print(f"[UI] Looking for bundled files in: {sys._MEIPASS}")
            bundled_dir = os.path.join(sys._MEIPASS, "device_listener")
            print(f"[UI] Bundled device_listener dir: {bundled_dir}")
            print(f"[UI] Directory exists: {os.path.exists(bundled_dir)}")
            
            if os.path.exists(bundled_dir):
                all_files = os.listdir(bundled_dir)
                print(f"[UI] All files in bundled dir: {all_files}")
                
                # Look for algorithm files
                for filename in all_files:
                    if filename.startswith("real_time") and filename.endswith(".py"):
                        if "broker" not in filename and "opt" not in filename:
                            file_path = pathlib.Path(bundled_dir) / filename
                            algorithms.append(file_path)
                            print(f"[UI] Found bundled algorithm: {filename}")
                
                print(f"[UI] Total algorithms found: {len(algorithms)}")
        except Exception as e:
            print(f"[UI] Error discovering bundled algorithms: {e}")
            import traceback
            traceback.print_exc()
    else:
        # Development mode - use original discovery
        print("[UI] Development mode - using file system discovery")
        algorithms = sorted(LISTENER_DIR.glob("real_time*_shared.py"))
        if not algorithms:
            algorithms = sorted(LISTENER_DIR.glob("real_time*.py"))
            algorithms = [f for f in algorithms if "broker" not in f.name and "opt" not in f.name]
    
    return algorithms

'''
    
    # Insert after the imports
    import_end = content.find('import webbrowser\n') + len('import webbrowser\n')
    content = content[:import_end] + exe_imports + content[import_end:]
    
    # Replace the algorithm discovery code
    old_discovery = '''# Discover shared algorithm files (excluding the data broker)
ALGO_FILES = sorted(LISTENER_DIR.glob("real_time*_shared.py"))  # auto-discover shared versions
print(f"[UI] Found shared algorithm files: {[f.name for f in ALGO_FILES]}")

# Fallback: if no shared files found, look for original files
if not ALGO_FILES:
    print("[UI] No shared files found, looking for original algorithm files...")
    ALGO_FILES = sorted(LISTENER_DIR.glob("real_time*.py"))
    # Filter out the broker file
    ALGO_FILES = [f for f in ALGO_FILES if "broker" not in f.name and "opt" not in f.name]
    print(f"[UI] Found original algorithm files: {[f.name for f in ALGO_FILES]}")'''
    
    new_discovery = '''# Discover algorithm files (exe-compatible)
ALGO_FILES = discover_algorithms_exe_compatible()
print(f"[UI] Found algorithm files: {[f.name for f in ALGO_FILES]}")'''
    
    content = content.replace(old_discovery, new_discovery)
    
    # Also replace broker file discovery
    old_broker_discovery = '''# Add data broker
BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
print(f"[UI] Broker file: {BROKER_FILE} (exists: {BROKER_FILE.exists()})")'''
    
    new_broker_discovery = '''# Add data broker (exe-compatible)
if getattr(sys, 'frozen', False):
    try:
        BROKER_FILE = pathlib.Path(sys._MEIPASS) / "device_listener" / "imu_data_broker.py"
        print(f"[UI] Using bundled broker: {BROKER_FILE}")
    except Exception as e:
        print(f"[UI] Error accessing bundled broker: {e}")
        BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
else:
    BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
print(f"[UI] Broker file: {BROKER_FILE} (exists: {BROKER_FILE.exists()})")'''
    
    content = content.replace(old_broker_discovery, new_broker_discovery)
    
    # Modify spawn_listener function
    old_spawn = '''def spawn_listener(script: pathlib.Path, tag: str) -> subprocess.Popen:
    env = os.environ.copy(); env["LOG_TAG"] = tag
    
    # Warn if using original files (direct IMU connection)
    if "shared" not in script.name:
        print(f"[UI] ⚠️  WARNING: Using original algorithm file {script.name}")
        print("[UI]    This will connect directly to IMU device (no shared data broker)")
        print("[UI]    Only one algorithm can run at a time!")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([sys.executable, str(script)], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([sys.executable, str(script)], env=env, preexec_fn=os.setsid)'''
    
    new_spawn = '''def spawn_listener(script: pathlib.Path, tag: str) -> subprocess.Popen:
    env = os.environ.copy(); env["LOG_TAG"] = tag
    
    # Get the appropriate script path and Python executable
    script_name = script.stem
    
    if getattr(sys, 'frozen', False):
        # In executable, use bundled file directly
        script_path = str(script)
        python_exe = get_python_executable()
    else:
        script_path = get_script_path(script_name)
        python_exe = sys.executable
    
    # Warn if using original files (direct IMU connection)
    if "shared" not in script_name:
        print(f"[UI] ⚠️  WARNING: Using original algorithm file {script_name}")
        print("[UI]    This will connect directly to IMU device (no shared data broker)")
        print("[UI]    Only one algorithm can run at a time!")
    
    print(f"[UI] Starting {script_name} from: {script_path}")
    print(f"[UI] Using Python executable: {python_exe}")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([python_exe, script_path], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([python_exe, script_path], env=env, preexec_fn=os.setsid)'''
    
    content = content.replace(old_spawn, new_spawn)
    
    # Modify spawn_broker function similarly
    old_broker = '''def spawn_broker() -> subprocess.Popen:
    """Start the IMU data broker"""
    env = os.environ.copy()
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([sys.executable, str(BROKER_FILE)], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([sys.executable, str(BROKER_FILE)], env=env, preexec_fn=os.setsid)'''
    
    new_broker = '''def spawn_broker() -> subprocess.Popen:
    """Start the IMU data broker"""
    env = os.environ.copy()
    
    # Get the broker script path and Python executable
    if getattr(sys, 'frozen', False):
        # In executable, use bundled file
        broker_path = str(BROKER_FILE)
        python_exe = get_python_executable()
    else:
        broker_path = get_script_path("imu_data_broker")
        python_exe = sys.executable
    
    print(f"[UI] Starting broker from: {broker_path}")
    print(f"[UI] Using Python executable: {python_exe}")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([python_exe, broker_path], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([python_exe, broker_path], env=env, preexec_fn=os.setsid)'''
    
    content = content.replace(old_broker, new_broker)
    
    # Save the modified version
    with open("UI/imu_visualizer_exe.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Created UI/imu_visualizer_exe.py")

def build_simple_exe():
    """Build a simple all-in-one executable"""
    print("🏗️ Building executable...")
    
    # Determine correct separator for --add-data based on platform
    data_separator = ";" if os.name == "nt" else ":"
    
    # Verify files exist before building
    print("🔍 Verifying files to bundle...")
    device_listener_dir = Path("device_listener")
    if device_listener_dir.exists():
        py_files = list(device_listener_dir.glob("*.py"))
        print(f"   📁 device_listener/ - {len(py_files)} Python files")
        for f in py_files:
            print(f"      - {f.name}")
    else:
        print("   ❌ device_listener/ directory not found!")
        return False
    
    # PyInstaller command with verbose output
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",  # Single executable
        "--console",  # Keep console window
        "--name", "IMU_Visualizer",
        "--add-data", f"device_listener{data_separator}device_listener",
        "--add-data", f"utils{data_separator}utils", 
        "--hidden-import", "dash",
        "--hidden-import", "plotly",
        "--hidden-import", "pandas", 
        "--hidden-import", "numpy",
        "--hidden-import", "ximu3",
        "--hidden-import", "imufusion",
        "--hidden-import", "matplotlib",
        "--hidden-import", "webbrowser",
        "--hidden-import", "pathlib",
        "--hidden-import", "json",
        "--hidden-import", "threading",
        "--hidden-import", "subprocess",
        "--hidden-import", "signal",
        "--hidden-import", "asyncio",
        "--hidden-import", "asyncio.windows_events",
        "--hidden-import", "asyncio.windows_utils",
        "--hidden-import", "asyncio.selector_events",
        "--hidden-import", "asyncio.proactor_events",
        "--distpath", "dist_simple",
        "--clean",  # Clean previous builds
        "UI/imu_visualizer_exe.py"
    ]
    
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        print("✅ Build successful!")
        
        # Create distribution folder
        dist_folder = Path("IMU_Visualizer_Simple")
        if dist_folder.exists():
            shutil.rmtree(dist_folder)
        dist_folder.mkdir()
        
        # Copy executable (name depends on platform)
        if os.name == "nt":
            exe_source = Path("dist_simple/IMU_Visualizer.exe")
            exe_dest = dist_folder / "IMU_Visualizer.exe"
        else:
            exe_source = Path("dist_simple/IMU_Visualizer")
            exe_dest = dist_folder / "IMU_Visualizer"
        shutil.copy2(exe_source, exe_dest)
        
        # Create launcher script (platform-specific)
        if os.name == "nt":
            # Windows batch file
            batch_content = '''@echo off
title IMU Visualizer
echo.
echo ================================================
echo          IMU Multi-Algorithm Visualizer
echo ================================================
echo.
echo Starting application...
echo A web browser will open automatically.
echo.
echo Keep this window open while using the application.
echo Close this window to stop the visualizer.
echo.

"%~dp0IMU_Visualizer.exe"

echo.
echo Application stopped.
pause
'''
            launcher_file = dist_folder / "Start_IMU_Visualizer.bat"
        else:
            # macOS/Linux shell script
            batch_content = '''#!/bin/bash
echo "================================================"
echo "          IMU Multi-Algorithm Visualizer"
echo "================================================"
echo ""
echo "Starting application..."
echo "A web browser will open automatically."
echo ""
echo "Keep this terminal open while using the application."
echo "Press Ctrl+C to stop the visualizer."
echo ""

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Run the executable
"$DIR/IMU_Visualizer"

echo ""
echo "Application stopped."
read -p "Press Enter to exit..."
'''
            launcher_file = dist_folder / "Start_IMU_Visualizer.sh"
        
        with open(launcher_file, "w") as f:
            f.write(batch_content)
        
        # Make shell script executable on Unix systems
        if os.name != "nt":
            import stat
            launcher_file.chmod(launcher_file.stat().st_mode | stat.S_IEXEC)
        
        # Create README
        readme_content = '''IMU Visualizer - Windows Executable
====================================

QUICK START:
1. Double-click "Start_IMU_Visualizer.bat"
2. Wait for the web browser to open
3. Select algorithms and click "Start"
4. View real-time data or use "Show Last Results"

FEATURES:
- Real-time IMU data visualization
- Multiple algorithm comparison
- 2D/3D plotting modes
- Historical data viewing
- Speed analysis tools

REQUIREMENTS:
- Windows 10 or later
- IMU device connected via USB/Bluetooth
- Modern web browser

TROUBLESHOOTING:
- If browser doesn't open: Go to http://localhost:8050
- Port conflict: Close other applications using port 8050
- Device issues: Check USB connection and drivers
- Performance: Close unnecessary applications

The application creates an "IMU_positions_exp" folder for data storage.

For support or issues, check the project documentation.
'''
        
        with open(dist_folder / "README.txt", "w") as f:
            f.write(readme_content)
        
        print(f"✅ Distribution ready: {dist_folder}/")
        return True
    else:
        print("❌ Build failed!")
        return False

def main():
    """Main build process"""
    print("🚀 Simple IMU Visualizer Executable Builder")
    print("=" * 45)
    
    # Platform info
    platform_name = "Windows" if os.name == "nt" else "macOS" if sys.platform == "darwin" else "Linux"
    print(f"🖥️  Building for: {platform_name}")
    
    if os.name != "nt":
        print("⚠️  Note: This will create a macOS/Linux executable, not Windows .exe")
        print("   To create Windows .exe, run this script on a Windows machine")
        print()
    
    # Check location
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ Run this from project root (where UI/imu_visualizer.py exists)")
        return False
    
    # Install PyInstaller
    if not install_pyinstaller():
        return False
    
    # Create exe-compatible version
    create_exe_compatible_visualizer()
    
    # Build executable
    if not build_simple_exe():
        return False
    
    print("\n🎉 SUCCESS!")
    print("📁 Your executable is in: IMU_Visualizer_Simple/")
    
    if os.name == "nt":
        print("🚀 Run: Double-click 'Start_IMU_Visualizer.bat'")
        print("📋 Created: IMU_Visualizer.exe (Windows executable)")
    else:
        platform_name = "macOS" if sys.platform == "darwin" else "Linux"
        print("🚀 Run: Double-click 'Start_IMU_Visualizer.sh'")
        print(f"📋 Created: IMU_Visualizer ({platform_name} executable)")
        
    print("\n💡 Note: This creates a single large executable (~200-500MB)")
    print("   that includes all dependencies and Python runtime.")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)