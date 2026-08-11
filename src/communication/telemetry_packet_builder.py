import struct

from communication.protocol import Header, PacketType
from telemetry.telemetry_data import TelemetryData


class TelemetryPacketBuilder:

    @staticmethod
    def build(telemetry: TelemetryData) -> bytes:

        # ========================================================
        # Encode telemetry values into signed 16-bit integers
        # ========================================================

        values = [
            # Temperature: 0.1 °C resolution
            round(telemetry.temperature * 10),

            # Humidity: 0.1 % resolution
            round(telemetry.humidity * 10),

            # Pressure: 1 hPa resolution
            round(telemetry.pressure),

            # Battery voltage: 0.01 V resolution
            round(telemetry.battery_voltage * 100),

            # Battery current: 0.01 A resolution
            round(telemetry.battery_current * 100),

            # Accelerometer: 0.01 resolution
            round(telemetry.accel_x * 100),
            round(telemetry.accel_y * 100),
            round(telemetry.accel_z * 100),

            # Gyroscope: 0.01 resolution
            round(telemetry.gyro_x * 100),
            round(telemetry.gyro_y * 100),
            round(telemetry.gyro_z * 100),
        ]

        # ========================================================
        # Convert values to binary payload
        #
        # >  = Big Endian
        # 11h = 11 signed 16-bit integers
        #
        # 11 × 2 bytes = 22 bytes
        # ========================================================

        payload = struct.pack(
            ">11h",
            *values
        )

        # ========================================================
        # Create packet header
        #
        # Byte 0 = Start byte
        # Byte 1 = Packet type
        # Byte 2 = Payload length
        # ========================================================

        packet = bytearray()

        packet.append(Header.START)

        packet.append(PacketType.TELEMETRY)

        packet.append(len(payload))

        # ========================================================
        # Add telemetry payload
        # ========================================================

        packet.extend(payload)

        # ========================================================
        # Calculate CRC
        #
        # CRC is calculated over:
        #
        # START + TYPE + LENGTH + PAYLOAD
        # ========================================================

        crc = sum(packet) & 0xFF

        # Add CRC as final byte
        packet.append(crc)

        # ========================================================
        # Return complete binary packet
        # ========================================================

        return bytes(packet)