#!/usr/bin/env python3
"""
Build Script for Air Navigator IMU Visualizer

This creates an executable from the simplified single-process imu_visualizer.py
that includes integrated algorithms for real-time position tracking with X-IMU3.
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
        return result.returncode == 0

def build_executable():
    """Build the executable"""
    print("🏗️ Building IMU Visualizer executable...")
    
    # Platform-specific separator
    data_separator = ";" if os.name == "nt" else ":"
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--console", 
        "--name", "IMU_Visualizer",
        "--hidden-import", "dash",
        "--hidden-import", "plotly",
        "--hidden-import", "pandas",
        "--hidden-import", "numpy",
        "--hidden-import", "ximu3",
        "--hidden-import", "imufusion",
        "--hidden-import", "matplotlib",
        "--hidden-import", "webbrowser",
        "--hidden-import", "asyncio",
        "--hidden-import", "asyncio.windows_events",
        "--hidden-import", "asyncio.windows_utils",
        "--hidden-import", "asyncio.selector_events",
        "--hidden-import", "asyncio.proactor_events",
        "--distpath", "dist",
        "--clean",
        "UI/imu_visualizer.py"
    ]
    
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        print("✅ Build successful!")
        
        # Create distribution folder
        dist_folder = Path("IMU_Visualizer")
        if dist_folder.exists():
            shutil.rmtree(dist_folder)
        dist_folder.mkdir()
        
        # Copy executable
        if os.name == "nt":
            exe_source = Path("dist/IMU_Visualizer.exe")
            exe_dest = dist_folder / "IMU_Visualizer.exe"
        else:
            exe_source = Path("dist/IMU_Visualizer")
            exe_dest = dist_folder / "IMU_Visualizer"
        
        if exe_source.exists():
            shutil.copy2(exe_source, exe_dest)
            
            # Create launcher
            if os.name == "nt":
                launcher_content = '''@echo off
title IMU Visualizer
echo Starting IMU Visualizer...
echo A web browser will open automatically.
echo Keep this window open while using the application.
echo.
"%~dp0IMU_Visualizer.exe"
pause
'''
                with open(dist_folder / "Start_IMU_Visualizer.bat", "w") as f:
                    f.write(launcher_content)
            
            print(f"✅ Distribution ready: {dist_folder}/")
            return True
        else:
            print("❌ Executable not found after build")
            return False
    else:
        print("❌ Build failed!")
        return False

def main():
    """Main build process"""
    print("🚀 Air Navigator IMU Visualizer Build Script")
    print("=" * 42)
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ UI/imu_visualizer.py not found")
        print("   Please run from project root directory")
        return False
    
    if not install_pyinstaller():
        print("❌ Failed to install PyInstaller")
        return False
    
    if build_executable():
        print("\n🎉 BUILD SUCCESSFUL!")
        print("📁 Your executable is ready in: IMU_Visualizer/")
        
        if os.name == "nt":
            print("🚀 Run: Double-click 'Start_IMU_Visualizer.bat'")
        else:
            print("🚀 Run: ./IMU_Visualizer/IMU_Visualizer")
        
        print("\n✨ Features included:")
        print("   - Real-time IMU data visualization")
        print("   - Modern browser zoom/pan support")
        print("   - Single-process integrated algorithms")
        print("   - Real-time or New Algorithm selection")
        print("   - 2D/3D visualization toggle")
        print("   - CSV data export")
        return True
    else:
        return False

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)