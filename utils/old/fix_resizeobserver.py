#!/usr/bin/env python3
"""
Fix ResizeObserver issues in IMU Visualizer executable

This script creates a ResizeObserver-compatible version of the visualizer
that works in executable environments where ResizeObserver may not be available.
"""

import os
import sys
from pathlib import Path

def create_resizeobserver_fix():
    """Create a version of the visualizer with ResizeObserver fixes"""
    print("🔧 Creating ResizeObserver-compatible visualizer...")
    
    # Read the original file
    with open("UI/imu_visualizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Add ResizeObserver polyfill and compatibility fixes
    resizeobserver_fix = '''
import sys
import os

# ResizeObserver compatibility for executable mode
EXECUTABLE_MODE = getattr(sys, 'frozen', False)

def get_graph_config(static_override=None):
    """Get graph configuration with ResizeObserver compatibility"""
    if static_override is not None:
        static_plot = static_override
    elif EXECUTABLE_MODE:
        # Force static plots in executable mode to avoid ResizeObserver issues
        static_plot = True
    else:
        # Interactive plots in development mode
        static_plot = False
    
    config = {
        "displayModeBar": False,
        "staticPlot": static_plot,
        "responsive": not static_plot,  # Disable responsive if static
        "toImageButtonOptions": {"format": "png", "filename": "imu_plot"},
        # Disable features that might use ResizeObserver
        "scrollZoom": not static_plot,
        "doubleClick": "reset" if not static_plot else False,
        "showTips": not static_plot,
        "showAxisDragHandles": False,
        "showAxisRangeEntryBoxes": False,
    }
    
    return config

def get_compatible_layout():
    """Get layout configuration that doesn't trigger ResizeObserver"""
    return {
        "height": 350,
        "width": None,  # Let CSS handle width
        "margin": dict(l=40, r=20, b=40, t=40),
        "plot_bgcolor": 'white',
        "paper_bgcolor": 'white',
        "autosize": not EXECUTABLE_MODE,  # Disable autosize in executable mode
    }

'''
    
    # Insert after imports
    import_end = content.find('import webbrowser\n') + len('import webbrowser\n')
    content = content[:import_end] + resizeobserver_fix + content[import_end:]
    
    # Replace historical graph configuration
    old_historical_graph = '''                    dcc.Graph(
                        figure=g, 
                        config={"displayModeBar": False, "staticPlot": True},  # Static for historical
                        style={"height": "350px"}
                    )'''
    
    new_historical_graph = '''                    dcc.Graph(
                        figure=g, 
                        config=get_graph_config(static_override=True),
                        style={"height": "350px", "width": "100%"}
                    )'''
    
    content = content.replace(old_historical_graph, new_historical_graph)
    
    # Replace live graph configuration
    old_live_graph = '''                    dcc.Graph(
                        figure=g, 
                        config={"displayModeBar": False, "staticPlot": False},
                        style={"height": "350px"}
                    )'''
    
    new_live_graph = '''                    dcc.Graph(
                        figure=g, 
                        config=get_graph_config(),
                        style={"height": "350px", "width": "100%"}
                    )'''
    
    content = content.replace(old_live_graph, new_live_graph)
    
    # Update layout configurations to use the compatible layout
    old_layout_update = '''            # Consistent layout for all graphs
            g.update_layout(
                height=350,
                margin=dict(l=40, r=20, b=40, t=40),
                plot_bgcolor='white',
                paper_bgcolor='white'
            )'''
    
    new_layout_update = '''            # Consistent layout for all graphs (ResizeObserver compatible)
            g.update_layout(**get_compatible_layout())'''
    
    content = content.replace(old_layout_update, new_layout_update)
    
    # Add JavaScript polyfill injection for ResizeObserver
    old_app_layout = '''app.layout = html.Div(
    ['''
    
    new_app_layout = '''# Add ResizeObserver polyfill for older browsers
app.index_string = """<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <script>
        // ResizeObserver polyfill for compatibility
        if (typeof ResizeObserver === 'undefined') {
            console.log('[IMU Visualizer] Adding ResizeObserver polyfill');
            window.ResizeObserver = class {
                constructor(callback) {
                    this.callback = callback;
                    this.elements = new Set();
                    this.rafId = null;
                }
                observe(element) {
                    this.elements.add(element);
                    this.scheduleCallback();
                }
                unobserve(element) {
                    this.elements.delete(element);
                }
                disconnect() {
                    this.elements.clear();
                    if (this.rafId) {
                        cancelAnimationFrame(this.rafId);
                    }
                }
                scheduleCallback() {
                    if (this.rafId) return;
                    this.rafId = requestAnimationFrame(() => {
                        this.rafId = null;
                        const entries = Array.from(this.elements).map(element => ({
                            target: element,
                            contentRect: element.getBoundingClientRect()
                        }));
                        this.callback(entries);
                    });
                }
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
    
    # Save the fixed version
    with open("UI/imu_visualizer_fixed.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("✅ Created UI/imu_visualizer_fixed.py with ResizeObserver fixes")
    return True

def update_build_scripts():
    """Update build scripts to use the fixed visualizer"""
    print("🔧 Updating build scripts to use fixed visualizer...")
    
    # Update simple_build.py
    try:
        with open("simple_build.py", "r") as f:
            content = f.read()
        
        content = content.replace(
            '"UI/imu_visualizer_exe.py"',
            '"UI/imu_visualizer_fixed.py"'
        )
        content = content.replace(
            "'UI/imu_visualizer_exe.py'",
            "'UI/imu_visualizer_fixed.py'"
        )
        
        with open("simple_build.py", "w") as f:
            f.write(content)
        
        print("✅ Updated simple_build.py")
    except Exception as e:
        print(f"⚠️ Could not update simple_build.py: {e}")
    
    # Update quick_build.py 
    try:
        with open("quick_build.py", "r") as f:
            content = f.read()
        
        # Update the import in wrapper
        content = content.replace(
            'from imu_visualizer import app',
            'from imu_visualizer_fixed import app'
        )
        content = content.replace(
            "'imu_visualizer.py'",
            "'imu_visualizer_fixed.py'"
        )
        
        with open("quick_build.py", "w") as f:
            f.write(content)
        
        print("✅ Updated quick_build.py")
    except Exception as e:
        print(f"⚠️ Could not update quick_build.py: {e}")
    
    # Update windows_build.py
    try:
        with open("windows_build.py", "r") as f:
            content = f.read()
        
        content = content.replace(
            '"UI/imu_visualizer_windows.py"',
            '"UI/imu_visualizer_fixed.py"'
        )
        
        with open("windows_build.py", "w") as f:
            f.write(content)
        
        print("✅ Updated windows_build.py")
    except Exception as e:
        print(f"⚠️ Could not update windows_build.py: {e}")

def main():
    """Main fix process"""
    print("🔧 IMU Visualizer - ResizeObserver Fix")
    print("=" * 40)
    print("This fixes ResizeObserver compatibility issues in executables.")
    print()
    
    if not Path("UI/imu_visualizer.py").exists():
        print("❌ UI/imu_visualizer.py not found")
        print("   Please run from project root directory")
        return False
    
    # Create the fixed version
    if not create_resizeobserver_fix():
        return False
    
    # Update build scripts
    update_build_scripts()
    
    print("\n🎉 ResizeObserver fixes applied!")
    print("✅ Created ResizeObserver-compatible visualizer")
    print("✅ Updated build scripts")
    print("\n📋 What was fixed:")
    print("   - Added ResizeObserver JavaScript polyfill")
    print("   - Disabled responsive features in executable mode")
    print("   - Made graphs static when running as .exe")
    print("   - Added browser compatibility layer")
    print("\n🚀 Now rebuild your executable:")
    print("   python simple_build.py")
    print("   python quick_build.py")
    print("   python windows_build.py")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)