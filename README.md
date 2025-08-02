# 📡 Live 3D IMU Trajectory Viewer

This project provides a live 3D visualization of IMU position data using Plotly and Dash. It includes:

- A **live-updating web application** that displays the 3D trajectory (`imu_live_plot.py`)
- A **data simulator** that appends new random IMU points to a CSV file (`imu_data_simulator.py`)

---

## 📁 Files

### 1. `imu_live_plot.py`

- Reads position data (`X[m]`, `Y[m]`, `Z[m]`) from a CSV file.
- Displays a 3D Plotly graph inside a Dash web app.
- Updates every 2 seconds without resetting the view (zoom/rotation is preserved).
- Automatically opens the browser window on startup.

### 2. `imu_data_simulator.py`

- Continuously appends new IMU-like data to the CSV file every 1.5 seconds.
- Values are randomized for demonstration purposes.

---

## 🚀 How to Run

### 1. Install Dependencies

```bash
pip install dash plotly pandas
```

### 2. Place Initial CSV

Create or use an initial file named:

```
IMU_positions_correction.csv
```

With the following header:

```
Time from start[s],X[m],Y[m],Z[m]
```

You may add a few example rows or let the simulator generate them.

### 3. Run the Data Simulator

In one terminal:

```bash
python imu_data_simulator.py
```

This will keep adding new rows to the CSV.

### 4. Run the Dash Viewer

In a second terminal:

```bash
python imu_live_plot.py
```

Your browser should open automatically to:

```
http://localhost:8050
```

---

## 📷 Screenshot

![3D Live IMU Plot Example](preview.png)

---

## 💡 Notes

- The simulator uses random numbers; feel free to replace it with real sensor input.
- The viewer preserves your zoom/angle settings during refresh.
- You can modify the update rate via the `dcc.Interval` component in the Dash app.

---

## 🛠 Built With

- [Dash](https://dash.plotly.com/)
- [Plotly](https://plotly.com/python/)
- [Pandas](https://pandas.pydata.org/)
- Python 3.7+

---

## 📜 License

MIT License
