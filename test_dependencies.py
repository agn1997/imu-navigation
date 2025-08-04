#!/usr/bin/env python3
"""
Dependency Test Script for IMU Visualizer

This script tests that all required dependencies are properly installed
before building the Windows executable.
"""

import sys
import importlib
from pathlib import Path

def test_import(module_name, description=""):
    """Test if a module can be imported"""
    try:
        module = importlib.import_module(module_name)
        version = getattr(module, '__version__', 'unknown')
        print(f"✅ {module_name:15} {version:10} - {description}")
        return True
    except ImportError as e:
        print(f"❌ {module_name:15} {'MISSING':10} - {description}")
        print(f"   Error: {e}")
        return False

def test_file_exists(file_path, description=""):
    """Test if a file exists"""
    path = Path(file_path)
    if path.exists():
        print(f"✅ {str(path):30} - {description}")
        return True
    else:
        print(f"❌ {str(path):30} - {description} (MISSING)")
        return False

def main():
    """Run all dependency tests"""
    print("🔍 IMU Visualizer - Dependency Test")
    print("=" * 50)
    
    all_good = True
    
    # Test Python version
    print(f"\n📋 Python Environment:")
    python_version = sys.version.split()[0]
    if sys.version_info >= (3, 7):
        print(f"✅ Python version: {python_version} (OK)")
    else:
        print(f"❌ Python version: {python_version} (Need 3.7+)")
        all_good = False
    
    print(f"✅ Platform: {sys.platform}")
    print(f"✅ Executable: {sys.executable}")
    
    # Test core dependencies
    print(f"\n📦 Core Dependencies:")
    deps = [
        ("dash", "Web framework"),
        ("plotly", "Plotting library"),
        ("pandas", "Data analysis"),
        ("numpy", "Numerical computing"),
        ("scipy", "Scientific computing"),
        ("ximu3", "IMU device interface"),
        ("imufusion", "IMU fusion algorithms"),
    ]
    
    for module, desc in deps:
        if not test_import(module, desc):
            all_good = False
    
    # Test optional dependencies
    print(f"\n📦 Optional Dependencies:")
    optional_deps = [
        ("matplotlib", "Analysis tools"),
        ("matplotlib.pyplot", "Plotting backend"),
        ("webbrowser", "Browser interface"),
        ("json", "JSON handling"),
        ("pathlib", "Path handling"),
        ("threading", "Multi-threading"),
        ("subprocess", "Process management"),
        ("signal", "Signal handling"),
    ]
    
    for module, desc in optional_deps:
        test_import(module, desc)  # Don't fail on optional deps
    
    # Test build dependencies
    print(f"\n🔨 Build Dependencies:")
    build_deps = [
        ("PyInstaller", "Executable builder"),
    ]
    
    for module, desc in build_deps:
        test_import(module, desc)  # Optional for testing
    
    # Test project files
    print(f"\n📁 Project Files:")
    project_files = [
        ("UI/imu_visualizer.py", "Main application"),
        ("device_listener/real_time.py", "Original algorithm 1"),
        ("device_listener/real_time_new_alg.py", "Original algorithm 2"),
        ("device_listener/real_time_shared.py", "Shared algorithm 1"),
        ("device_listener/real_time_new_alg_shared.py", "Shared algorithm 2"),
        ("device_listener/imu_data_broker.py", "Data broker"),
        ("utils/compare_algorithms.py", "Comparison tool"),
        ("utils/quick_compare.py", "Quick comparison"),
        ("requirements.txt", "Dependencies list"),
    ]
    
    for file_path, desc in project_files:
        if not test_file_exists(file_path, desc):
            all_good = False
    
    # Test build scripts
    print(f"\n🛠️  Build Scripts:")
    build_files = [
        ("build_exe.py", "Advanced build script"),
        ("simple_build.py", "Simple build script"),
        ("basic_build.bat", "Basic batch script"),
        ("BUILD_WINDOWS_EXE.md", "Build documentation"),
    ]
    
    for file_path, desc in build_files:
        test_file_exists(file_path, desc)
    
    # Summary
    print(f"\n" + "=" * 50)
    if all_good:
        print("✅ ALL CORE DEPENDENCIES OK!")
        print("🚀 Ready to build Windows executable")
        print("\nNext steps:")
        print("1. Run: basic_build.bat")
        print("2. Or:  python simple_build.py")
        print("3. Or:  python build_exe.py")
    else:
        print("❌ MISSING CORE DEPENDENCIES!")
        print("🔧 Install missing packages:")
        print("   pip install -r requirements.txt")
        print("   pip install -r requirements_exe.txt")
        print("   pip install matplotlib pyinstaller")
    
    print(f"\n💡 Tips:")
    print(f"   - Run this script before building")
    print(f"   - Use virtual environment for clean builds")
    print(f"   - Check BUILD_WINDOWS_EXE.md for detailed instructions")
    
    return all_good

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)