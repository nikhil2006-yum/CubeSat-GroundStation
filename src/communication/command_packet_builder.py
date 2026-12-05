from communication.protocol import Header, PacketType


class CommandType:

    PING = 0x01

    REQUEST_TELEMETRY = 0x02

    SAFE_MODE = 0x03

    NORMAL_MODE = 0x04

    RESET = 0x05


class CommandPacketBuilder:

    sequence_number = 0

    @classmethod
    def build(cls, command):

        # ========================================================
        # Validate command
        # ========================================================

        if not 0x00 <= command <= 0xFF:

            raise ValueError(
                "Command must be between 0x00 and 0xFF"
            )

        # ========================================================
        # Get sequence number
        # ========================================================

        sequence = cls.sequence_number

        # Increment sequence number
        cls.sequence_number = (
            cls.sequence_number + 1
        ) % 256

        # ========================================================
        # Payload
        # ========================================================

        payload = bytes([
            command
        ])

        # ========================================================
        # Packet
        #
        # AA | TYPE | SEQ | LENGTH | COMMAND
        # ========================================================

        packet = bytearray()

        packet.append(
            Header.START
        )

        packet.append(
            PacketType.COMMAND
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
        # CRC
        #
        # Same CRC method as telemetry:
        #
        # sum(all previous bytes) & 0xFF
        # ========================================================

        crc = (
            sum(packet)
            & 0xFF
        )

        packet.append(
            crc
        )

        return bytes(packet)

    # ============================================================
    # Convenience methods
    # ============================================================

    @classmethod
    def ping(cls):

        return cls.build(
            CommandType.PING
        )

    @classmethod
    def request_telemetry(cls):

        return cls.build(
            CommandType.REQUEST_TELEMETRY
        )

    @classmethod
    def safe_mode(cls):

        return cls.build(
            CommandType.SAFE_MODE
        )

    @classmethod
    def normal_mode(cls):

        return cls.build(
            CommandType.NORMAL_MODE
        )

    @classmethod
    def reset(cls):

        return cls.build(
            CommandType.RESET
        )