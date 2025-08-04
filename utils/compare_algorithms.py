#!/usr/bin/env python3
"""
High-Resolution Algorithm Comparison Tool

Loads the latest CSV files from shared algorithms and creates a detailed 2D comparison
with speed analysis and slow-walking segment detection.
"""

import pathlib
import glob
import os
from datetime import datetime
import argparse

try:
    import pandas as pd
    import numpy as np
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    from matplotlib.colors import LinearSegmentedColormap
except ImportError as e:
    print(f"❌ Missing required dependency: {e}")
    print("\nPlease install required packages:")
    print("  pip install pandas numpy matplotlib")
    print("  or")
    print("  pip install -r utils/requirements.txt")
    exit(1)


def find_latest_algorithm_files():
    """Find the most recent CSV files for each shared algorithm"""
    
    # Try multiple possible locations for data files
    search_dirs = [
        pathlib.Path("../IMU_positions_exp"),
        pathlib.Path("IMU_positions_exp"),
        pathlib.Path("."),
    ]
    
    algorithms = ["real_time_shared", "real_time_new_alg_shared"]
    latest_files = {}
    
    for search_dir in search_dirs:
        if not search_dir.exists():
            continue
            
        for algo in algorithms:
            # Look for files with this algorithm's tag
            patterns = [f"{algo}_IMU_positions_*.csv"]
            
            # Also check for files without the "_shared" suffix for backward compatibility
            if "_shared" in algo:
                base_algo = algo.replace("_shared", "")
                patterns.append(f"{base_algo}_IMU_positions_*.csv")
            
            latest_file = None
            latest_mtime = 0
            
            for pattern in patterns:
                try:
                    matching_files = list(search_dir.glob(pattern))
                    for file in matching_files:
                        try:
                            mtime = file.stat().st_mtime
                            if mtime > latest_mtime:
                                latest_file = file
                                latest_mtime = mtime
                        except OSError:
                            continue
                except (OSError, PermissionError):
                    continue
            
            if latest_file and algo not in latest_files:
                latest_files[algo] = latest_file
                print(f"Found data for {algo}: {latest_file}")
    
    return latest_files


def load_and_process_data(file_path):
    """Load CSV data and calculate velocities"""
    try:
        df = pd.read_csv(file_path)
        
        # Ensure we have the required columns
        required_cols = ['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]']
        if not all(col in df.columns for col in required_cols):
            print(f"Warning: Missing required columns in {file_path}")
            return None
            
        # Calculate velocities and speeds
        df = df.copy()
        
        # Calculate time differences
        dt = df['Time from start[s]'].diff()
        
        # Calculate position differences
        dx = df['X[m]'].diff()
        dy = df['Y[m]'].diff()
        dz = df['Z[m]'].diff()
        
        # Calculate 2D and 3D distances
        dist_2d = np.sqrt(dx**2 + dy**2)
        dist_3d = np.sqrt(dx**2 + dy**2 + dz**2)
        
        # Calculate speeds (avoid division by zero)
        speed_2d = np.where(dt > 0, dist_2d / dt, 0)
        speed_3d = np.where(dt > 0, dist_3d / dt, 0)
        
        # Add calculated values to dataframe
        df['speed_2d'] = speed_2d
        df['speed_3d'] = speed_3d
        df['dt'] = dt
        
        # Remove the first row (has NaN values from diff)
        df = df.iloc[1:].reset_index(drop=True)
        
        return df
        
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return None


def detect_slow_segments(df, speed_threshold_percentile=25):
    """Detect slow walking segments based on speed percentiles"""
    if df is None or df.empty:
        return df
        
    # Calculate speed threshold (bottom 25% by default)
    speed_threshold = np.percentile(df['speed_2d'], speed_threshold_percentile)
    
    # Mark slow segments
    df['is_slow'] = df['speed_2d'] <= speed_threshold
    
    return df, speed_threshold


