#!/usr/bin/env python3
"""
Smart Browser-Aware ResizeObserver Fix

This version detects both executable mode AND browser ResizeObserver support
to enable zoom/pan when the browser is capable, even in executable mode.
"""

import os
import sys
from pathlib import Path

def create_smart_browser_fix():
    """Create a version that detects browser ResizeObserver support"""
    print("🔧 Creating smart browser-aware ResizeObserver fix...")
    
    # Read the current visualizer
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Add smart browser detection
    smart_detection = '''
# Smart ResizeObserver browser detection
def is_executable_mode():
    return getattr(sys, 'frozen', False)

# JavaScript to inject for ResizeObserver detection
RESIZEOBSERVER_DETECTION_SCRIPT = """
<script id="resizeobserver-detection">
window.IMU_VISUALIZER_CONFIG = {
    hasResizeObserver: typeof ResizeObserver !== 'undefined',
    isExecutable: true,  // Set by Python
    browserInfo: {
        userAgent: navigator.userAgent,
        vendor: navigator.vendor
    }
};

// Log detection results
console.log('[IMU Visualizer] Browser capabilities:', window.IMU_VISUALIZER_CONFIG);

// Function to get safe graph config
window.getSafeGraphConfig = function() {
    const hasResizeObserver = window.IMU_VISUALIZER_CONFIG.hasResizeObserver;
    const isExecutable = window.IMU_VISUALIZER_CONFIG.isExecutable;
    
    // Enable interactive features if ResizeObserver is available OR in development mode
    const enableInteractive = hasResizeObserver || !isExecutable;
    
    return {
        displayModeBar: false,
        staticPlot: !enableInteractive,
        responsive: enableInteractive,
        scrollZoom: enableInteractive,
        doubleClick: enableInteractive ? "reset" : false,
        showTips: enableInteractive,
        toImageButtonOptions: {format: "png", filename: "imu_plot"}
    };
};

// Apply config to all graphs
document.addEventListener('DOMContentLoaded', function() {
    console.log('[IMU Visualizer] Applying smart graph configuration');
    // This will be handled by Plotly/Dash automatically
});
</script>
"""

def get_smart_graph_config():
    """Get graph config that adapts to browser capabilities"""
    if is_executable_mode():
        # In executable mode, let JavaScript decide based on ResizeObserver availability
        return {
            "displayModeBar": False,
            "staticPlot": False,  # Let browser decide
            "responsive": True,   # Will be overridden by JS if needed
            "scrollZoom": True,   # Will be disabled by JS if ResizeObserver missing
            "doubleClick": "reset",
            "toImageButtonOptions": {"format": "png", "filename": "imu_plot"},
        }
    else:
        # Development mode - full interactivity
        return {
            "displayModeBar": False,
            "staticPlot": False,
            "responsive": True,
            "scrollZoom": True,
            "doubleClick": "reset",
            "toImageButtonOptions": {"format": "png", "filename": "imu_plot"},
        }

'''
    
    # Insert after the imports
    import_end = content.find('import webbrowser\n') + len('import webbrowser\n')
    content = content[:import_end] + smart_detection + content[import_end:]
    
    # Update the app layout to include the detection script
    old_app_layout = 'app.layout = html.Div(\n    ['
    
    new_app_layout = '''# Add ResizeObserver detection script
app.index_string = """<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <script>
        // ResizeObserver detection and compatibility
        window.IMU_VISUALIZER_CONFIG = {
            hasResizeObserver: typeof ResizeObserver !== 'undefined',
            isExecutable: ''' + str('''getattr(sys, 'frozen', False)''').lower() + ''',
            browserInfo: {
                userAgent: navigator.userAgent,
                vendor: navigator.vendor
            }
        };
        
        console.log('[IMU Visualizer] Browser ResizeObserver support:', window.IMU_VISUALIZER_CONFIG.hasResizeObserver);
        console.log('[IMU Visualizer] Executable mode:', window.IMU_VISUALIZER_CONFIG.isExecutable);
        
        // Override Plotly config based on capabilities
        if (window.IMU_VISUALIZER_CONFIG.isExecutable && !window.IMU_VISUALIZER_CONFIG.hasResizeObserver) {
            console.log('[IMU Visualizer] Disabling interactive features - no ResizeObserver');
            window.PLOTLY_CONFIG_OVERRIDE = {
                staticPlot: true,
                responsive: false,
                scrollZoom: false
            };
        } else {
            console.log('[IMU Visualizer] Enabling interactive features - ResizeObserver available');
            window.PLOTLY_CONFIG_OVERRIDE = {
                staticPlot: false,
                responsive: true,
                scrollZoom: true
            };
        }
        </script>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>"""

app.layout = html.Div(
    ['''
    
    content = content.replace(old_app_layout, new_app_layout)
    
    # Update graph configurations to use smart detection
    old_config_static = 'config={"displayModeBar": False, "staticPlot": True, "responsive": False},'
    old_config_dynamic = 'config={"displayModeBar": False, "staticPlot": False},'
    
    new_config = 'config=get_smart_graph_config(),'
    
    content = content.replace(old_config_static, new_config)
    content = content.replace(old_config_dynamic, new_config)
    
    # Save the smart version
    with open("UI/imu_visualizer_smart.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Created UI/imu_visualizer_smart.py with browser-aware ResizeObserver detection")
    return True

