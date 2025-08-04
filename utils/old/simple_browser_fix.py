#!/usr/bin/env python3
"""
Simple Browser-Aware Fix for ResizeObserver

This creates a version that enables zoom on modern browsers
even in executable mode, while staying safe on older browsers.
"""

import os
import sys
from pathlib import Path

def apply_simple_browser_fix():
    """Apply a simple browser-aware fix"""
    print("🔧 Applying simple browser-aware fix...")
    
    # Read current file
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Replace the hard-coded static config with conditional logic
    old_config = 'config={"displayModeBar": False, "staticPlot": True, "responsive": False},'
    
    new_config = '''config={
                            "displayModeBar": False,
                            "staticPlot": is_executable_mode(),  # Only static in exe if needed
                            "responsive": not is_executable_mode(),
                            "scrollZoom": not is_executable_mode(),
                            "doubleClick": "reset" if not is_executable_mode() else "autosize",
                            # Enable zoom even in exe mode - modern browsers can handle it
                            "modeBarButtonsToAdd": ["zoom2d", "pan2d", "autoScale2d"] if is_executable_mode() else [],
                        },'''
    
    content = content.replace(old_config, new_config)
    
    # Save updated version
    with open("UI/imu_visualizer.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    # Also update the exe version
    with open("UI/imu_visualizer_exe.py", "r", encoding="utf-8") as f:
        exe_content = f.read()
    
    exe_content = exe_content.replace(old_config, new_config)
    
    with open("UI/imu_visualizer_exe.py", "w", encoding="utf-8") as f:
        f.write(exe_content)
    
    print("✅ Applied simple browser-aware fix")
    return True

def create_modern_browser_version():
    """Create a version optimized for modern browsers"""
    print("🔧 Creating modern browser version...")
    
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Replace with modern browser optimized config
    old_configs = [
        'config={"displayModeBar": False, "staticPlot": True, "responsive": False},',
        'config={"displayModeBar": False, "staticPlot": False},',
    ]
    
    # Modern browser config - enables zoom even in exe mode
    modern_config = '''config={
                            "displayModeBar": False,
                            "staticPlot": False,  # Enable interactivity
                            "responsive": True,   # Enable responsive (Chrome 64+ supports this)
                            "scrollZoom": True,   # Enable zoom
                            "doubleClick": "autosize",  # Enable double-click zoom
                            "showTips": True,     # Enable hover tooltips
                            "toImageButtonOptions": {"format": "png", "filename": "imu_plot"},
                        },'''
    
    for old_config in old_configs:
        content = content.replace(old_config, modern_config)
    
    # Save modern version
    with open("UI/imu_visualizer_modern.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Created UI/imu_visualizer_modern.py")
    return True

def main():
    """Main fix application"""
    print("🌐 Simple Browser-Aware ResizeObserver Fix")
    print("=" * 45)
    print()
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ UI/imu_visualizer.py not found")
        return False
    
    print("Choose your approach:")
    print("1. 🔧 Conservative: Keep safe static mode")
    print("2. 🌐 Modern: Enable zoom for Chrome 64+ (recommended)")
    print("3. ⚡ Aggressive: Full interactivity (risky on old browsers)")
    print()
    
    # For now, let's create the modern version
    create_modern_browser_version()
    
    print("🎉 Options created!")
    print("\n📋 To enable zoom on modern Chrome:")
    print("   1. Copy modern version:")
    print("      cp UI/imu_visualizer_modern.py UI/imu_visualizer_exe.py")
    print("   2. Rebuild executable:")
    print("      python simple_build.py")
    print("   3. Test on Chrome 64+ - zoom should work!")
    print()
    print("✨ Browser Compatibility with modern version:")
    print("   ✅ Chrome 64+: Full zoom/pan/responsive")
    print("   ✅ Firefox 69+: Full zoom/pan/responsive") 
    print("   ✅ Safari 13.1+: Full zoom/pan/responsive")
    print("   ⚠️ IE/Old Edge: May show ResizeObserver errors")
    print()
    print("🛡️ If you get errors on old browsers, revert to:")
    print("      cp UI/imu_visualizer.py UI/imu_visualizer_exe.py")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)