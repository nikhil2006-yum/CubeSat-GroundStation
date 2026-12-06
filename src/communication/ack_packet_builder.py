from communication.protocol import Header, PacketType


class AckPacketBuilder:

    @staticmethod
    def build_ack(
        sequence,
        command
    ):

        # ========================================================
        # Payload
        #
        # SEQUENCE | COMMAND
        # ========================================================

        payload = bytes([
            sequence,
            command
        ])

        # ========================================================
        # Packet
        #
        # AA | ACK | LENGTH | PAYLOAD | CRC
        # ========================================================

        packet = bytearray()

        packet.append(
            Header.START
        )

        packet.append(
            PacketType.ACK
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
    # NACK
    # ============================================================

    @staticmethod
    def build_nack(
        sequence,
        command,
        error_code=0x01
    ):

        # ========================================================
        # Payload
        #
        # SEQUENCE | COMMAND | ERROR
        # ========================================================

        payload = bytes([
            sequence,
            command,
            error_code
        ])

        packet = bytearray()

        packet.append(
            Header.START
        )

        packet.append(
            PacketType.NACK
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

        crc = (
            sum(packet)
            & 0xFF
        )

        packet.append(
            crc
        )

        return bytes(packet)