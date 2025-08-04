#!/usr/bin/env python3
"""
Standalone Build Script - Creates truly standalone executable

This version embeds Python interpreter and runs algorithms as modules
instead of separate processes to avoid dependency issues.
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

def create_standalone_visualizer():
    """Create a version that runs everything in one process"""
    print("🔧 Creating standalone visualizer...")
    
    # Read original file
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Add standalone compatibility code
    standalone_imports = '''
import sys
import os
import threading
import importlib.util

# Standalone mode - everything runs in one process
STANDALONE_MODE = getattr(sys, 'frozen', False)

def run_algorithm_as_thread(script_path, tag):
    """Run an algorithm script as a thread instead of subprocess"""
    def algorithm_thread():
        try:
            # Set environment variable
            os.environ["LOG_TAG"] = tag
            print(f"[UI] Running {tag} as thread from: {script_path}")
            
            # Load and execute the script as a module
            spec = importlib.util.spec_from_file_location(tag, script_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            else:
                print(f"[UI] Failed to load {tag}")
        except Exception as e:
            print(f"[UI] Error running {tag}: {e}")
            import traceback
            traceback.print_exc()
    
    thread = threading.Thread(target=algorithm_thread, name=f"Algorithm-{tag}")
    thread.daemon = True
    thread.start()
    return thread

'''
    
    # Insert after the imports
    import_end = content.find('import webbrowser\n') + len('import webbrowser\n')
    content = content[:import_end] + standalone_imports + content[import_end:]
    
    # Replace subprocess spawning with thread-based execution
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
    
    # Warn if using original files (direct IMU connection)
    if "shared" not in script.name:
        print(f"[UI] ⚠️  WARNING: Using original algorithm file {script.name}")
        print("[UI]    This will connect directly to IMU device (no shared data broker)")
        print("[UI]    Only one algorithm can run at a time!")
    
    if STANDALONE_MODE:
        # In standalone mode, run as thread instead of subprocess
        thread = run_algorithm_as_thread(str(script), tag)
        # Return a fake process object with thread info
        class ThreadProcess:
            def __init__(self, thread, tag):
                self.pid = id(thread)  # Use thread ID as fake PID
                self.thread = thread
                self.tag = tag
            
            def terminate(self):
                print(f"[UI] Cannot terminate thread {self.tag} - it will stop when main process exits")
        
        return ThreadProcess(thread, tag)
    else:
        # Development mode - use subprocess as before
        if IS_WIN:
            flags = subprocess.CREATE_NEW_PROCESS_GROUP
            return subprocess.Popen([sys.executable, str(script)], env=env, creationflags=flags)
        else:
            # On macOS/Unix, use preexec_fn for better process management
            return subprocess.Popen([sys.executable, str(script)], env=env, preexec_fn=os.setsid)'''
    
    content = content.replace(old_spawn, new_spawn)
    
    # Replace broker spawning too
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
    
    if STANDALONE_MODE:
        # In standalone mode, run broker as thread
        thread = run_algorithm_as_thread(str(BROKER_FILE), "broker")
        class ThreadProcess:
            def __init__(self, thread):
                self.pid = id(thread)
                self.thread = thread
            
            def terminate(self):
                print("[UI] Cannot terminate broker thread - it will stop when main process exits")
        
        return ThreadProcess(thread)
    else:
        # Development mode - use subprocess
        if IS_WIN:
            flags = subprocess.CREATE_NEW_PROCESS_GROUP
            return subprocess.Popen([sys.executable, str(BROKER_FILE)], env=env, creationflags=flags)
        else:
            # On macOS/Unix, use preexec_fn for better process management
            return subprocess.Popen([sys.executable, str(BROKER_FILE)], env=env, preexec_fn=os.setsid)'''
    
    content = content.replace(old_broker, new_broker)
    
    # Update algorithm discovery for bundled mode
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
    
    new_discovery = '''# Discover algorithm files (standalone-compatible)
if STANDALONE_MODE:
    # In standalone mode, look for bundled files
    ALGO_FILES = []
    try:
        bundled_dir = os.path.join(sys._MEIPASS, "device_listener")
        if os.path.exists(bundled_dir):
            for filename in os.listdir(bundled_dir):
                if filename.startswith("real_time") and filename.endswith(".py"):
                    if "broker" not in filename and "opt" not in filename:
                        file_path = pathlib.Path(bundled_dir) / filename
                        ALGO_FILES.append(file_path)
                        print(f"[UI] Found bundled algorithm: {filename}")
    except Exception as e:
        print(f"[UI] Error discovering bundled algorithms: {e}")
else:
    # Development mode
    ALGO_FILES = sorted(LISTENER_DIR.glob("real_time*_shared.py"))
    if not ALGO_FILES:
        print("[UI] No shared files found, looking for original algorithm files...")
        ALGO_FILES = sorted(LISTENER_DIR.glob("real_time*.py"))
        ALGO_FILES = [f for f in ALGO_FILES if "broker" not in f.name and "opt" not in f.name]

print(f"[UI] Found algorithm files: {[f.name for f in ALGO_FILES]}")'''
    
    content = content.replace(old_discovery, new_discovery)
    
    # Update broker file path
    old_broker_path = '''# Add data broker
BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
print(f"[UI] Broker file: {BROKER_FILE} (exists: {BROKER_FILE.exists()})")'''
    
    new_broker_path = '''# Add data broker (standalone-compatible)
if STANDALONE_MODE:
    try:
        BROKER_FILE = pathlib.Path(sys._MEIPASS) / "device_listener" / "imu_data_broker.py"
    except:
        BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
else:
    BROKER_FILE = LISTENER_DIR / "imu_data_broker.py"
print(f"[UI] Broker file: {BROKER_FILE} (exists: {BROKER_FILE.exists()})")'''
    
    content = content.replace(old_broker_path, new_broker_path)
    
    # Save the modified version
    with open("UI/imu_visualizer_standalone.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Created UI/imu_visualizer_standalone.py")

def build_standalone_exe():
    """Build truly standalone executable"""
    print("🏗️ Building standalone executable...")
    
    # Determine correct separator for --add-data based on platform
    data_separator = ";" if os.name == "nt" else ":"
    
    # PyInstaller command for standalone build
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",  # Single executable
        "--console",  # Keep console window
        "--name", "IMU_Visualizer_Standalone",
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
        "--hidden-import", "threading",
        "--hidden-import", "importlib.util",
        "--distpath", "dist_standalone",
        "--clean",
        "UI/imu_visualizer_standalone.py"
    ]
    
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        print("✅ Build successful!")
        
        # Create distribution folder
        dist_folder = Path("IMU_Visualizer_Standalone")
        if dist_folder.exists():
            shutil.rmtree(dist_folder)
        dist_folder.mkdir()
        
        # Copy executable
        if os.name == "nt":
            exe_source = Path("dist_standalone/IMU_Visualizer_Standalone.exe")
            exe_dest = dist_folder / "IMU_Visualizer_Standalone.exe"
        else:
            exe_source = Path("dist_standalone/IMU_Visualizer_Standalone")
            exe_dest = dist_folder / "IMU_Visualizer_Standalone"
        shutil.copy2(exe_source, exe_dest)
        
        # Create launcher
        if os.name == "nt":
            launcher_content = '''@echo off
title IMU Visualizer Standalone
echo ========================================
echo    IMU Visualizer - Standalone Mode
echo ========================================
echo.
echo This version runs all algorithms as threads
echo in a single process - no Python required!
echo.
echo Starting application...
echo.

"%~dp0IMU_Visualizer_Standalone.exe"

echo.
echo Application stopped.
pause
'''
            launcher_file = dist_folder / "Start_Standalone_Visualizer.bat"
        else:
            launcher_content = '''#!/bin/bash
echo "========================================"
echo "    IMU Visualizer - Standalone Mode"
echo "========================================"
echo ""
echo "This version runs all algorithms as threads"
echo "in a single process - no Python required!"
echo ""
echo "Starting application..."
echo ""

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
"$DIR/IMU_Visualizer_Standalone"

echo ""
echo "Application stopped."
read -p "Press Enter to exit..."
'''
            launcher_file = dist_folder / "Start_Standalone_Visualizer.sh"
        
        with open(launcher_file, "w") as f:
            f.write(launcher_content)
        
        # Make executable on Unix
        if os.name != "nt":
            import stat
            launcher_file.chmod(launcher_file.stat().st_mode | stat.S_IEXEC)
        
        print(f"✅ Distribution ready: {dist_folder}/")
        return True
    else:
        print("❌ Build failed!")
        return False

def main():
    """Main build process"""
    print("🚀 Standalone IMU Visualizer Builder")
    print("=" * 40)
    print("This creates a truly standalone executable")
    print("that runs algorithms as threads, not subprocesses.")
    print()
    
    # Check location
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ Run this from project root")
        return False
    
    # Install PyInstaller
    if not install_pyinstaller():
        return False
    
    # Create standalone version
    create_standalone_visualizer()
    
    # Build executable
    if not build_standalone_exe():
        return False
    
    print("\n🎉 SUCCESS!")
    print("📁 Your standalone executable is in: IMU_Visualizer_Standalone/")
    
    if os.name == "nt":
        print("🚀 Run: Double-click 'Start_Standalone_Visualizer.bat'")
    else:
        print("🚀 Run: Double-click 'Start_Standalone_Visualizer.sh'")
    
    print("\n✨ This version:")
    print("   - Requires NO Python installation on target machines")
    print("   - Runs all algorithms as threads in one process")
    print("   - No subprocess spawning issues")
    print("   - Completely self-contained")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)