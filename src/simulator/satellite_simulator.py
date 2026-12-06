import random

from telemetry.telemetry_data import TelemetryData
from communication.telemetry_packet_builder import TelemetryPacketBuilder


class SatelliteSimulator:

    def __init__(self):

        # ============================================================
        # PACKET LOSS SIMULATION
        # ============================================================

        self.packet_loss_enabled = False

        # Probability that a generated packet will be dropped.
        #
        # 0.10 = 10% packet loss
        # 0.20 = 20% packet loss
        #
        self.packet_loss_probability = 0.10

    # ================================================================
    # GENERATE TELEMETRY
    # ================================================================

    def get_telemetry(self):

        telemetry = TelemetryData(

            temperature=round(
                random.uniform(25, 35), 1
            ),

            humidity=round(
                random.uniform(50, 70), 1
            ),

            pressure=round(
                random.uniform(1000, 1015), 1
            ),

            battery_voltage=round(
                random.uniform(7.2, 8.4), 2
            ),

            battery_current=round(
                random.uniform(0.2, 0.8), 2
            ),

            accel_x=round(
                random.uniform(-1, 1), 2
            ),

            accel_y=round(
                random.uniform(-1, 1), 2
            ),

            accel_z=round(
                random.uniform(-1, 1), 2
            ),

            gyro_x=round(
                random.uniform(-180, 180), 2
            ),

            gyro_y=round(
                random.uniform(-180, 180), 2
            ),

            gyro_z=round(
                random.uniform(-180, 180), 2
            ),
        )

        return telemetry

    # ================================================================
    # GENERATE TELEMETRY PACKET
    # ================================================================

    def generate_packet(self):

        # ------------------------------------------------------------
        # Generate telemetry
        # ------------------------------------------------------------

        telemetry = self.get_telemetry()

        # ------------------------------------------------------------
        # Build 27-byte telemetry packet
        # ------------------------------------------------------------

        packet = TelemetryPacketBuilder.build(
            telemetry
        )

        # ------------------------------------------------------------
        # Simulate packet loss
        # ------------------------------------------------------------

        if self.packet_loss_enabled:

            random_value = random.random()

            if random_value < self.packet_loss_probability:

                print(
                    f"SIMULATOR: Packet "
                    f"{packet[2]} DROPPED"
                )

                return None

        # ------------------------------------------------------------
        # Packet successfully transmitted
        # ------------------------------------------------------------

        print(
            f"SIMULATOR: Packet "
            f"{packet[2]} transmitted"
        )

        return packet

    # ================================================================
    # ENABLE PACKET LOSS
    # ================================================================

    def enable_packet_loss(
        self,
        probability=0.10
    ):

        self.packet_loss_enabled = True

        self.packet_loss_probability = probability

        print(
            f"SIMULATOR: Packet loss enabled "
            f"({probability * 100:.1f}%)"
        )

    # ================================================================
    # DISABLE PACKET LOSS
    # ================================================================

    def disable_packet_loss(self):

        self.packet_loss_enabled = False

        print(
            "SIMULATOR: Packet loss disabled"
        )