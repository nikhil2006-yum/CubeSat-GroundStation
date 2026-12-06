import struct

from communication.protocol import Header, PacketType
from telemetry.telemetry_data import TelemetryData


class TelemetryPacketBuilder:

    # ============================================================
    # TELEMETRY PACKET SEQUENCE NUMBER
    #
    # Range:
    # 0 → 255 → 0 → 1 ...
    # ============================================================

    sequence_number = 0

    # ============================================================
    # RESET SEQUENCE NUMBER
    # ============================================================

    @classmethod
    def reset_sequence(cls):
        cls.sequence_number = 0

    # ============================================================
    # BUILD TELEMETRY PACKET
    # ============================================================

    @classmethod
    def build(cls, telemetry: TelemetryData) -> bytes:

        # ========================================================
        # ENCODE TELEMETRY VALUES
        #
        # Temperature   → 0.1 °C resolution
        # Humidity      → 0.1 % resolution
        # Pressure      → 1 hPa resolution
        # Voltage       → 0.01 V resolution
        # Current       → 0.01 A resolution
        # Acceleration  → 0.01 g resolution
        # Gyroscope     → 0.01 °/s resolution
        # ========================================================

        values = [

            # Environmental
            -32768 if telemetry.temperature is None else round(telemetry.temperature * 10),
            -32768 if telemetry.humidity is None else round(telemetry.humidity * 10),
            -32768 if telemetry.pressure is None else round(telemetry.pressure),

            # Battery
            -32768 if telemetry.battery_voltage is None else round(telemetry.battery_voltage * 100),
            -32768 if telemetry.battery_current is None else round(telemetry.battery_current * 100),

            # Accelerometer
            round(telemetry.accel_x * 100),
            round(telemetry.accel_y * 100),
            round(telemetry.accel_z * 100),

            # Gyroscope
            round(telemetry.gyro_x * 100),
            round(telemetry.gyro_y * 100),
            round(telemetry.gyro_z * 100),
        ]

        # ========================================================
        # CREATE PAYLOAD
        #
        # 11 × signed 16-bit integers
        #
        # 11 × 2 = 22 bytes
        # ========================================================

        payload = struct.pack(
            ">11h",
            *values
        )

        # ========================================================
        # GET CURRENT SEQUENCE NUMBER
        # ========================================================

        sequence = cls.sequence_number

        # ========================================================
        # INCREMENT SEQUENCE NUMBER
        #
        # 0 → 1 → 2 → ... → 254 → 255 → 0
        # ========================================================

        cls.sequence_number = (
            cls.sequence_number + 1
        ) % 256

        # ========================================================
        # CREATE PACKET
        #
        # ┌──────────┬──────┬─────┬────────┬─────────┬─────┐
        # │ START    │ TYPE │ SEQ │ LENGTH │ PAYLOAD │ CRC │
        # │ 1 byte   │ 1    │ 1   │ 1      │ 22      │ 1   │
        # └──────────┴──────┴─────┴────────┴─────────┴─────┘
        #
        # TOTAL = 27 BYTES
        # ========================================================

        packet = bytearray()

        packet.append(
            Header.START
        )

        packet.append(
            PacketType.TELEMETRY
        )

        packet.append(
            sequence
        )

        packet.append(
            len(payload)
        )

        packet.extend(
            payload
        )

        # ========================================================
        # CALCULATE CRC
        #
        # CRC = sum of all bytes before CRC
        #       limited to 8 bits
        # ========================================================

        crc = sum(packet) & 0xFF

        packet.append(
            crc
        )

        # ========================================================
        # RETURN FINAL PACKET
        # ========================================================

        return bytes(packet)
