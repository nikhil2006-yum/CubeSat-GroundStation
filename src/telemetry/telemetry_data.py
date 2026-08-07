from dataclasses import dataclass


@dataclass
class TelemetryData:
    temperature: float
    humidity: float
    pressure: float

    battery_voltage: float
    battery_current: float

    accel_x: float
    accel_y: float
    accel_z: float

    gyro_x: float
    gyro_y: float
    gyro_z: float