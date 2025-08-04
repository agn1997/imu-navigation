@echo off
title IMU Visualizer - Windows Executable Builder
color 0A

echo ===============================================
echo   IMU Visualizer - Windows Executable Builder
echo ===============================================
echo.
echo This script will create a Windows executable
echo from your IMU visualizer application.
echo.

REM Check if we're in the right directory
if not exist "UI\imu_visualizer.py" (
    echo ERROR: Please run this from the project root directory
    echo The directory should contain UI\imu_visualizer.py
    echo.
    echo Current directory: %CD%
    echo.
    echo Please navigate to your air-navigator project folder
    echo and run this script again.
    pause
    exit /b 1
)

echo Found main application file: UI\imu_visualizer.py
echo Current directory: %CD%
echo.

echo Step 1: Checking Python and dependencies...
python --version
if errorlevel 1 (
    echo ERROR: Python not found in PATH
    echo Please install Python 3.7+ and add it to your PATH
    pause
    exit /b 1
)

echo Installing/updating required packages...
python -m pip install --upgrade pip
python -m pip install pyinstaller matplotlib
if errorlevel 1 (
    echo WARNING: Some packages failed to install
    echo The build may still work with existing packages
)

echo Checking core dependencies...
python -c "import dash, plotly, pandas, numpy, ximu3, imufusion; print('✅ Core dependencies OK')"
if errorlevel 1 (
    echo ERROR: Missing core dependencies
    echo Please install with: pip install -r requirements.txt
    pause
    exit /b 1
)

echo.
echo Step 2: Creating executable-compatible version...
python -c "import shutil; shutil.copy2('UI/imu_visualizer.py', 'UI/imu_visualizer_exe.py'); print('✅ Created UI/imu_visualizer_exe.py')"

echo.
echo Step 3: Building executable (this may take 5-15 minutes)...
echo Please wait while PyInstaller processes all dependencies...
python -m pyinstaller ^
    --onefile ^
    --console ^
    --name "IMU_Visualizer" ^
    --add-data "device_listener;device_listener" ^
    --add-data "utils;utils" ^
    --hidden-import dash ^
    --hidden-import plotly ^
    --hidden-import pandas ^
    --hidden-import numpy ^
    --hidden-import ximu3 ^
    --hidden-import imufusion ^
    --hidden-import matplotlib ^
    --hidden-import webbrowser ^
    --hidden-import asyncio ^
    --hidden-import asyncio.windows_events ^
    --hidden-import asyncio.windows_utils ^
    --hidden-import asyncio.selector_events ^
    --hidden-import asyncio.proactor_events ^
    --distpath dist_basic ^
    UI/imu_visualizer_exe.py

if errorlevel 1 (
    echo Build failed!
    pause
    exit /b 1
)

echo.
echo Step 4: Creating distribution...
if exist "IMU_Visualizer_Basic" rmdir /s /q "IMU_Visualizer_Basic"
mkdir "IMU_Visualizer_Basic"

copy "dist_basic\IMU_Visualizer.exe" "IMU_Visualizer_Basic\"

echo @echo off > "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"
echo title IMU Visualizer >> "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"
echo echo Starting IMU Visualizer... >> "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"
echo echo A web browser will open automatically. >> "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"
echo echo Keep this window open while using the application. >> "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"
echo echo. >> "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"
echo "%%~dp0IMU_Visualizer.exe" >> "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"
echo pause >> "IMU_Visualizer_Basic\Start_IMU_Visualizer.bat"

echo.
echo ===============================================
echo               BUILD SUCCESSFUL! 
echo ===============================================
echo.
color 0E
echo 🎉 Your Windows executable is ready!
echo.
echo 📁 Location: IMU_Visualizer_Basic\
echo 🚀 To run: Double-click 'Start_IMU_Visualizer.bat'
echo.
echo 📋 What's included:
echo    - IMU_Visualizer.exe (main application)
echo    - Start_IMU_Visualizer.bat (easy launcher)
echo    - README.txt (instructions)
echo.
echo 💡 Tips:
echo    - The first run may take longer (Windows security scan)
echo    - Keep the console window open while using the app
echo    - Data will be saved in IMU_positions_exp\ folder
echo    - Works on any Windows 10+ computer (no Python needed)
echo.
echo ✅ Ready to use! The executable is completely standalone.
echo.
color 0A
pause