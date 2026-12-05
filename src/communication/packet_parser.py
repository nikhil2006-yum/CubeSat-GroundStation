import struct

from communication.protocol import Header, PacketType
from telemetry.telemetry_data import TelemetryData


class PacketParser:

    @staticmethod
    def parse(packet: bytes) -> TelemetryData:

        # ========================================================
        # Minimum packet:
        #
        # START + TYPE + SEQ + LENGTH + CRC
        # ========================================================

        if len(packet) < 5:
            raise ValueError(
                "Packet too short"
            )

        # ========================================================
        # Check start byte
        # ========================================================

        if packet[0] != Header.START:

            raise ValueError(
                "Invalid packet header"
            )

        # ========================================================
        # Check packet type
        # ========================================================

        if packet[1] != PacketType.TELEMETRY:

            raise ValueError(
                "Not a telemetry packet"
            )

        # ========================================================
        # Sequence number
        # ========================================================

        sequence = packet[2]

        # ========================================================
        # Payload length
        # ========================================================

        payload_length = packet[3]

        # ========================================================
        # Expected packet size
        #
        # START
        # TYPE
        # SEQUENCE
        # LENGTH
        # PAYLOAD
        # CRC
        # ========================================================

        expected_length = (
            4 + payload_length + 1
        )

        if len(packet) != expected_length:

            raise ValueError(
                "Invalid packet length"
            )

        # ========================================================
        # Extract payload
        # ========================================================

        payload = packet[
            4:4 + payload_length
        ]

        # ========================================================
        # Extract CRC
        # ========================================================

        received_crc = packet[-1]

        # ========================================================
        # Calculate CRC
        # ========================================================

        calculated_crc = (
            sum(packet[:-1]) & 0xFF
        )

        if received_crc != calculated_crc:

            raise ValueError(
                "CRC check failed"
            )

        # ========================================================
        # Telemetry payload = 22 bytes
        # ========================================================

        if len(payload) != 22:

            raise ValueError(
                "Invalid telemetry payload size"
            )

        # ========================================================
        # Decode telemetry
        # ========================================================

        values = struct.unpack(
            ">11h",
            payload
        )

        temperature = (
            values[0] / 10
        )

        humidity = (
            values[1] / 10
        )

        pressure = values[2]

        battery_voltage = (
            values[3] / 100
        )

        battery_current = (
            values[4] / 100
        )

        accel_x = (
            values[5] / 100
        )

        accel_y = (
            values[6] / 100
        )

        accel_z = (
            values[7] / 100
        )

        gyro_x = (
            values[8] / 100
        )

        gyro_y = (
            values[9] / 100
        )

        gyro_z = (
            values[10] / 100
        )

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

    @staticmethod
    def get_sequence(packet: bytes) -> int:

        if len(packet) < 3:

            raise ValueError(
                "Packet too short"
            )

        return packet[2]