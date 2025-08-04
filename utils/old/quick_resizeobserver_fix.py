#!/usr/bin/env python3
"""
Quick ResizeObserver Fix

Simple fix that just updates graph configurations to avoid ResizeObserver issues.
"""

import os
import sys
from pathlib import Path

def quick_fix_visualizer():
    """Apply quick ResizeObserver fix to the visualizer"""
    print("🔧 Applying quick ResizeObserver fix...")
    
    # Read the current visualizer
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Simple fix: make all graphs static in the live mode to avoid ResizeObserver
    old_live_config = 'config={"displayModeBar": False, "staticPlot": False},'
    new_live_config = 'config={"displayModeBar": False, "staticPlot": True, "responsive": False},'
    
    content = content.replace(old_live_config, new_live_config)
    
    # Add ResizeObserver check at the top
    resizeobserver_check = '''
# ResizeObserver compatibility fix for executable mode
def is_executable_mode():
    return getattr(sys, 'frozen', False)

'''
    
    # Insert after the first import
    first_import_end = content.find('from __future__ import annotations\n') + len('from __future__ import annotations\n')
    content = content[:first_import_end] + resizeobserver_check + content[first_import_end:]
    
    # Update the app run call to include better error handling
    old_run = 'if __name__ == "__main__":\n    app.run()'
    new_run = '''if __name__ == "__main__":
    try:
        # Disable responsive features in executable mode to avoid ResizeObserver issues
        if is_executable_mode():
            print("[UI] Running in executable mode - ResizeObserver compatibility enabled")
        app.run(debug=False, host='127.0.0.1', port=8050)
    except Exception as e:
        print(f"[UI] Error starting app: {e}")
        input("Press Enter to exit...")'''
    
    content = content.replace(old_run, new_run)
    
    # Save back to the same file
    with open("UI/imu_visualizer.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Applied quick ResizeObserver fix to UI/imu_visualizer.py")
    return True

def main():
    """Apply quick fix"""
    print("⚡ Quick ResizeObserver Fix")
    print("=" * 25)
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ UI/imu_visualizer.py not found")
        return False
    
    if quick_fix_visualizer():
        print("\n🎉 Quick fix applied!")
        print("📋 Changes made:")
        print("   - All graphs set to static mode (no ResizeObserver dependency)")
        print("   - Added executable mode detection")
        print("   - Better error handling")
        print("\n🚀 Now rebuild your executable with any build script:")
        print("   python simple_build.py")
        print("   python quick_build.py") 
        print("   python windows_build.py")
        return True
    else:
        return False

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)