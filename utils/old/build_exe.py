#!/usr/bin/env python3
"""
Windows Executable Builder for IMU Visualizer

This script creates a Windows executable (.exe) from the IMU visualizer application.
It handles all dependencies, subprocesses, and data files.
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

def check_dependencies():
    """Check if required tools are installed"""
    print("🔍 Checking dependencies...")
    
    # Check PyInstaller
    try:
        import PyInstaller  # type: ignore
        print(f"✅ PyInstaller {PyInstaller.__version__} found")
    except ImportError:
        print("❌ PyInstaller not found. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("✅ PyInstaller installed")
    
    # Check other dependencies
    required_packages = [
        "dash", "plotly", "pandas", "numpy", "matplotlib",
        "ximu3", "imufusion"
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} found")
        except ImportError:
            missing.append(package)
            print(f"❌ {package} missing")
    
    if missing:
        print(f"\n⚠️ Missing packages: {', '.join(missing)}")
        print("Install them with: pip install " + " ".join(missing))
        return False
    
    return True

def create_spec_file():
    """Create PyInstaller spec file"""
    print("📝 Creating PyInstaller spec file...")
    
    spec_content = """# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

# Get the base directory
base_dir = Path.cwd()

# Define all the device listener scripts
device_listener_scripts = [
    'device_listener/real_time.py',
    'device_listener/real_time_new_alg.py', 
    'device_listener/real_time_shared.py',
    'device_listener/real_time_new_alg_shared.py',
    'device_listener/imu_data_broker.py'
]

# Define utility scripts
utils_scripts = [
    'utils/compare_algorithms.py',
    'utils/quick_compare.py'
]

