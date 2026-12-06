from communication.ack_packet_builder import AckPacketBuilder
from communication.command_packet_builder import CommandType


def print_packet(name, packet):

    print(
        f"{name}: "
        + " ".join(
            f"{byte:02X}"
            for byte in packet
        )
    )


print()
print("ACK / NACK PACKET TEST")
print("======================")
print()

# ============================================================
# ACK TEST
# ============================================================

sequence = 10
command = CommandType.PING

ack_packet = AckPacketBuilder.build_ack(
    sequence,
    command
)

print_packet(
    "ACK",
    ack_packet
)

# ============================================================
# NACK TEST
# ============================================================

nack_packet = AckPacketBuilder.build_nack(
    sequence,
    command,
    error_code=0x01
)

print_packet(
    "NACK",
    nack_packet
)

# ============================================================
# SECOND COMMAND
# ============================================================

sequence = 11
command = CommandType.SAFE_MODE

ack_packet = AckPacketBuilder.build_ack(
    sequence,
    command
)

print_packet(
    "SAFE MODE ACK",
    ack_packet
)

print()
print("TEST COMPLETE")