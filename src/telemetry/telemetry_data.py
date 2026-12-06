from dataclasses import dataclass
from typing import Optional


@dataclass
class TelemetryData:
    temperature: Optional[float]
    humidity: Optional[float]
    pressure: Optional[float]

    battery_voltage: Optional[float]
    battery_current: Optional[float]

    accel_x: float
    accel_y: float
    accel_z: float

    gyro_x: float
    gyro_y: float
    gyro_z: float