# Main application analysis
main_analysis = Analysis(
    ['UI/imu_visualizer.py'],
    pathex=[str(base_dir)],
    binaries=[],
    datas=[
        # Include device listener scripts as data files
        ('device_listener/*.py', 'device_listener'),
        # Include utils scripts
        ('utils/*.py', 'utils'),
        ('utils/requirements.txt', 'utils'),
        ('utils/README.md', 'utils'),
        # Include any other necessary files
        ('requirements.txt', '.'),
        ('README.md', '.'),
    ],
    hiddenimports=[
        # Dash and Plotly
        'dash', 'dash.html', 'dash.dcc', 'dash.callback',
        'plotly', 'plotly.graph_objects', 'plotly.express',
        # Data processing
        'pandas', 'numpy',
        # IMU libraries
        'ximu3', 'imufusion',
        # System libraries
        'threading', 'multiprocessing', 'subprocess',
        # Other dependencies
        'webbrowser', 'signal', 'pathlib', 'json', 'glob',
        'datetime', 'collections', 'time', 'os', 'sys',
        # Matplotlib for utils
        'matplotlib', 'matplotlib.pyplot', 'matplotlib.patches',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# Create executables for device listener scripts
device_listener_exes = []
for script in device_listener_scripts:
    script_name = Path(script).stem
    analysis = Analysis(
        [script],
        pathex=[str(base_dir)],
        binaries=[],
        datas=[],
        hiddenimports=[
            'ximu3', 'imufusion', 'numpy', 'pandas',
            'threading', 'signal', 'json', 'pathlib',
            'datetime', 'collections', 'time', 'os', 'sys'
        ],
        hookspath=[],
        hooksconfig={},
        runtime_hooks=[],
        excludes=[],
        win_no_prefer_redirects=False,
        win_private_assemblies=False,
        cipher=None,
        noarchive=False,
    )
    
    pyz = PYZ(analysis.pure, analysis.zipped_data, cipher=None)
    
    exe = EXE(
        pyz,
        analysis.scripts,
        [],
        exclude_binaries=True,
        name=script_name,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=True,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
    
    device_listener_exes.append((exe, analysis.binaries, analysis.zipfiles, analysis.datas))

# Create utility executables
utils_exes = []
for script in utils_scripts:
    script_name = Path(script).stem
    analysis = Analysis(
        [script],
        pathex=[str(base_dir)],
        binaries=[],
        datas=[],
        hiddenimports=[
            'pandas', 'numpy', 'matplotlib', 'matplotlib.pyplot',
            'matplotlib.patches', 'pathlib', 'glob', 'os', 'sys',
            'datetime', 'argparse'
        ],
        hookspath=[],
        hooksconfig={},
        runtime_hooks=[],
        excludes=[],
        win_no_prefer_redirects=False,
        win_private_assemblies=False,
        cipher=None,
        noarchive=False,
    )
    
    pyz = PYZ(analysis.pure, analysis.zipped_data, cipher=None)
    
    exe = EXE(
        pyz,
        analysis.scripts,
        [],
        exclude_binaries=True,
        name=script_name,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=True,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
    
    utils_exes.append((exe, analysis.binaries, analysis.zipfiles, analysis.datas))

# Main application
main_pyz = PYZ(main_analysis.pure, main_analysis.zipped_data, cipher=None)

main_exe = EXE(
    main_pyz,
    main_analysis.scripts,
    [],
    exclude_binaries=True,
    name='IMU_Visualizer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,  # Keep console for debugging
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None  # Add icon path here if you have one
)

# Collect all files
all_binaries = main_analysis.binaries
all_zipfiles = main_analysis.zipfiles
all_datas = main_analysis.datas

# Add device listener files
for exe_info in device_listener_exes:
    exe, binaries, zipfiles, datas = exe_info
    all_binaries.extend(binaries)
    all_zipfiles.extend(zipfiles)
    all_datas.extend(datas)

# Add utils files
for exe_info in utils_exes:
    exe, binaries, zipfiles, datas = exe_info
    all_binaries.extend(binaries)
    all_zipfiles.extend(zipfiles) 
    all_datas.extend(datas)

# Create the final distribution
coll = COLLECT(
    main_exe,
    *[exe_info[0] for exe_info in device_listener_exes],
    *[exe_info[0] for exe_info in utils_exes],
    all_binaries,
    all_zipfiles,
    all_datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='IMU_Visualizer_Package',
)
"""

    with open("imu_visualizer.spec", "w") as f:
        f.write(spec_content)
    
    print("✅ Spec file created: imu_visualizer.spec")

def modify_visualizer_for_exe():
    """Create a modified version of the visualizer for executable"""
    print("🔧 Creating executable-compatible version...")
    
    # Read the original visualizer
    with open("UI/imu_visualizer.py", "r") as f:
        content = f.read()
    
    # Modify for executable compatibility
    modified_content = content.replace(
        'def spawn_listener(script: pathlib.Path, tag: str) -> subprocess.Popen:',
        '''def spawn_listener(script: pathlib.Path, tag: str) -> subprocess.Popen:
    # In executable, use the bundled exe files instead of python scripts
    if getattr(sys, 'frozen', False):
        # Running as executable
        exe_dir = pathlib.Path(sys.executable).parent
        script_name = script.stem
        exe_path = exe_dir / f"{script_name}.exe"
        if exe_path.exists():
            script = exe_path'''
    )
    
    modified_content = modified_content.replace(
        'def spawn_broker() -> subprocess.Popen:',
        '''def spawn_broker() -> subprocess.Popen:
    """Start the IMU data broker"""
    # In executable, use the bundled exe files
    if getattr(sys, 'frozen', False):
        exe_dir = pathlib.Path(sys.executable).parent
        broker_exe = exe_dir / "imu_data_broker.exe"
        if broker_exe.exists():
            env = os.environ.copy()
            if IS_WIN:
                flags = subprocess.CREATE_NEW_PROCESS_GROUP
                return subprocess.Popen([str(broker_exe)], env=env, creationflags=flags)
            else:
                return subprocess.Popen([str(broker_exe)], env=env, preexec_fn=os.setsid)
    
    # Fallback to original method
    def spawn_broker_original() -> subprocess.Popen:'''
    )
    
    # Save the modified version
    with open("UI/imu_visualizer_exe.py", "w") as f:
        f.write(modified_content)
    
    print("✅ Created UI/imu_visualizer_exe.py")

def build_executable():
    """Build the executable using PyInstaller"""
    print("🏗️ Building executable...")
    
    # Update spec file to use the modified visualizer
    with open("imu_visualizer.spec", "r") as f:
        content = f.read()
    
    content = content.replace(
        "['UI/imu_visualizer.py']",
        "['UI/imu_visualizer_exe.py']"
    )
    
    with open("imu_visualizer.spec", "w") as f:
        f.write(content)
    
    # Run PyInstaller
    cmd = [sys.executable, "-m", "PyInstaller", "imu_visualizer.spec", "--clean"]
    
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("✅ Build successful!")
        return True
    else:
        print("❌ Build failed!")
        print("STDOUT:", result.stdout)
        print("STDERR:", result.stderr)
        return False

def create_distribution():
    """Create the final distribution package"""
    print("📦 Creating distribution package...")
    
    dist_dir = Path("dist/IMU_Visualizer_Package")
    if not dist_dir.exists():
        print("❌ Distribution directory not found!")
        return False
    
    # Create a clean distribution folder
    final_dist = Path("IMU_Visualizer_Windows")
    if final_dist.exists():
        shutil.rmtree(final_dist)
    
    final_dist.mkdir()
    
    # Copy the built files
    shutil.copytree(dist_dir, final_dist / "app")
    
    # Create a startup script
    startup_script = """@echo off
echo Starting IMU Visualizer...
echo.
echo This will open a web browser with the IMU visualizer interface.
echo Close this window to stop the application.
echo.
cd /d "%~dp0\\app"
IMU_Visualizer.exe
pause
"""
    
    with open(final_dist / "Start_IMU_Visualizer.bat", "w") as f:
        f.write(startup_script)
    
    # Create README
    readme_content = """# IMU Visualizer - Windows Distribution

## Quick Start
1. Double-click "Start_IMU_Visualizer.bat" to launch the application
2. A web browser will open with the visualizer interface
3. Select algorithms and click "Start" to begin data collection
4. Click "Stop" to end data collection
5. Use "Show Last Results" to view previous experiments

## Files Included
- Start_IMU_Visualizer.bat: Main launcher
- app/: Application files
  - IMU_Visualizer.exe: Main application
  - real_time.exe, real_time_new_alg.exe: Original algorithms
  - real_time_shared.exe, real_time_new_alg_shared.exe: Shared algorithms
  - imu_data_broker.exe: Data sharing service
  - compare_algorithms.exe: Analysis tool
  - quick_compare.exe: Quick analysis tool

## Comparison Tools
You can also run the analysis tools directly:
- app/compare_algorithms.exe: Advanced comparison with options
- app/quick_compare.exe: Simple one-click comparison

## Data Location
- Experiment data is saved in IMU_positions_exp/ folder
- This folder is created automatically in the same location as the executable

## Troubleshooting
- If the web interface doesn't open, check that no other program is using port 8050
- Make sure your IMU device is connected via USB
- For Bluetooth connection, ensure the device is paired first
- Check Windows Firewall if you have connection issues

## System Requirements
- Windows 10 or later
- USB port for IMU device
- Modern web browser (Chrome, Firefox, Edge)
"""
    
    with open(final_dist / "README.txt", "w") as f:
        f.write(readme_content)
    
    print(f"✅ Distribution created: {final_dist}")
    print(f"📁 Size: {sum(f.stat().st_size for f in final_dist.rglob('*') if f.is_file()) / 1024 / 1024:.1f} MB")
    
    return True

def main():
    """Main build process"""
    print("🚀 IMU Visualizer - Windows Executable Builder")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ Please run this script from the project root directory")
        print("   The directory should contain UI/imu_visualizer.py")
        return False
    
    # Step 1: Check dependencies
    if not check_dependencies():
        print("❌ Please install missing dependencies first")
        return False
    
    # Step 2: Create spec file
    create_spec_file()
    
    # Step 3: Modify visualizer for exe compatibility
    modify_visualizer_for_exe()
    
    # Step 4: Build executable
    if not build_executable():
        return False
    
    # Step 5: Create distribution
    if not create_distribution():
        return False
    
    print("\n🎉 Build completed successfully!")
    print("📁 Your Windows executable is ready in: IMU_Visualizer_Windows/")
    print("🚀 To run: Double-click 'Start_IMU_Visualizer.bat'")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)