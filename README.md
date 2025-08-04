# Air Navigator – Real-Time Position Estimation with x-IMU3

This repository contains a **minimal real-time processing pipeline** that reads raw inertial data from an [x-IMU3](https://github.com/xioTechnologies/x-IMU3-Software) sensor, performs on-device attitude heading reference system (AHRS) fusion, integrates specific force to obtain velocity & position, and streams the resulting positions to CSV in real-time.

The core logic lives in [`real_time.py`](device_listener/real_time.py).  The script can be used as a standalone demo, a starting point for your own projects, or a reference for integrating x-IMU3 with Python data-processing stacks such as *NumPy* & *SciPy*.

> ℹ️  **Why another example?**  x-io Technologies provide official examples in the  
> [`Examples/Python`](https://github.com/xioTechnologies/x-IMU3-Software/tree/main/Examples/Python) directory of the upstream repository.  The version here is tailored for *Air Navigator* – it focuses on step-wise dead-reckoning and file logging, making it easy to prototype pedestrian navigation or activity-tracking algorithms.

---

## Table of Contents
1. Installation
2. Running the demo
3. Output format
4. How it works
5. Project structure
6. Troubleshooting

---

## 1&nbsp;· Installation

```bash
# 1. Clone the repository
$ git clone https://github.com/your-org/air-navigator.git
$ cd air-navigator

# 2. Create a virtual-env (recommended)
$ python -m venv .venv && source .venv/bin/activate

# 3. Install Python dependencies
$ pip install -r requirements.txt
```

`requirements.txt` lists the following runtime dependencies:

* `ximu3` – Python bindings for the x-IMU3 C API (installed from PyPI)
* `imufusion` – Open-source AHRS library by x-io Technologies
* `numpy`, `scipy` – numerical routines & interpolation

> **USB drivers**  
> On Windows you may need the *x-IMU3 USB* driver.  macOS & Linux work out of the box.

---

## 2&nbsp;· Running the demo

1. Connect an x-IMU3 via USB and power it on.
2. Run the script:

```bash
$ python real_time.py
```

3. The script automatically scans for USB devices (falls back to Bluetooth), opens the first one it finds, and begins logging.  When motion is detected, position estimates are appended to a time-stamped CSV file inside `IMU_positions_exp/`.

### Keyboard / Signal controls

| Action | Windows | macOS / Linux |
|--------|---------|---------------|
| Pause / resume recording | `Ctrl-Break` | `kill -USR1 <pid>` |
| Stop & exit | `Ctrl-C` | `Ctrl-C` or `kill -INT <pid>` |

Notes:
1. **Pause** keeps the device streaming but discards data until resumed.
2. **Stop** closes the connection, flushes the CSV file, and terminates the process.


---

## 3&nbsp;· Output format

CSV headline:

| Column | Description                        |
|--------|------------------------------------|
| `Time from start [s]` | Monotonic time, seconds since script start |
| `X [m]`, `Y [m]`, `Z [m]` | Position in **North-West-Up (NWU)** earth frame |

Example rows:

```
0.025,0.0031,-0.0022,0.0004
0.050,0.0060,-0.0039,0.0008
```

One row is written every ~0.2 s (5 Hz), controlled by the `for i in range(0, len(data), 80)` down-sampling step.

---

## 4&nbsp;· How it works (high-level)

1. **USB Connection** – The script discovers USB ports using `ximu3.PortScanner` and opens the first device.
2. **Callbacks** – Two listeners are registered:
   * `inertial_callback` processes each accelerometer/gyroscope packet (~400 Hz)
   * `quaternion_callback` is triggered at ~50 Hz
3. **AHRS Fusion** – Raw gyro data is bias-corrected with `imufusion.Offset`, then fused with the accelerometer in `imufusion.Ahrs.update_no_magnetometer` to obtain an orientation quaternion.
4. **Earth-frame acceleration** – The library provides `ahrs.earth_acceleration`, already compensated for gravity.
5. **Step segmentation** – The script detects motion using an acceleration magnitude threshold (3 m s⁻²).  Spans of motion are buffered in `main_queue`; still periods in `queue40`.
6. **Integration** – For each motion segment, linear acceleration is double-integrated:  
   `acc ⟶ velocity ⟶ position`, with a simple linear drift-removal scheme.
7. **Logging** – Positions are decimated to 5 Hz and queued.  The quaternion callback flushes the queue to disk.

---

## 5&nbsp;· Project structure

```
air-navigator/
├── real_time.py              # Main script
├── requirements.txt          # Python dependencies
├── IMU_positions_exp/        # Auto-created output folder
└── docs/
    └── real_time.md          # Detailed developer documentation
```

---

## 6&nbsp;· Troubleshooting & FAQ

* **"No USB connections available"** – Ensure the x-IMU3 is powered and the correct USB-C data cable is used.
* **Permission denied (Linux/macOS)** – Add the user to the *dialout* group or use `sudo`.
* **Drift or inaccurate position** – Pedestrian dead-reckoning from pure IMU data accumulates error quickly.  Consider Zero-Velocity Updates (ZUPT) or additional sensors.

---

## 7 · Live 3D IMU Trajectory Viewer

A lightweight web dashboard for real-time visualisation of the CSV files generated by `real_time.py`.

### 7.1 Files

| File | Purpose |
|------|---------|
| `imu_data_simulator.py` | **Viewer** – Dash + Plotly web app that plots the 3-D trajectory and auto-refreshes every 2 s. (Name historic: the roles are flipped.) |
| `imu_live_plot.py`      | **Simulator** – Appends random IMU-like rows to `IMU_positions_correction.csv` (handy for testing without hardware). |

### 7.2 Prerequisites

```bash
pip install dash plotly pandas
```

These are *optional*; core recording still works without them.

### 7.3 Quick start

1. Ensure a CSV called `IMU_positions_correction.csv` exists with header:
   ```csv
   Time from start[s],X[m],Y[m],Z[m]
   ```
   `real_time.py` can stream to this file, or run the simulator below.

2. In terminal 1 start the simulator (optional):
   ```bash
   python imu_live_plot.py
   ```
3. In terminal 2 launch the viewer:
   ```bash
   python imu_data_simulator.py
   ```
   Your default browser should open at <http://localhost:8050> showing a live-updating 3-D plot. The viewer preserves your zoom/rotation between refreshes.

---

## Acknowledgements

This project uses the excellent open-source libraries published by x-io Technologies under the MIT licence.
