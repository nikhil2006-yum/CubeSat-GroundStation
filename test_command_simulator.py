from communication.command_packet_builder import (
    CommandPacketBuilder,
    CommandType
)

from simulator.satellite_command_simulator import (
    SatelliteCommandSimulator
)


def print_packet(name, packet):

    print(
        f"{name}: "
        + " ".join(
            f"{byte:02X}"
            for byte in packet
        )
    )


def get_packet_type(packet):

    if packet is None:
        return "NONE"

    if len(packet) < 2:
        return "INVALID"

    packet_type = packet[1]

    if packet_type == 0x05:
        return "ACK"

    if packet_type == 0x06:
        return "NACK"

    return f"UNKNOWN (0x{packet_type:02X})"


# ============================================================
# INITIALIZE
# ============================================================

satellite = SatelliteCommandSimulator()


print()
print("CUBESAT COMMAND SIMULATOR TEST")
print("================================")
print()


# ============================================================
# PING
# ============================================================

print("TEST 1: PING")

packet = CommandPacketBuilder.ping()

print_packet(
    "TX",
    packet
)

response = satellite.process_command(
    packet
)

print_packet(
    "RX",
    response
)

print(
    "Response:",
    get_packet_type(response)
)

print()


# ============================================================
# REQUEST TELEMETRY
# ============================================================

print("TEST 2: REQUEST TELEMETRY")

packet = (
    CommandPacketBuilder.request_telemetry()
)

print_packet(
    "TX",
    packet
)

response = satellite.process_command(
    packet
)

print_packet(
    "RX",
    response
)

print(
    "Response:",
    get_packet_type(response)
)

print()


# ============================================================
# SAFE MODE
# ============================================================

print("TEST 3: SAFE MODE")

packet = (
    CommandPacketBuilder.safe_mode()
)

print_packet(
    "TX",
    packet
)

response = satellite.process_command(
    packet
)

print_packet(
    "RX",
    response
)

print(
    "Response:",
    get_packet_type(response)
)

print(
    "Satellite mode:",
    satellite.mode
)

print()


# ============================================================
# NORMAL MODE
# ============================================================

print("TEST 4: NORMAL MODE")

packet = (
    CommandPacketBuilder.normal_mode()
)

print_packet(
    "TX",
    packet
)

response = satellite.process_command(
    packet
)

print_packet(
    "RX",
    response
)

print(
    "Response:",
    get_packet_type(response)
)

print(
    "Satellite mode:",
    satellite.mode
)

print()


# ============================================================
# RESET
# ============================================================

print("TEST 5: RESET")

packet = (
    CommandPacketBuilder.reset()
)

print_packet(
    "TX",
    packet
)

response = satellite.process_command(
    packet
)

print_packet(
    "RX",
    response
)

print(
    "Response:",
    get_packet_type(response)
)

print(
    "Satellite mode:",
    satellite.mode
)

print(
    "Reset count:",
    satellite.reset_count
)

print()


# ============================================================
# FINAL STATE
# ============================================================

print("FINAL SATELLITE STATE")
print("=====================")

state = satellite.get_state()

for key, value in state.items():

    print(
        f"{key}: {value}"
    )

print()


# ============================================================
# COMPLETE
# ============================================================

print("COMMAND SIMULATOR TEST COMPLETE")