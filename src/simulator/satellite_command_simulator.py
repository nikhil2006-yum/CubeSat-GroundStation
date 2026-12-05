from communication.command_packet_builder import CommandType
from communication.ack_packet_builder import AckPacketBuilder
from communication.protocol import Header, PacketType


class SatelliteCommandSimulator:

    def __init__(self):

        # ========================================================
        # Satellite state
        # ========================================================

        self.mode = "NORMAL"

        self.last_command = None

        self.command_count = 0

        self.reset_count = 0

    # ============================================================
    # PROCESS COMMAND PACKET
    # ============================================================

    def process_command(
        self,
        packet
    ):

        # --------------------------------------------------------
        # Basic packet validation
        # --------------------------------------------------------

        if packet is None:

            return None

        if len(packet) < 6:

            return None

        # --------------------------------------------------------
        # Check START byte
        # --------------------------------------------------------

        if packet[0] != Header.START:

            return None

        # --------------------------------------------------------
        # Check packet type
        # --------------------------------------------------------

        if packet[1] != PacketType.COMMAND:

            return None

        # --------------------------------------------------------
        # Extract fields
        # --------------------------------------------------------

        sequence = packet[2]

        payload_length = packet[3]

        # --------------------------------------------------------
        # Verify packet length
        # --------------------------------------------------------

        expected_length = (
            5 + payload_length
        )

        if len(packet) != expected_length:

            return AckPacketBuilder.build_nack(
                sequence,
                0x00,
                error_code=0x02
            )

        # --------------------------------------------------------
        # Extract command
        # --------------------------------------------------------

        if payload_length < 1:

            return AckPacketBuilder.build_nack(
                sequence,
                0x00,
                error_code=0x03
            )

        command = packet[4]

        # --------------------------------------------------------
        # CRC verification
        # --------------------------------------------------------

        received_crc = packet[-1]

        calculated_crc = (
            sum(packet[:-1])
            & 0xFF
        )

        if received_crc != calculated_crc:

            return AckPacketBuilder.build_nack(
                sequence,
                command,
                error_code=0x04
            )

        # --------------------------------------------------------
        # Store command
        # --------------------------------------------------------

        self.last_command = command

        self.command_count += 1

        # ========================================================
        # COMMAND HANDLING
        # ========================================================

        # --------------------------------------------------------
        # PING
        # --------------------------------------------------------

        if command == CommandType.PING:

            print(
                "[Satellite] PING received"
            )

            return AckPacketBuilder.build_ack(
                sequence,
                command
            )

        # --------------------------------------------------------
        # REQUEST TELEMETRY
        # --------------------------------------------------------

        elif command == CommandType.REQUEST_TELEMETRY:

            print(
                "[Satellite] Telemetry request received"
            )

            return AckPacketBuilder.build_ack(
                sequence,
                command
            )

        # --------------------------------------------------------
        # SAFE MODE
        # --------------------------------------------------------

        elif command == CommandType.SAFE_MODE:

            self.mode = "SAFE"

            print(
                "[Satellite] SAFE MODE activated"
            )

            return AckPacketBuilder.build_ack(
                sequence,
                command
            )

        # --------------------------------------------------------
        # NORMAL MODE
        # --------------------------------------------------------

        elif command == CommandType.NORMAL_MODE:

            self.mode = "NORMAL"

            print(
                "[Satellite] NORMAL MODE activated"
            )

            return AckPacketBuilder.build_ack(
                sequence,
                command
            )

        # --------------------------------------------------------
        # RESET
        # --------------------------------------------------------

        elif command == CommandType.RESET:

            self.mode = "NORMAL"

            self.reset_count += 1

            print(
                "[Satellite] RESET command received"
            )

            return AckPacketBuilder.build_ack(
                sequence,
                command
            )

        # --------------------------------------------------------
        # Unknown command
        # --------------------------------------------------------

        else:

            print(
                "[Satellite] Unknown command:",
                hex(command)
            )

            return AckPacketBuilder.build_nack(
                sequence,
                command,
                error_code=0x05
            )

    # ============================================================
    # GET STATE
    # ============================================================

    def get_state(self):

        return {
            "mode": self.mode,
            "last_command": self.last_command,
            "command_count": self.command_count,
            "reset_count": self.reset_count
        }