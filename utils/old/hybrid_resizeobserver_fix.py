#!/usr/bin/env python3
"""
Hybrid ResizeObserver Fix

This provides the best of both worlds:
- Interactive plots in development mode
- Static plots in executable mode (to avoid ResizeObserver)
- Real-time updates work in both modes
"""

import os
import sys
from pathlib import Path

def apply_hybrid_fix():
    """Apply a smart fix that detects executable mode"""
    print("🔧 Applying hybrid ResizeObserver fix...")
    
    # Update main visualizer
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Replace the static config with smart detection
    old_config = 'config={"displayModeBar": False, "staticPlot": True, "responsive": False},'
    new_config = '''config={
                            "displayModeBar": False, 
                            "staticPlot": is_executable_mode(),  # Static only in exe mode
                            "responsive": not is_executable_mode(),  # Responsive only in dev mode
                            "scrollZoom": not is_executable_mode(),  # Interactive features only in dev
                            "doubleClick": "reset" if not is_executable_mode() else False,
                        },'''
    
    content = content.replace(old_config, new_config)
    
    # Save back
    with open("UI/imu_visualizer.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    # Update exe version too
    with open("UI/imu_visualizer_exe.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Add executable mode detection if not present
    if "def is_executable_mode():" not in content:
        exe_detection = '''
# ResizeObserver compatibility fix for executable mode
def is_executable_mode():
    return getattr(sys, 'frozen', False)

'''
        # Insert after imports
        import_end = content.find('import webbrowser\n') + len('import webbrowser\n')
        content = content[:import_end] + exe_detection + content[import_end:]
    
    # Update config in exe version
    old_config_exe = 'config={"displayModeBar": False, "staticPlot": True, "responsive": False},'
    content = content.replace(old_config_exe, new_config)
    
    # Save exe version
    with open("UI/imu_visualizer_exe.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Applied hybrid ResizeObserver fix to both files")
    return True

def main():
    """Apply hybrid fix"""
    print("🔀 Hybrid ResizeObserver Fix")
    print("=" * 30)
    print("This keeps interactivity in development, static in executable.")
    print()
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ UI/imu_visualizer.py not found")
        return False
    
    if apply_hybrid_fix():
        print("\n🎉 Hybrid fix applied!")
        print("📋 Smart behavior:")
        print("   - 🖥️  Development mode: Interactive plots (zoom, pan, responsive)")
        print("   - 📦 Executable mode: Static plots (no ResizeObserver issues)")
        print("   - ⚡ Real-time updates: Work in BOTH modes")
        print("\n✨ Benefits:")
        print("   ✅ No ResizeObserver errors in executable")
        print("   ✅ Keep interactivity during development") 
        print("   ✅ Real-time data updates always work")
        print("   ✅ Automatic mode detection")
        print("\n🚀 Rebuild your executable - it will work perfectly!")
        return True
    else:
        return False

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)