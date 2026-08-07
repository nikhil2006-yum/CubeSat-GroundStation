import random

from telemetry.telemetry_data import TelemetryData


class SatelliteSimulator:

    def get_telemetry(self):

        telemetry = TelemetryData(

            temperature=round(random.uniform(25, 35), 1),

            humidity=round(random.uniform(50, 70), 1),

            pressure=round(random.uniform(1000, 1015), 1),

            battery_voltage=round(random.uniform(7.2, 8.4), 2),

            battery_current=round(random.uniform(0.2, 0.8), 2),

            accel_x=round(random.uniform(-1, 1), 2),

            accel_y=round(random.uniform(-1, 1), 2),

            accel_z=round(random.uniform(-1, 1), 2),

            gyro_x=round(random.uniform(-180, 180), 2),

            gyro_y=round(random.uniform(-180, 180), 2),

            gyro_z=round(random.uniform(-180, 180), 2),
        )

        return telemetry