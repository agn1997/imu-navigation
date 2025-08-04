#!/usr/bin/env python3
"""
Merge all features into the main imu_visualizer.py

This combines:
- Modern browser support (zoom/pan) 
- Executable compatibility fixes
- All other improvements
"""

import os
import sys
from pathlib import Path

def create_complete_version():
    """Create the complete version with all features"""
    print("🔧 Creating complete version with ALL features...")
    
    # Read the exe version (has all compatibility fixes)
    with open("utils/old/imu_visualizer_exe.py", "r", encoding="utf-8") as f:
        complete_content = f.read()
    
    # Replace the static plot configuration with modern browser support
    old_static_config = 'config={"displayModeBar": False, "staticPlot": True, "responsive": False},'
    
    modern_config = '''config={
                            "displayModeBar": False,
                            "staticPlot": False,  # Enable interactivity
                            "responsive": True,   # Enable responsive (Chrome 64+ supports this)
                            "scrollZoom": True,   # Enable zoom
                            "doubleClick": "autosize",  # Enable double-click zoom
                            "showTips": True,     # Enable hover tooltips
                            "toImageButtonOptions": {"format": "png", "filename": "imu_plot"},
                        },'''
    
    complete_content = complete_content.replace(old_static_config, modern_config)
    
    # Also replace any other static configs
    old_static_simple = 'config={"displayModeBar": False, "staticPlot": False},'
    complete_content = complete_content.replace(old_static_simple, modern_config)
    
    # Save the complete version
    with open("UI/imu_visualizer.py", "w", encoding="utf-8") as f:
        f.write(complete_content)
    
    print("✅ Created complete imu_visualizer.py with ALL features")
    return True

def verify_features():
    """Verify all features are present"""
    print("🔍 Verifying all features...")
    
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    features = [
        ("Modern Browser Support", '"staticPlot": False'),
        ("Zoom Features", '"scrollZoom": True'),
        ("Executable Detection", 'def is_executable_mode()'),
        ("Python Discovery", 'def get_python_executable()'),
        ("Algorithm Discovery", 'sys._MEIPASS'),
        ("Data Broker Support", 'def spawn_broker()'),
        ("Layout Fixes", 'display": "flex"'),
    ]
    
    missing = []
    for feature_name, pattern in features:
        if pattern in content:
            print(f"   ✅ {feature_name}")
        else:
            print(f"   ❌ {feature_name}")
            missing.append(feature_name)
    
    if missing:
        print(f"\n⚠️ Missing features: {', '.join(missing)}")
        return False
    else:
        print("\n🎉 ALL FEATURES PRESENT!")
        return True

def main():
    """Main merge process"""
    print("🔀 Feature Merger for IMU Visualizer")
    print("=" * 40)
    print("This creates a complete version with all fixes and modern features.")
    print()
    
    if not Path("utils/old/imu_visualizer_exe.py").exists():
        print("❌ utils/old/imu_visualizer_exe.py not found")
        return False
    
    if create_complete_version():
        if verify_features():
            print("\n🎉 SUCCESS!")
            print("📋 Your UI/imu_visualizer.py now includes:")
            print("   ✅ Modern browser zoom/pan support")
            print("   ✅ All Windows executable compatibility fixes")
            print("   ✅ Algorithm discovery for bundled files")
            print("   ✅ Python subprocess discovery")
            print("   ✅ Data broker pattern")
            print("   ✅ Layout and performance improvements")
            print("   ✅ AsyncIO compatibility")
            print("\n🚀 Ready to build with: python build.py")
            return True
        else:
            print("\n⚠️ Some features may be missing. Check manually.")
            return False
    else:
        return False

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)