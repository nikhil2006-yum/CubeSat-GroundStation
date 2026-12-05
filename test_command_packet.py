from communication.command_packet_builder import (
    CommandPacketBuilder
)


def print_packet(name, packet):

    print(
        f"{name}: "
        + " ".join(
            f"{byte:02X}"
            for byte in packet
        )
    )


print("\nCOMMAND PACKET TEST")
print("===================\n")


ping_packet = (
    CommandPacketBuilder.ping()
)

telemetry_packet = (
    CommandPacketBuilder.request_telemetry()
)

safe_packet = (
    CommandPacketBuilder.safe_mode()
)

normal_packet = (
    CommandPacketBuilder.normal_mode()
)

reset_packet = (
    CommandPacketBuilder.reset()
)


print_packet(
    "PING",
    ping_packet
)

print_packet(
    "REQUEST TELEMETRY",
    telemetry_packet
)

print_packet(
    "SAFE MODE",
    safe_packet
)

print_packet(
    "NORMAL MODE",
    normal_packet
)

print_packet(
    "RESET",
    reset_packet
)


print("\nTEST COMPLETE")