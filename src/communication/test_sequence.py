from communication.telemetry_packet_builder import TelemetryPacketBuilder
from telemetry.telemetry_data import TelemetryData


def main():

    # Reset sequence before test
    TelemetryPacketBuilder.reset_sequence()

    telemetry = TelemetryData(
        temperature=30.5,
        humidity=65.0,
        pressure=1008,
        battery_voltage=8.2,
        battery_current=0.5,
        accel_x=0.1,
        accel_y=-0.2,
        accel_z=0.98,
        gyro_x=10.0,
        gyro_y=-5.0,
        gyro_z=20.0
    )

    print("Testing sequence numbers:")
    print()

    TelemetryPacketBuilder.sequence_number = 253

    for i in range(6):

        packet = TelemetryPacketBuilder.build(
            telemetry
        )

        sequence = packet[2]

        print(
            f"Packet {i:02d}  "
            f"Sequence = {sequence:03d}  "
            f"Length = {len(packet)} bytes"
        )


if __name__ == "__main__":
    main()