# Offline IMU Data Processor

This script processes raw IMU data (from X-IMU3 microSD recordings) through the existing real-time algorithms to generate position tracking results offline.

## Features

- ✅ **Reuses existing algorithm code** from `device_listener/`
- ✅ **Processes all algorithms**: `real_time.py` and `real_time_new_alg.py`
- ✅ **Auto-discovers raw data** in `raw_data/` folder
- ✅ **Generates comparison results** for algorithm evaluation
- ✅ **Elegant design** - no code duplication

## Usage

### Process All Available Raw Data
```bash
python utils/offline_processor.py
```

### Process Specific File
```bash
python utils/offline_processor.py "path/to/Inertial.csv"
```

## Expected Folder Structure

```
raw_data/
├── 2025-08-05_14-01-32/
│   └── x-IMU3 673B2222 (microSD)/
│       ├── Inertial.csv          # Main input file
│       ├── Quaternion.csv
│       ├── HighGAccelerometer.csv
│       └── ...
└── another-session/
    └── another-device/
        └── Inertial.csv
```

## Output

Results are saved in `offline_results/` with descriptive names:
- `{session}_{device}_RealTime_positions.csv`
- `{session}_{device}_RealTimeNewAlg_positions.csv`

## Algorithm Comparison

The script allows you to compare algorithm performance on the same dataset:

| Algorithm | Motion Detection | Typical Output Size |
|-----------|------------------|-------------------|
| **RealTime** | Single threshold (9.0 m/s²) | Fewer position updates |
| **RealTimeNewAlg** | Dual thresholds (6.25/1.0 m/s²) + grace period | More granular tracking |

## How It Works

1. **Mock Message Objects**: Creates `MockInertialMessage` with same structure as ximu3 messages
2. **Algorithm Import**: Dynamically imports existing algorithm modules  
3. **State Reset**: Initializes algorithm globals (queues, AHRS, etc.)
4. **Data Pipeline**: Feeds CSV data through existing `inertial_callback` functions
5. **CSV Output**: Uses existing CSV writing functions for consistency

## Dependencies

- pandas (for CSV reading)
- numpy (used by algorithms)
- imufusion (AHRS processing)
- Existing algorithm modules in `device_listener/`

## Example Output

```csv
Time from start[s],X[m],Y[m],Z[m]
1.744391,0.0,0.0,0.0
3.896115,-0.0012327833078078965,0.0014611065191666949,0.000858257612982239
4.096044,0.0077771135115352295,0.04912364238530044,0.018739097942910902
```