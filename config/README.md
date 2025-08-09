# Air Navigator Configuration

This directory contains the external configuration file that allows you to customize the Air Navigator application without rebuilding the executable.

## Configuration File

**`config.json`** - Main configuration file with user-customizable settings.

## Configuration Categories

### 1. **Map Settings** (`map`)
- `image_path`: Path to GeoTIFF satellite image
- `reference_points`: UTM coordinates for Point A and Point B
- `preview`: Map preview panel dimensions
- `colors`: Colors for trajectory and reference points

### 2. **Algorithm Settings** (`algorithms`)
- `default`: Default algorithm to start with
- `max_live_data_points`: Maximum data points in memory

### 3. **Demo Mode** (`demo_mode`)
- `enabled`: Enable/disable demo mode
- `csv_path`: Path to demo CSV trajectory file  
- `playback_speed`: Speed multiplier for demo playback
- `loop_trajectory`: Whether to loop demo trajectory
- `update_interval_ms`: Update frequency for demo

### 4. **File Paths** (`paths`)
- `imu_positions_dir`: Directory for saving position data
- `offline_results_dir`: Directory for offline analysis results
- `raw_data_dir`: Directory for raw IMU data

### 5. **UI Settings** (`ui`)
- `server`: Host, port, debug mode
- `plot`: Default plot mode, height, arrow settings
- `navigation`: Auto-follow, window size, trail settings  
- `colors`: UI color scheme
- `intervals`: Update intervals for UI components

### 6. **Device Settings** (`device`)
- `connection`: USB/Bluetooth preferences, timeouts
- `sample_rates`: IMU data sampling frequencies
- `processing`: Processing parameters

### 7. **Data Settings** (`data`)
- `csv`: File naming patterns, column headers
- `processing`: Data loading and processing limits

## Usage

### For End Users (Built Executable)

1. **Initial Setup**: Copy `config.example.json` to `config.json` 
2. **Modify Settings**: Edit `config.json` to customize the application
3. **Restart Application**: Changes take effect on next startup
4. **Reset to Defaults**: Delete `config.json` to use built-in defaults

### For Developers (Source Code)

1. **Direct Edit**: Modify `config/config.json` in the project directory
2. **Restart Application**: Changes take effect on next startup

## Example Customizations

### Change Map and Reference Points
```json
{
  "map": {
    "image_path": "my_maps/custom_site.tif",
    "reference_points": {
      "point_a": {"x": 670100.0, "y": 3558200.0, "label": "Start"},
      "point_b": {"x": 670200.0, "y": 3558300.0, "label": "End"}
    }
  }
}
```

### Change Server Port
```json
{
  "ui": {
    "server": {
      "port": 9000
    }
  }
}
```

### Customize Demo Mode
```json
{
  "demo_mode": {
    "csv_path": "my_data/custom_trajectory.csv",
    "playback_speed": 2.0,
    "loop_trajectory": false
  }
}
```

## Path Resolution

- **Relative paths** are resolved relative to the directory containing `config.json`
- **Absolute paths** are used as-is
- When built as executable, paths are relative to the executable directory

## Validation

The configuration loader:
- Validates JSON syntax
- Provides helpful error messages for invalid JSON
- Falls back to built-in defaults for missing or invalid values
- Converts relative paths to absolute paths automatically

## Troubleshooting

**Config not loading?**
- Check that `config.json` is in the `config/` directory
- Verify JSON syntax using an online validator
- Check console output for error messages

**Paths not working?**  
- Use forward slashes (`/`) even on Windows
- Use relative paths for portability
- Check that referenced files exist

**Settings not applying?**
- Restart the application completely
- Check for typos in configuration keys
- Verify data types match expected values
