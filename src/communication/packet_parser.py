import struct

from communication.protocol import Header, PacketType
from telemetry.telemetry_data import TelemetryData


class PacketParser:

    @staticmethod
    def parse(packet: bytes) -> TelemetryData:

        # Minimum packet size:
        # Header + Type + Length + Payload + CRC
        if len(packet) < 4:
            raise ValueError("Packet too short")

        # Check header
        if packet[0] != Header.START:
            raise ValueError("Invalid packet header")

        # Check packet type
        if packet[1] != PacketType.TELEMETRY:
            raise ValueError("Not a telemetry packet")

        # Read payload length
        payload_length = packet[2]

        # Expected total packet size
        expected_length = 3 + payload_length + 1

        if len(packet) != expected_length:
            raise ValueError("Invalid packet length")

        # Extract payload
        payload = packet[3:3 + payload_length]

        # Extract received CRC
        received_crc = packet[-1]

        # Calculate CRC
        calculated_crc = sum(packet[:-1]) & 0xFF

        if received_crc != calculated_crc:
            raise ValueError("CRC check failed")

        # Telemetry packet should contain 11 signed 16-bit values
        if len(payload) != 22:
            raise ValueError("Invalid telemetry payload size")

        values = struct.unpack(">11h", payload)

        # Convert encoded integers back to original values
        temperature = values[0] / 10
        humidity = values[1] / 10
        pressure = values[2]

        battery_voltage = values[3] / 100
        battery_current = values[4] / 100

        accel_x = values[5] / 100
        accel_y = values[6] / 100
        accel_z = values[7] / 100

        gyro_x = values[8] / 100
        gyro_y = values[9] / 100
        gyro_z = values[10] / 100

        return TelemetryData(
            temperature=temperature,
            humidity=humidity,
            pressure=pressure,
            battery_voltage=battery_voltage,
            battery_current=battery_current,
            accel_x=accel_x,
            accel_y=accel_y,
            accel_z=accel_z,
            gyro_x=gyro_x,
            gyro_y=gyro_y,
            gyro_z=gyro_z
        )