# Building Windows Executable for IMU Visualizer

This guide explains how to create a Windows executable (.exe) from the IMU visualizer application.

## Quick Start (Recommended)

**Option 1: Simple Batch Script (Easiest)**
```bash
# From project root directory:
basic_build.bat
```

**Option 2: Python Build Script**
```bash
python simple_build.py
```

**Option 3: Advanced Build Script**
```bash
python build_exe.py
```

## Prerequisites

### Required Software
- **Python 3.7+** with pip
- **Windows 10 or later**
- All project dependencies installed:
  ```bash
  pip install -r requirements.txt
  ```

### Required Python Packages
The build process will install these automatically:
- `pyinstaller` - Creates the executable
- `dash`, `plotly` - Web interface
- `pandas`, `numpy` - Data processing
- `ximu3`, `imufusion` - IMU libraries
- `matplotlib` - For comparison tools

## Build Methods

### Method 1: Basic Build (Recommended for First-Time Users)

1. **Open Command Prompt** as Administrator (recommended)
2. **Navigate to project directory**:
   ```cmd
   cd C:\path\to\your\air-navigator
   ```
3. **Run the build**:
   ```cmd
   basic_build.bat
   ```
4. **Wait for completion** (5-15 minutes depending on your system)
5. **Find your executable** in `IMU_Visualizer_Basic/`

**Output:**
- `IMU_Visualizer.exe` - Main application (~200-500MB)
- `Start_IMU_Visualizer.bat` - Easy launcher
- Single file, no dependencies needed

### Method 2: Python Build Script

```bash
python simple_build.py
```

**Features:**
- Interactive build process
- Better error handling
- Creates optimized executable
- Includes documentation

### Method 3: Advanced Build (Multiple Executables)

```bash
python build_exe.py
```

**Features:**
- Separate executables for each algorithm
- Smaller individual file sizes
- More complex but more modular
- Includes all utility tools

## What Gets Built

### Main Application
- **IMU_Visualizer.exe** - Web-based visualizer interface
- **Device Listeners** - IMU data processing algorithms
- **Utility Tools** - Data analysis and comparison tools

### Data Handling
- Creates `IMU_positions_exp/` folder automatically
- Saves experiment data as CSV files
- Maintains compatibility with existing data

### Features Included
- ✅ Real-time IMU visualization
- ✅ Multiple algorithm comparison
- ✅ 2D/3D plotting modes
- ✅ Historical data viewing
- ✅ Speed analysis tools
- ✅ Windows-native UI

## Running the Executable

### Easy Way
1. Double-click `Start_IMU_Visualizer.bat`
2. Wait for web browser to open
3. Use the interface normally

### Direct Way
1. Run `IMU_Visualizer.exe` directly
2. Open browser to `http://localhost:8050`
3. Use the interface

### Command Line
```cmd
IMU_Visualizer.exe
```

## Troubleshooting

### Build Issues

**"ModuleNotFoundError" during build:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller
```

**"Permission denied" errors:**
- Run Command Prompt as Administrator
- Disable antivirus temporarily during build
- Add project folder to antivirus exclusions

**Build takes too long:**
- Close unnecessary applications
- Use SSD storage if available
- Increase virtual memory

### Runtime Issues

**Executable won't start:**
- Check Windows Defender/antivirus
- Run as Administrator once
- Check for missing Visual C++ redistributables

**Web interface doesn't open:**
- Manually go to `http://localhost:8050`
- Check firewall settings
- Ensure port 8050 is available

**IMU device not detected:**
- Install device drivers
- Check USB connection
- Try different USB port
- For Bluetooth: Pair device first

**Performance issues:**
- Close other applications
- Run on dedicated USB port
- Check system resources

## Distribution

### Sharing the Executable
The built executable is **completely standalone**:
- ✅ No Python installation needed
- ✅ No additional dependencies required
- ✅ Works on any Windows 10+ system
- ✅ Can be copied to USB drives
- ✅ No installation process needed

### File Sizes
- **Single executable**: 200-500MB (includes Python runtime)
- **Multiple executables**: 50-100MB each
- **Data files**: Minimal overhead

### Security Notes
- Windows may show security warnings initially
- Antivirus software may flag large executables
- Consider code signing for distribution
- Test on clean Windows systems

## Advanced Options

### Custom Icons
Add to PyInstaller command:
```bash
--icon=path/to/icon.ico
```

### No Console Window
Change `--console` to `--windowed`:
```bash
--windowed
```

### Optimize Size
Add optimization flags:
```bash
--upx-dir=path/to/upx
--strip
```

### Debug Mode
Add debug information:
```bash
--debug=all
```

## Automation

### Batch Build Script
Create `auto_build.bat`:
```batch
@echo off
echo Building IMU Visualizer...
python simple_build.py
if errorlevel 1 (
    echo Build failed!
    pause
    exit /b 1
)
echo Build successful!
pause
```

### CI/CD Integration
For automated builds:
```yaml
# GitHub Actions example
- name: Build Windows Executable
  run: python simple_build.py
- name: Upload Artifact
  uses: actions/upload-artifact@v2
  with:
    name: IMU-Visualizer-Windows
    path: IMU_Visualizer_Simple/
```

## Support

### Common Issues
1. **Long build times** - Normal for first build (5-15 minutes)
2. **Large file sizes** - Expected (~200-500MB with all dependencies)
3. **Antivirus warnings** - Common with PyInstaller executables
4. **Windows Defender SmartScreen** - Click "More info" → "Run anyway"

### Getting Help
- Check the console output for error messages
- Try building with `--debug=all` flag
- Test with minimal dependencies first
- Verify all source files are present

### Performance Tips
- Build on SSD storage
- Close unnecessary applications
- Use dedicated build environment
- Consider using virtual machine for testing

---

## Summary

The simplest way to build a Windows executable:

1. **Open Command Prompt in project root**
2. **Run:** `basic_build.bat`
3. **Wait for completion**
4. **Launch:** `IMU_Visualizer_Basic/Start_IMU_Visualizer.bat`

Your IMU visualizer is now a standalone Windows application! 🎉