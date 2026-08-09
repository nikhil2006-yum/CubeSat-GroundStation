from PySide6.QtWidgets import QMainWindow
from PySide6.QtCore import QTimer

from ui_main_window import Ui_MainWindow

from simulator.satellite_simulator import SatelliteSimulator
from communication.telemetry_packet_builder import TelemetryPacketBuilder
from communication.packet_parser import PacketParser


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        # ------------------------
        # Load UI
        # ------------------------

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        # ------------------------
        # Backend
        # ------------------------

        self.simulator = SatelliteSimulator()

        self.packets_recieved = 0
        self.packets_lost = 0

        # ------------------------
        # Timer
        # ------------------------

        self.timer = QTimer()
        self.timer.timeout.connect(self.updateTelemetry)

        # ------------------------
        # Buttons
        # ------------------------

        self.ui.startButton.clicked.connect(self.startSimulation)
        self.ui.stopButton.clicked.connect(self.stopSimulation)

        # ------------------------
        # Initial Status
        # ------------------------

        self.ui.statusValue.setText("Idle")

    # ============================================================
    # Start Simulation
    # ============================================================

    def startSimulation(self):

        self.packets_received = 0
        self.packets_lost = 0

        self.ui.packetsReceivedValue.setText("0")
        self.ui.packetsLostValue.setText("0")
        self.ui.packetStatusValue.setText("Waiting")

        self.timer.start(1000)

        self.ui.statusValue.setText("Running")

    # ============================================================
    # Stop Simulation
    # ============================================================

    def stopSimulation(self):

        self.timer.stop()

        self.ui.statusValue.setText("Stopped")
        self.ui.packetStatusValue.setText("Stopped")

    # ============================================================
    # Update Telemetry
    # ============================================================

    def updateTelemetry(self):

        try:
            # ------------------------------------------------
            # Generate telemetry
            # ------------------------------------------------

            original_telemetry = self.simulator.get_telemetry()

            # ------------------------------------------------
            # Build binary packet
            # ------------------------------------------------

            raw_packet = TelemetryPacketBuilder.build(
                original_telemetry
            )

            # ------------------------------------------------
            # Parse binary packet
            # ------------------------------------------------

            telemetry = PacketParser.parse(raw_packet)

            # ------------------------------------------------
            # Packet successfully received
            # ------------------------------------------------

            self.packets_received += 1

            self.ui.packetsReceivedValue.setText(
                str(self.packets_received)
            )

            self.ui.packetStatusValue.setText(
                "CRC OK"
            )

            # ------------------------------------------------
            # Update telemetry values
            # ------------------------------------------------

            self.ui.temperatureValue.setText(
                f"{telemetry.temperature:.1f} °C"
            )

            self.ui.humidityValue.setText(
                f"{telemetry.humidity:.1f} %"
            )

            self.ui.pressureValue.setText(
                f"{telemetry.pressure:.1f} hPa"
            )

            self.ui.voltageValue.setText(
                f"{telemetry.battery_voltage:.2f} V"
            )

            self.ui.currentValue.setText(
                f"{telemetry.battery_current:.2f} A"
            )


        except ValueError as e:

            # ------------------------------------------------
            # Packet rejected
            # ------------------------------------------------

            self.packets_lost += 1

            self.ui.packetsLostValue.setText(
                str(self.packets_lost)
            )

            self.ui.packetStatusValue.setText(
                "CRC ERROR"
            )

            print("Packet error:", e)

        except Exception as e:

            self.ui.packetStatusValue.setText(
                "SYSTEM ERROR"
            )

            print("Unexpected error:", e)