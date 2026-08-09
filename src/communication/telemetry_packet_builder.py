import struct

from telemetry.telemetry_data import TelemetryData
from communication.protocol import Header, PacketType


class TelemetryPacketBuilder:

    @staticmethod
    def build(telemetry: TelemetryData) -> bytes:

        # Convert telemetry values into integer representations
        payload = struct.pack(
            ">11h",

            int(telemetry.temperature * 10),
            int(telemetry.humidity * 10),
            int(telemetry.pressure),

            int(telemetry.battery_voltage * 100),
            int(telemetry.battery_current * 100),

            int(telemetry.accel_x * 100),
            int(telemetry.accel_y * 100),
            int(telemetry.accel_z * 100),

            int(telemetry.gyro_x * 100),
            int(telemetry.gyro_y * 100),
            int(telemetry.gyro_z * 100),
        )

        # Create packet
        packet = bytearray()

        # Header
        packet.append(Header.START)

        # Packet type
        packet.append(PacketType.TELEMETRY)

        # Payload length
        packet.append(len(payload))

        # Payload
        packet.extend(payload)

        # Simple CRC for now
        crc = sum(packet) & 0xFF

        packet.append(crc)
 
        return bytes(packet)