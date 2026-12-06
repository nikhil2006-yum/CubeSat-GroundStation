from communication.telemetry_packet_builder import TelemetryPacketBuilder
from communication.packet_parser import PacketParser
from telemetry.telemetry_data import TelemetryData


def main():

    # ============================================================
    # RESET SEQUENCE
    # ============================================================

    TelemetryPacketBuilder.reset_sequence()

    # Start close to the maximum value
    TelemetryPacketBuilder.sequence_number = 253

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
    # EXPECTED SEQUENCE
    # ============================================================

    expected_sequence = None
    packets_lost = 0

    print("Sequence rollover test:")
    print()

    # ============================================================
    # GENERATE PACKETS
    # ============================================================

    for i in range(6):

        packet = TelemetryPacketBuilder.build(
            telemetry
        )

        # --------------------------------------------------------
        # Get sequence number
        # --------------------------------------------------------

        sequence = PacketParser.get_sequence(
            packet
        )

        # --------------------------------------------------------
        # Parse packet / CRC validation
        # --------------------------------------------------------

        try:

            PacketParser.parse(packet)

        except ValueError as e:

            print(
                f"Packet {i}: CRC ERROR"
            )

            print(e)

            return

        # --------------------------------------------------------
        # Sequence check
        # --------------------------------------------------------

        if expected_sequence is None:

            expected_sequence = (
                (sequence + 1) % 256
            )

            status = "FIRST PACKET"

        elif sequence == expected_sequence:

            expected_sequence = (
                (sequence + 1) % 256
            )

            status = "OK"

        else:

            distance = (
                sequence -
                expected_sequence
            ) % 256

            if 0 < distance < 128:

                packets_lost += distance

                expected_sequence = (
                    (sequence + 1) % 256
                )

                status = (
                    f"PACKET LOSS: {distance}"
                )

            else:

                status = (
                    "DUPLICATE / OUT-OF-ORDER"
                )

        print(
            f"Packet {i}: "
            f"Sequence = {sequence:3d}    "
            f"Status = {status}"
        )

    # ============================================================
    # FINAL RESULT
    # ============================================================

    print()
    print(
        f"Packets lost: {packets_lost}"
    )

    print(
        f"Next expected sequence: "
        f"{expected_sequence}"
    )

    # ============================================================
    # TEST RESULT
    # ============================================================

    if packets_lost == 0:

        print()
        print(
            "SEQUENCE ROLLOVER TEST: PASS"
        )

        print(
            "255 → 0 handled correctly."
        )

    else:

        print()
        print(
            "SEQUENCE ROLLOVER TEST: FAIL"
        )


if __name__ == "__main__":
    main()