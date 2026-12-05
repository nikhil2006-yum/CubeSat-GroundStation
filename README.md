# ORBIT LINK — CubeSat Ground Station

PySide6 dashboard for telemetry monitoring, packet validation, command/control, simulation, history and CSV export.

## Run

1. Create and activate a Python virtual environment.
2. Install dependencies:

    pip install -r requirements.txt

3. From the repository root, launch the dashboard:

    python src/main.py

The module src/cubesat_ground_station/app.py is only a starter placeholder, not the dashboard entry point.

## Modes

- **Simulation:** retains simulated temperature, humidity, pressure, battery, accelerometer and gyroscope telemetry.
- **Live hardware:** reads serial frames from the Blue Pill/HC-05 bridge. The current sensor set reports DS18B20 temperature, INA219 voltage/current and MPU6050 acceleration/gyroscope. Humidity and pressure are unavailable and shown as N/A.
- Only one telemetry source is active at a time. Connecting hardware stops simulation; starting simulation closes serial; disconnect stops both.

The hardware firmware must follow docs/communication_protocol.md exactly. The ground station expects a 23-byte complete hardware frame with an 18-byte payload.

## Tests

    pytest