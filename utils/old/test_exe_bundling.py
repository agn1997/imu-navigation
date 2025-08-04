#!/usr/bin/env python3
"""
Test script to verify executable bundling works correctly
"""

import sys
import os
import pathlib

def test_bundled_files():
    """Test if we can access bundled files"""
    print("🧪 Testing Executable Bundling")
    print("=" * 40)
    
    # Check if we're in a PyInstaller bundle
    is_frozen = getattr(sys, 'frozen', False)
    print(f"Frozen (exe) mode: {is_frozen}")
    
    if is_frozen:
        print(f"Bundle directory (_MEIPASS): {sys._MEIPASS}")
        
        # Check device_listener files
        bundled_dir = os.path.join(sys._MEIPASS, "device_listener")
        print(f"\nBundled device_listener dir: {bundled_dir}")
        print(f"Directory exists: {os.path.exists(bundled_dir)}")
        
        if os.path.exists(bundled_dir):
            files = os.listdir(bundled_dir)
            print(f"Files in bundled dir: {files}")
            
            # Look for algorithm files
            algorithms = []
            for filename in files:
                if filename.startswith("real_time") and filename.endswith(".py"):
                    if "broker" not in filename and "opt" not in filename:
                        algorithms.append(filename)
            
            print(f"Algorithm files found: {algorithms}")
            
            # Test reading one of the files
            if algorithms:
                test_file = os.path.join(bundled_dir, algorithms[0])
                try:
                    with open(test_file, 'r') as f:
                        first_line = f.readline()
                    print(f"✅ Successfully read {algorithms[0]}")
                    print(f"   First line: {first_line.strip()}")
                except Exception as e:
                    print(f"❌ Failed to read {algorithms[0]}: {e}")
        else:
            print("❌ Bundled device_listener directory not found!")
    else:
        # Development mode
        print("Running in development mode")
        device_listener_dir = pathlib.Path("device_listener")
        
        if device_listener_dir.exists():
            py_files = list(device_listener_dir.glob("*.py"))
            print(f"Python files in device_listener/: {[f.name for f in py_files]}")
            
            algorithms = [f for f in py_files if f.name.startswith("real_time") and "broker" not in f.name and "opt" not in f.name]
            print(f"Algorithm files: {[f.name for f in algorithms]}")
        else:
            print("❌ device_listener directory not found!")

if __name__ == "__main__":
    test_bundled_files()
    input("\nPress Enter to exit...")