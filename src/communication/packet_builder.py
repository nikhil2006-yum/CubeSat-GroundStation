from typing import List

from communication.protocol import Header, PacketType


class PacketBuilder:

    @staticmethod
    def create_ping() -> List[int]:

        packet = [
            Header.START,
            PacketType.PING,
            0x00,
            0x00
        ]

        return packet