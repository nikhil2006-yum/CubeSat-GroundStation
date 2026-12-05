from communication.telemetry_packet_builder import TelemetryPacketBuilder
from communication.packet_parser import PacketParser
from telemetry.telemetry_data import TelemetryData


def main():

    # ============================================================
    # RESET SEQUENCE
    # ============================================================

    TelemetryPacketBuilder.reset_sequence()

    # ============================================================
    # TEST TELEMETRY
    # ============================================================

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

    # ============================================================
    # BUILD VALID PACKET
    # ============================================================

    packet = TelemetryPacketBuilder.build(
        telemetry
    )

    print("Original packet:")
    print(packet.hex(" ").upper())

    print("\nOriginal CRC:")
    print(packet[-1])

    # ============================================================
    # TEST VALID PACKET
    # ============================================================

    try:

        PacketParser.parse(packet)

        print("\nVALID PACKET TEST: PASS")
        print("CRC accepted correctly.")

    except ValueError as e:

        print("\nVALID PACKET TEST: FAIL")
        print(e)

        return

    # ============================================================
    # CORRUPT ONE BYTE
    # ============================================================

    corrupted_packet = bytearray(packet)

    # Change one payload byte
    corrupted_packet[10] ^= 0xFF

    corrupted_packet = bytes(
        corrupted_packet
    )

    print("\nCorrupted packet:")
    print(
        corrupted_packet.hex(" ").upper()
    )

    print("\nCorrupted CRC:")
    print(
        corrupted_packet[-1]
    )

    # ============================================================
    # TEST CORRUPTED PACKET
    # ============================================================

    try:

        PacketParser.parse(
            corrupted_packet
        )

        print(
            "\nCORRUPTED PACKET TEST: FAIL"
        )

        print(
            "Parser incorrectly accepted corrupted packet."
        )

    except ValueError as e:

        print(
            "\nCORRUPTED PACKET TEST: PASS"
        )

        print(
            "Parser correctly rejected packet."
        )

        print(
            "Error:",
            e
        )


if __name__ == "__main__":
    main()