#!/usr/bin/env python3
"""
Quick Algorithm Comparison

Simple script to quickly compare the latest algorithm results.
No command line arguments needed - just run it!
"""

import os
import sys
from pathlib import Path

# Add the utils directory to path so we can import compare_algorithms
sys.path.insert(0, str(Path(__file__).parent))

try:
    from compare_algorithms import find_latest_algorithm_files, load_and_process_data, create_comparison_plot
    import matplotlib.pyplot as plt
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("\nMissing required dependencies. Please install:")
    print("  pip install pandas numpy matplotlib")
    print("  or")
    print("  pip install -r utils/requirements.txt")
    print("\nIf you're getting module import errors, make sure you're running from the project root directory.")
    sys.exit(1)

def main():
    """Quick comparison with sensible defaults"""
    print("🚀 Quick IMU Algorithm Comparison")
    print("=" * 40)
    
    # Find latest files
    print("Searching for algorithm data files...")
    latest_files = find_latest_algorithm_files()
    
    if not latest_files:
        print("❌ No algorithm data files found!")
        print("\n💡 Tips:")
        print("  - Make sure you've run some experiments first")
        print("  - Check that IMU_positions_exp/ contains CSV files")
        print("  - Run this from the project root directory")
        return
    
    print(f"✅ Found {len(latest_files)} algorithm(s):")
    for algo, file_path in latest_files.items():
        print(f"  📊 {algo}: {file_path.name}")
    
    # Load data
    print("\nLoading data...")
    data_dict = {}
    for algo_name, file_path in latest_files.items():
        df = load_and_process_data(file_path)
        if df is not None and not df.empty:
            data_dict[algo_name] = df
            print(f"  ✅ {algo_name}: {len(df)} data points")
        else:
            print(f"  ❌ {algo_name}: Failed to load")
    
    if not data_dict:
        print("❌ No valid data could be loaded!")
        return
    
    if len(data_dict) == 1:
        print("⚠️  Only one algorithm found. Comparison works best with 2+ algorithms.")
    
    # Create plot
    print("\n🎨 Creating comparison plot...")
    try:
        # Show the plot interactively
        fig = create_comparison_plot(data_dict, output_file=None, figsize=(14, 10))
        
        # Also save a copy
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"algorithm_comparison_{timestamp}.png"
        fig.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"💾 Plot also saved as: {output_file}")
        
        plt.show()
        
    except Exception as e:
        print(f"❌ Error creating plot: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()