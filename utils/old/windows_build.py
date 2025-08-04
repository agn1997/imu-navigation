#!/usr/bin/env python3
"""
Windows-Specific Build Script for IMU Visualizer

This script addresses Windows-specific PyInstaller issues:
- asyncio bundling problems
- Windows-specific hidden imports
- Path handling issues
- Permission problems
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

def create_windows_hook():
    """Create a PyInstaller hook to fix asyncio issues"""
    hook_dir = Path("pyinstaller_hooks")
    hook_dir.mkdir(exist_ok=True)
    
    hook_content = '''# PyInstaller hook for asyncio Windows compatibility

from PyInstaller.utils.hooks import collect_submodules

# Collect all asyncio submodules
hiddenimports = collect_submodules('asyncio')

# Add Windows-specific modules explicitly
hiddenimports.extend([
    'asyncio.windows_events',
    'asyncio.windows_utils', 
    'asyncio.selector_events',
    'asyncio.proactor_events',
    'asyncio.subprocess',
    'asyncio.locks',
    'asyncio.queues',
    'asyncio.streams',
    'asyncio.tasks',
    'asyncio.futures',
])

# Add dash-specific asyncio dependencies
hiddenimports.extend([
    'dash._callback',
    'dash._utils',
    'dash.dependencies',
])
'''
    
    hook_file = hook_dir / "hook-asyncio.py"
    with open(hook_file, "w") as f:
        f.write(hook_content)
    
    print(f"✅ Created PyInstaller hook: {hook_file}")
    return hook_dir

def create_windows_compatible_visualizer():
    """Create a Windows-compatible version of the visualizer"""
    print("🔧 Creating Windows-compatible visualizer...")
    
    # Read original file
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Add Windows compatibility fixes
    windows_fixes = '''
import sys
import os

# Windows-specific fixes
if os.name == "nt":
    # Fix asyncio event loop policy for Windows
    try:
        import asyncio
        if sys.version_info >= (3, 8):
            # Use ProactorEventLoop on Windows for better compatibility
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except Exception as e:
        print(f"[UI] Warning: Could not set Windows event loop policy: {e}")

# PyInstaller compatibility
def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# Windows Python discovery
def find_windows_python():
    """Find Python executable on Windows"""
    import shutil
    import glob
    
    candidates = [
        shutil.which('py'),      # Windows Python Launcher (best)
        shutil.which('python'),  # Standard Python
        shutil.which('python3'), # Alternative
    ]
    
    # Add common Windows paths
    patterns = [
        'C:/Python*/python.exe',
        'C:/Program Files/Python*/python.exe',
        'C:/Program Files (x86)/Python*/python.exe',
    ]
    
    username = os.getenv("USERNAME", "")
    if username:
        patterns.extend([
            f'C:/Users/{username}/AppData/Local/Programs/Python/Python*/python.exe',
            f'C:/Users/{username}/AppData/Local/Microsoft/WindowsApps/python.exe',
        ])
    
    for pattern in patterns:
        candidates.extend(glob.glob(pattern))
    
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate
    
    return sys.executable

'''
    
    # Insert after imports
    import_end = content.find('import webbrowser\n') + len('import webbrowser\n')
    content = content[:import_end] + windows_fixes + content[import_end:]
    
    # Fix subprocess calls for Windows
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
    
    # Get the correct Python executable
    if getattr(sys, 'frozen', False) and os.name == "nt":
        python_exe = find_windows_python()
        script_path = str(script)
    else:
        python_exe = sys.executable
        script_path = str(script)
    
    # Warn if using original files (direct IMU connection)
    if "shared" not in script.name:
        print(f"[UI] ⚠️  WARNING: Using original algorithm file {script.name}")
        print("[UI]    This will connect directly to IMU device (no shared data broker)")
        print("[UI]    Only one algorithm can run at a time!")
    
    print(f"[UI] Starting {script.stem} with Python: {python_exe}")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([python_exe, script_path], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([python_exe, script_path], env=env, preexec_fn=os.setsid)'''
    
    content = content.replace(old_spawn, new_spawn)
    
    # Fix broker spawning too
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
    
    # Get the correct Python executable and broker path
    if getattr(sys, 'frozen', False) and os.name == "nt":
        python_exe = find_windows_python()
        broker_path = str(BROKER_FILE)
    else:
        python_exe = sys.executable
        broker_path = str(BROKER_FILE)
    
    print(f"[UI] Starting broker with Python: {python_exe}")
    
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([python_exe, broker_path], env=env, creationflags=flags)
    else:
        # On macOS/Unix, use preexec_fn for better process management
        return subprocess.Popen([python_exe, broker_path], env=env, preexec_fn=os.setsid)'''
    
    content = content.replace(old_broker, new_broker)
    
    # Save the Windows-compatible version
    with open("UI/imu_visualizer_windows.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Created UI/imu_visualizer_windows.py")

def build_windows_exe():
    """Build Windows executable with all fixes"""
    print("🏗️ Building Windows executable...")
    
    # Create hook directory
    hook_dir = create_windows_hook()
    
    # Comprehensive list of hidden imports for Windows
    hidden_imports = [
        # Core dependencies
        "dash", "plotly", "pandas", "numpy", "ximu3", "imufusion", "matplotlib",
        # System modules
        "webbrowser", "pathlib", "json", "threading", "subprocess", "signal",
        # Asyncio and Windows-specific modules
        "asyncio", "asyncio.windows_events", "asyncio.windows_utils",
        "asyncio.selector_events", "asyncio.proactor_events", "asyncio.subprocess",
        "asyncio.locks", "asyncio.queues", "asyncio.streams", "asyncio.tasks",
        # Dash internals
        "dash._callback", "dash._utils", "dash.dependencies",
        # Windows-specific
        "multiprocessing", "concurrent.futures", "queue",
        # PyInstaller-specific
        "pkg_resources", "importlib.metadata",
    ]
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--console", 
        "--name", "IMU_Visualizer_Windows",
        "--additional-hooks-dir", str(hook_dir),
        "--add-data", "device_listener;device_listener",
        "--add-data", "utils;utils",
    ]
    
    # Add all hidden imports
    for imp in hidden_imports:
        cmd.extend(["--hidden-import", imp])
    
    cmd.extend([
        "--distpath", "dist_windows",
        "--clean",
        "UI/imu_visualizer_windows.py"
    ])
    
    print(f"Running PyInstaller with {len(hidden_imports)} hidden imports...")
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        print("✅ Build successful!")
        
        # Create distribution
        dist_folder = Path("IMU_Visualizer_Windows")
        if dist_folder.exists():
            shutil.rmtree(dist_folder)
        dist_folder.mkdir()
        
        # Copy executable
        exe_source = Path("dist_windows/IMU_Visualizer_Windows.exe")
        exe_dest = dist_folder / "IMU_Visualizer_Windows.exe"
        shutil.copy2(exe_source, exe_dest)
        
        # Create enhanced launcher
        launcher_content = '''@echo off
title IMU Visualizer - Windows Optimized
color 0A

echo ================================================
echo     IMU Visualizer - Windows Optimized Build
echo ================================================
echo.
echo This version includes Windows-specific fixes for:
echo   - Asyncio compatibility
echo   - Python discovery
echo   - Process management
echo.
echo Starting application...
echo.

REM Set environment variables for better compatibility
set PYTHONIOENCODING=utf-8
set PYTHONPATH=%~dp0

"%~dp0IMU_Visualizer_Windows.exe"

echo.
echo Application stopped.
echo.
echo If you encountered errors:
echo   1. Make sure Python is installed and in PATH
echo   2. Try running as Administrator
echo   3. Check Windows Defender/antivirus settings
echo.
pause
'''
        
        with open(dist_folder / "Start_Windows_Visualizer.bat", "w") as f:
            f.write(launcher_content)
        
        # Create troubleshooting guide
        troubleshoot_content = '''Windows Troubleshooting Guide
=============================

Common Issues and Solutions:

1. ASYNCIO ERRORS:
   - Error: "function() argument 'code' must be code, not str"
   - Solution: This build includes asyncio fixes. If still occurs,
     try running as Administrator.

2. PYTHON NOT FOUND:
   - Error: "No Python interpreter found"
   - Solution: Install Python from python.org and add to PATH.
   - Alternative: Use Windows Store Python.

3. PERMISSION DENIED:
   - Error: Access denied or blocked execution
   - Solution: Right-click exe → "Run as Administrator"
   - Add folder to antivirus exclusions.

4. PORT IN USE:
   - Error: Port 8050 already in use
   - Solution: Close other applications using the port.
   - Alternative: Restart computer.

5. DEVICE NOT FOUND:
   - Error: IMU device not detected
   - Solution: Check USB connection and drivers.
   - Try different USB port.

For more help, check the project documentation.
'''
        
        with open(dist_folder / "Troubleshooting.txt", "w") as f:
            f.write(troubleshoot_content)
        
        print(f"✅ Windows build ready: {dist_folder}/")
        return True
    else:
        print("❌ Build failed!")
        return False

def main():
    """Main build process"""
    print("🚀 Windows-Optimized IMU Visualizer Builder")
    print("=" * 50)
    print("This build addresses Windows-specific PyInstaller issues.")
    print()
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ Run from project root")
        return False
    
    if not install_pyinstaller():
        return False
    
    create_windows_compatible_visualizer()
    
    if not build_windows_exe():
        return False
    
    print("\n🎉 WINDOWS BUILD SUCCESSFUL!")
    print("📁 Location: IMU_Visualizer_Windows/")
    print("🚀 Run: Double-click 'Start_Windows_Visualizer.bat'")
    print("\n✨ This version includes:")
    print("   - Asyncio Windows compatibility fixes")
    print("   - Enhanced Python discovery")
    print("   - Comprehensive hidden imports")
    print("   - Windows-specific error handling")
    print("   - Troubleshooting documentation")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)