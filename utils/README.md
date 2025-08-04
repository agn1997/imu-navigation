# Utils - Analysis Tools

This folder contains utility scripts for analyzing IMU algorithm results.

## Scripts

### 🚀 `quick_compare.py` - Simple Comparison
**Easiest way to compare algorithms!**

```bash
# Just run it - no arguments needed
python utils/quick_compare.py
```

Features:
- Automatically finds latest algorithm data
- Shows interactive plot + saves PNG
- High-resolution 2D trajectory comparison
- Speed analysis with slow-walking detection
- Statistics panel

### 🔧 `compare_algorithms.py` - Advanced Comparison
**Full-featured comparison tool with options**

```bash
# Basic usage
python utils/compare_algorithms.py

# Save to specific file
python utils/compare_algorithms.py -o my_comparison.png

# High DPI for publications
python utils/compare_algorithms.py --dpi 300 --figsize 20 15

# Adjust slow walking detection sensitivity
python utils/compare_algorithms.py --slow-threshold 30
```

Options:
- `--output`, `-o`: Output file path
- `--dpi`: Plot resolution (default: 150)
- `--figsize`: Figure size in inches (default: 16 12)
- `--slow-threshold`: Percentile for slow walking detection (default: 25)

## Installation

Install required packages:

```bash
pip install -r utils/requirements.txt
```

Or manually:
```bash
pip install pandas numpy matplotlib
```

## What the Scripts Do

### Data Processing
1. **Find Latest Files**: Automatically locates the most recent CSV files from each algorithm
2. **Load Data**: Reads position data (`Time`, `X`, `Y`, `Z`)
3. **Calculate Speed**: Computes 2D velocity between consecutive points
4. **Detect Slow Segments**: Identifies slow walking parts (bottom 25% of speeds)

### Visualization Features
- **2D Trajectory Plot**: Shows path taken by each algorithm
- **Color Coding**: Different colors for each algorithm (blue/orange)
- **Slow Walking Highlights**: Special light-colored scatter markers for segments in bottom 25% of speeds
- **Start/End Markers**: Circle (start) and square (end) markers with black borders
- **Speed Profiles**: Individual time series plots showing speed over time for each algorithm
- **Threshold Lines**: Dashed lines showing slow walking speed thresholds
- **Statistics Panel**: Comprehensive metrics comparison table

### Slow Walking Detection
The tool automatically identifies slow walking segments by:
1. **Calculating 2D speed** between consecutive position points
2. **Setting threshold** at 25th percentile of all speeds (customizable)
3. **Highlighting segments** where speed falls below this threshold
4. **Color coding** slow segments with lighter colors and scatter markers
5. **Reporting percentage** of time spent in slow walking mode

This helps identify:
- 🔍 **Algorithm accuracy issues** during slow movements
- 📊 **Performance differences** between algorithms
- 🚶 **Movement pattern analysis** and walking behavior
- ⚡ **Speed consistency** across different motion types

### Output Metrics
- Total distance traveled
- Total time elapsed
- Average and maximum speeds
- Percentage of time spent walking slowly
- Number of data points collected

## Example Output

The scripts generate a comprehensive comparison showing:
- Side-by-side algorithm trajectories
- Speed analysis over time
- Statistical comparison
- Visual highlighting of performance differences

Perfect for:
- 📊 Algorithm performance comparison
- 🔍 Identifying problematic segments
- 📈 Speed analysis and optimization
- 📋 Generating reports and documentation

## Troubleshooting

**No data files found?**
- Make sure you've run experiments first
- Check that `IMU_positions_exp/` contains CSV files
- Run from project root directory

**Import errors?**
- Install requirements: `pip install -r utils/requirements.txt`
- Make sure you're using Python 3.6+

**Empty plots?**
- Check that CSV files contain valid position data
- Verify algorithms completed successfully
- Look for error messages in console output