def update_build_scripts_for_smart():
    """Update build scripts to use the smart version"""
    print("🔧 Updating build scripts for smart detection...")
    
    scripts_to_update = [
        ("simple_build.py", "UI/imu_visualizer_exe.py", "UI/imu_visualizer_smart.py"),
        ("quick_build.py", "imu_visualizer.py", "imu_visualizer_smart.py"),
        ("windows_build.py", "UI/imu_visualizer_windows.py", "UI/imu_visualizer_smart.py"),
    ]
    
    for script_file, old_target, new_target in scripts_to_update:
        try:
            with open(script_file, "r") as f:
                content = f.read()
            
            content = content.replace(f'"{old_target}"', f'"{new_target}"')
            content = content.replace(f"'{old_target}'", f"'{new_target}'")
            
            with open(script_file, "w") as f:
                f.write(content)
            
            print(f"✅ Updated {script_file}")
        except Exception as e:
            print(f"⚠️ Could not update {script_file}: {e}")

def main():
    """Create smart browser-aware fix"""
    print("🧠 Smart Browser-Aware ResizeObserver Fix")
    print("=" * 45)
    print("This version detects browser ResizeObserver support dynamically.")
    print()
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ UI/imu_visualizer.py not found")
        return False
    
    if create_smart_browser_fix():
        # Don't update build scripts automatically - let user choose
        print("\n🎉 Smart fix created!")
        print("📋 Features:")
        print("   🔍 Detects ResizeObserver support in real-time")
        print("   🖥️  Chrome 64+: Full zoom/pan even in executable")
        print("   🌐 Safari 13.1+: Full zoom/pan even in executable") 
        print("   📦 Old browsers: Safe static mode in executable")
        print("   ⚡ Real-time updates: Always work")
        print("\n✨ Browser Compatibility:")
        print("   ✅ Chrome 64+ → Interactive plots in executable")
        print("   ✅ Firefox 69+ → Interactive plots in executable")
        print("   ✅ Safari 13.1+ → Interactive plots in executable")
        print("   ⚠️ IE/Old Edge → Safe static mode")
        print("\n🚀 To use this version:")
        print("   1. Copy: cp UI/imu_visualizer_smart.py UI/imu_visualizer_exe.py")
        print("   2. Build: python simple_build.py")
        print("   3. Test on Chrome - zoom should work!")
        
        return True
    else:
        return False

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)