def create_comparison_plot(data_dict, output_file=None, figsize=(16, 12), dpi=150):
    """Create high-resolution comparison plot"""
    
    # Set up the figure with subplots
    fig = plt.figure(figsize=figsize, dpi=dpi)
    gs = fig.add_gridspec(3, 2, height_ratios=[2, 1, 1], width_ratios=[3, 1])
    
    # Main trajectory plot
    ax_main = fig.add_subplot(gs[0, :])
    
    # Speed plots
    ax_speed1 = fig.add_subplot(gs[1, 0])
    ax_speed2 = fig.add_subplot(gs[2, 0])
    
    # Statistics panel
    ax_stats = fig.add_subplot(gs[1:, 1])
    ax_stats.axis('off')
    
    # Color scheme
    colors = ['#1f77b4', '#ff7f0e']  # Blue and Orange
    slow_colors = ['#87CEEB', '#FFE4B5']  # Light blue and light orange
    
    algorithm_names = list(data_dict.keys())
    stats_text = []
    
    for i, (algo_name, df) in enumerate(data_dict.items()):
        if df is None or df.empty:
            continue
            
        # Process data
        df, speed_threshold = detect_slow_segments(df)
        
        # Main trajectory plot
        x, y = df['X[m]'], df['Y[m]']
        
        # Plot normal speed segments
        normal_mask = ~df['is_slow']
        if normal_mask.any():
            ax_main.plot(x[normal_mask], y[normal_mask], 
                        color=colors[i], linewidth=2, 
                        label=f'{algo_name.replace("_", " ").title()} (Normal Speed)',
                        alpha=0.8)
        
        # Plot slow segments with different style
        slow_mask = df['is_slow']
        if slow_mask.any():
            ax_main.scatter(x[slow_mask], y[slow_mask], 
                           color=slow_colors[i], s=30, 
                           label=f'{algo_name.replace("_", " ").title()} (Slow Walking)',
                           alpha=0.9, edgecolors=colors[i], linewidths=1)
        
        # Add start and end markers
        ax_main.scatter(x.iloc[0], y.iloc[0], color=colors[i], s=100, 
                       marker='o', edgecolors='black', linewidths=2, 
                       label=f'{algo_name.replace("_", " ").title()} Start')
        ax_main.scatter(x.iloc[-1], y.iloc[-1], color=colors[i], s=100, 
                       marker='s', edgecolors='black', linewidths=2,
                       label=f'{algo_name.replace("_", " ").title()} End')
        
        # Speed plot
        ax_speed = ax_speed1 if i == 0 else ax_speed2
        time_vals = df['Time from start[s]']
        
        # Plot speed with color coding
        ax_speed.plot(time_vals, df['speed_2d'], color=colors[i], linewidth=1.5, alpha=0.7)
        ax_speed.fill_between(time_vals, df['speed_2d'], 
                             where=df['is_slow'], color=slow_colors[i], alpha=0.5,
                             label='Slow Walking')
        ax_speed.axhline(y=speed_threshold, color=colors[i], linestyle='--', alpha=0.7,
                        label=f'Slow Threshold ({speed_threshold:.3f} m/s)')
        
        ax_speed.set_title(f'{algo_name.replace("_", " ").title()} - Speed Profile')
        ax_speed.set_xlabel('Time (s)')
        ax_speed.set_ylabel('Speed (m/s)')
        ax_speed.grid(True, alpha=0.3)
        ax_speed.legend(fontsize=8)
        
        # Calculate statistics
        total_distance = np.sum(np.sqrt(df['X[m]'].diff()**2 + df['Y[m]'].diff()**2))
        total_time = df['Time from start[s]'].iloc[-1] - df['Time from start[s]'].iloc[0]
        avg_speed = np.mean(df['speed_2d'])
        max_speed = np.max(df['speed_2d'])
        slow_percentage = np.mean(df['is_slow']) * 100
        
        stats_text.append(f"{algo_name.replace('_', ' ').title()}:")
        stats_text.append(f"  Total Distance: {total_distance:.2f} m")
        stats_text.append(f"  Total Time: {total_time:.1f} s")
        stats_text.append(f"  Avg Speed: {avg_speed:.3f} m/s")
        stats_text.append(f"  Max Speed: {max_speed:.3f} m/s")
        stats_text.append(f"  Slow Walking: {slow_percentage:.1f}%")
        stats_text.append(f"  Data Points: {len(df)}")
        stats_text.append("")
    
    # Configure main plot
    ax_main.set_xlabel('X Position (m)')
    ax_main.set_ylabel('Y Position (m)')
    ax_main.set_title('IMU Algorithm Comparison - 2D Trajectory with Speed Analysis', 
                     fontsize=16, fontweight='bold')
    ax_main.grid(True, alpha=0.3)
    ax_main.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax_main.set_aspect('equal', adjustable='box')
    
    # Add statistics text
    stats_text.insert(0, "Statistics:")
    stats_text.insert(1, "=" * 20)
    ax_stats.text(0.05, 0.95, '\n'.join(stats_text), transform=ax_stats.transAxes,
                 fontsize=10, verticalalignment='top', fontfamily='monospace',
                 bbox=dict(boxstyle="round,pad=0.5", facecolor="lightgray", alpha=0.8))
    
    # Add metadata
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fig.suptitle(f'Generated on {timestamp}', fontsize=10, y=0.02)
    
    plt.tight_layout()
    
    # Save or show
    if output_file:
        plt.savefig(output_file, dpi=dpi, bbox_inches='tight')
        print(f"Plot saved to: {output_file}")
    else:
        plt.show()
    
    return fig


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Compare IMU algorithms with speed analysis')
    parser.add_argument('--output', '-o', help='Output file path (default: show plot)')
    parser.add_argument('--dpi', type=int, default=150, help='Plot DPI (default: 150)')
    parser.add_argument('--figsize', nargs=2, type=float, default=[16, 12], 
                       help='Figure size in inches (default: 16 12)')
    parser.add_argument('--slow-threshold', type=float, default=25,
                       help='Slow walking percentile threshold (default: 25)')
    
    args = parser.parse_args()
    
    print("IMU Algorithm Comparison Tool")
    print("=" * 40)
    
    # Find latest files
    print("Searching for algorithm data files...")
    latest_files = find_latest_algorithm_files()
    
    if not latest_files:
        print("❌ No algorithm data files found!")
        print("Make sure you have run some experiments first.")
        return
    
    print(f"✅ Found {len(latest_files)} algorithm(s)")
    
    # Load and process data
    data_dict = {}
    for algo_name, file_path in latest_files.items():
        print(f"Loading {algo_name}...")
        df = load_and_process_data(file_path)
        if df is not None:
            data_dict[algo_name] = df
            print(f"  ✅ Loaded {len(df)} data points")
        else:
            print(f"  ❌ Failed to load data")
    
    if not data_dict:
        print("❌ No valid data could be loaded!")
        return
    
    # Create visualization
    print("Creating comparison plot...")
    
    # Generate default output filename if not specified
    output_file = args.output
    if not output_file:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"algorithm_comparison_{timestamp}.png"
    
    try:
        fig = create_comparison_plot(
            data_dict, 
            output_file=output_file,
            figsize=args.figsize,
            dpi=args.dpi
        )
        print("✅ Comparison plot created successfully!")
        
    except Exception as e:
        print(f"❌ Error creating plot: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()