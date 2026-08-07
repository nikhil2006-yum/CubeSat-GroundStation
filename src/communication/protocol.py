from enum import IntEnum


class PacketType(IntEnum):
    PING = 0x01
    PONG = 0x02
    TELEMETRY = 0x03
    COMMAND = 0x04
    ACK = 0x05
    NACK = 0x06


class Header(IntEnum):
    START = 0xAA