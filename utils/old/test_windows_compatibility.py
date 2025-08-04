#!/usr/bin/env python3
"""
Test Windows compatibility for the quick build approach
"""

import os
import sys
import shutil
import glob

def test_python_discovery():
    """Test if we can find Python on this system"""
    print("🔍 Testing Python Discovery on Windows")
    print("=" * 40)
    
    print(f"Operating System: {os.name}")
    print(f"Platform: {sys.platform}")
    print()
    
    # Test the same logic as quick_build.py
    python_candidates = [
        shutil.which('py'),      # Windows Python Launcher
        shutil.which('python'),  # Standard Python
        shutil.which('python3'), # Alternative name
    ]
    
    print("🔍 PATH-based Python discovery:")
    for i, candidate in enumerate(python_candidates, 1):
        if candidate:
            print(f"  {i}. ✅ {candidate}")
            # Test if it actually works
            try:
                import subprocess
                result = subprocess.run([candidate, "--version"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    print(f"      Version: {result.stdout.strip()}")
                else:
                    print(f"      ❌ Failed to get version")
            except Exception as e:
                print(f"      ❌ Error testing: {e}")
        else:
            print(f"  {i}. ❌ Not found")
    
    # Test Windows-specific paths
    if os.name == 'nt':
        print("\n🔍 Windows-specific path discovery:")
        common_paths = [
            'C:/Python*/python.exe',
            'C:/Program Files/Python*/python.exe',
        ]
        
        username = os.getenv("USERNAME", "")
        if username:
            common_paths.append(f'C:/Users/{username}/AppData/Local/Programs/Python/Python*/python.exe')
        
        found_paths = []
        for pattern in common_paths:
            matches = glob.glob(pattern)
            found_paths.extend(matches)
        
        if found_paths:
            print(f"  Found {len(found_paths)} Python installations:")
            for path in found_paths:
                print(f"    ✅ {path}")
        else:
            print("  ❌ No Python installations found in common paths")
    
    # Find the best Python
    all_candidates = python_candidates + (found_paths if os.name == 'nt' else [])
    best_python = None
    for candidate in all_candidates:
        if candidate and os.path.exists(candidate):
            best_python = candidate
            break
    
    print(f"\n🎯 Best Python for subprocess: {best_python}")
    
    if best_python:
        print("✅ Quick build should work on this system!")
        return True
    else:
        print("❌ Quick build may have issues - no Python found")
        return False

def test_subprocess_interception():
    """Test if subprocess monkey patching would work"""
    print("\n🔍 Testing Subprocess Interception")
    print("=" * 35)
    
    import subprocess
    
    # Save original
    original_popen = subprocess.Popen
    
    # Test monkey patch
    calls_intercepted = []
    
    def test_popen(*args, **kwargs):
        calls_intercepted.append(args[0] if args else "No args")
        print(f"  Intercepted call: {args[0] if args else 'No args'}")
        # Don't actually run, just test interception
        class FakeProcess:
            def __init__(self):
                self.pid = 12345
        return FakeProcess()
    
    # Apply monkey patch
    subprocess.Popen = test_popen
    
    # Test with different call patterns
    test_calls = [
        ["IMU_Visualizer.exe", "script.py"],
        ["python", "script.py"],
        ["C:/path/to/IMU_Visualizer.exe", "arg1", "arg2"]
    ]
    
    for call in test_calls:
        try:
            subprocess.Popen(call)
        except:
            pass  # We expect this to not actually run
    
    # Restore original
    subprocess.Popen = original_popen
    
    print(f"✅ Intercepted {len(calls_intercepted)} calls")
    if len(calls_intercepted) == len(test_calls):
        print("✅ Monkey patching works correctly!")
        return True
    else:
        print("❌ Monkey patching may have issues")
        return False

def main():
    """Run all tests"""
    print("🧪 Windows Compatibility Test for Quick Build")
    print("=" * 50)
    print()
    
    python_ok = test_python_discovery()
    subprocess_ok = test_subprocess_interception()
    
    print("\n" + "=" * 50)
    if python_ok and subprocess_ok:
        print("🎉 QUICK BUILD SHOULD WORK ON WINDOWS!")
        print("✅ Python discovery: OK")
        print("✅ Subprocess interception: OK")
        print("\nRecommendation: Try 'python quick_build.py'")
    else:
        print("⚠️  QUICK BUILD MAY HAVE ISSUES")
        if not python_ok:
            print("❌ Python discovery failed")
            print("   Install Python and add to PATH")
        if not subprocess_ok:
            print("❌ Subprocess interception failed")
        print("\nRecommendation: Try 'python simple_build.py' instead")

if __name__ == "__main__":
    main()
    input("\nPress Enter to exit...")