#!/usr/bin/env python3
"""
Debug script to identify executable subprocess issues
"""

import sys
import os

def debug_executable_paths():
    """Debug what executable paths look like"""
    print("🔍 Executable Path Debug")
    print("=" * 30)
    
    print(f"sys.executable: {sys.executable}")
    print(f"Frozen mode: {getattr(sys, 'frozen', False)}")
    
    if hasattr(sys, '_MEIPASS'):
        print(f"Bundle directory: {sys._MEIPASS}")
    
    print(f"Current working directory: {os.getcwd()}")
    print(f"Script location: {__file__}")
    
    # Test finding Python
    import shutil
    python_paths = [
        shutil.which("python"),
        shutil.which("python3"),
        shutil.which("py"),
    ]
    
    print(f"\nPython interpreters found:")
    for i, path in enumerate(python_paths):
        if path:
            print(f"  {i+1}. {path}")
        else:
            print(f"  {i+1}. Not found")
    
    # Show what would happen with subprocess
    print(f"\nSubprocess call would be:")
    print(f"  OLD (broken): [{sys.executable}, 'script.py']")
    
    python_exe = next((p for p in python_paths if p), sys.executable)
    print(f"  NEW (fixed):  [{python_exe}, 'script.py']")

if __name__ == "__main__":
    debug_executable_paths()
    input("\nPress Enter to exit...")