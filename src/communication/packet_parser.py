import struct

from communication.protocol import Header, PacketType
from telemetry.telemetry_data import TelemetryData


class PacketParser:

    @staticmethod
    def parse(packet: bytes) -> TelemetryData:
        """Decode simulation (22B), legacy hardware (18B), or no-INA hardware (14B)."""
        if len(packet) < 5:
            raise ValueError("Packet too short")
        if packet[0] != Header.START:
            raise ValueError("Invalid packet header")
        if packet[1] != PacketType.TELEMETRY:
            raise ValueError("Not a telemetry packet")
        payload_length = packet[3]
        if len(packet) != 5 + payload_length:
            raise ValueError("Invalid packet length")
        payload = packet[4:4 + payload_length]
        if packet[-1] != (sum(packet[:-1]) & 0xFF):
            raise ValueError("CRC check failed")

        if payload_length == 22:
            v = struct.unpack(">11h", payload)
            unavailable = -32768
            return TelemetryData(
                temperature=None if v[0] == unavailable else v[0] / 10,
                humidity=None if v[1] == unavailable else v[1] / 10,
                pressure=None if v[2] == unavailable else float(v[2]),
                battery_voltage=None if v[3] == unavailable else v[3] / 100,
                battery_current=None if v[4] == unavailable else v[4] / 100,
                accel_x=v[5] / 100, accel_y=v[6] / 100, accel_z=v[7] / 100,
                gyro_x=v[8] / 100, gyro_y=v[9] / 100, gyro_z=v[10] / 100
            )


        if payload_length == 14:
            v = struct.unpack(">7h", payload)
            return TelemetryData(
                temperature=v[0] / 10,
                humidity=None,
                pressure=None,
                battery_voltage=None,
                battery_current=None,
                accel_x=v[1] / 100,
                accel_y=v[2] / 100,
                accel_z=v[3] / 100,
                gyro_x=v[4] / 100,
                gyro_y=v[5] / 100,
                gyro_z=v[6] / 100
            )

        if payload_length == 18:
            v = struct.unpack(">9h", payload)
            return TelemetryData(
                temperature=v[0] / 10, humidity=None, pressure=None,
                battery_voltage=v[1] / 100, battery_current=v[2] / 100,
                accel_x=v[3] / 100, accel_y=v[4] / 100, accel_z=v[5] / 100,
                gyro_x=v[6] / 100, gyro_y=v[7] / 100, gyro_z=v[8] / 100
            )

        raise ValueError(f"Unsupported telemetry payload size: {payload_length}")

    @staticmethod
    def get_sequence(packet: bytes) -> int:

        if len(packet) < 3:

            raise ValueError(
                "Packet too short"
            )

        return packet[2]
