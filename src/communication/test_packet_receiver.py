from communication.serial_manager import SerialManager
from communication.packet_parser import PacketParser
from communication.telemetry_packet_builder import TelemetryPacketBuilder
from telemetry.telemetry_data import TelemetryData


def main():

    telemetry = TelemetryData(
        temperature=30.5,
        humidity=65.0,
        pressure=1008,
        battery_voltage=8.2,
        battery_current=0.5,
        accel_x=0.10,
        accel_y=-0.20,
        accel_z=0.98,
        gyro_x=10.0,
        gyro_y=-5.0,
        gyro_z=20.0
    )

    print("Original telemetry:")
    print(telemetry)

    # ============================================================
    # Build packet
    # ============================================================

    packet = TelemetryPacketBuilder.build(
        telemetry
    )

    print("\nGenerated packet:")
    print(
        packet.hex(" ").upper()
    )

    print("\nPacket length:")
    print(
        len(packet)
    )

    # ============================================================
    # Sequence number
    # ============================================================

    sequence = PacketParser.get_sequence(
        packet
    )

    print("\nSequence number:")
    print(sequence)

    # ============================================================
    # Simulate reception
    # ============================================================

    serial_manager = SerialManager()

    serial_manager.inject_packet(
        packet
    )

    received_packet = (
        serial_manager.extract_packet()
    )

    print("\nReceived packet:")

    if received_packet is None:

        print(
            "ERROR: No packet received"
        )

        return

    print(
        received_packet.hex(" ").upper()
    )

    # ============================================================
    # Parse
    # ============================================================

    try:

        parsed_telemetry = (
            PacketParser.parse(
                received_packet
            )
        )

        print("\nParsed telemetry:")
        print(
            parsed_telemetry
        )

    except ValueError as e:

        print(
            "\nERROR:",
            e
        )


if __name__ == "__main__":

    main()