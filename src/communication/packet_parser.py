from telemetry.telemetry_data import TelemetryData


class PacketParser:

    def parse(self, telemetry):

        return TelemetryData(

            temperature=telemetry.temperature,

            humidity=telemetry.humidity,

            pressure=telemetry.pressure,

            battery_voltage=telemetry.battery_voltage,

            battery_current=telemetry.battery_current,

            accel_x=telemetry.accel_x,

            accel_y=telemetry.accel_y,

            accel_z=telemetry.accel_z,

            gyro_x=telemetry.gyro_x,

            gyro_y=telemetry.gyro_y,

            gyro_z=telemetry.gyro_z,
        )