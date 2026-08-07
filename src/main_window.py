from PySide6.QtWidgets import QMainWindow
from PySide6.QtCore import QTimer

from ui_main_window import Ui_MainWindow

from simulator.satellite_simulator import SatelliteSimulator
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
        self.parser = PacketParser()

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

        self.timer.start(1000)

        self.ui.statusValue.setText("Running")

    # ============================================================
    # Stop Simulation
    # ============================================================

    def stopSimulation(self):

        self.timer.stop()

        self.ui.statusValue.setText("Stopped")

    # ============================================================
    # Update Telemetry
    # ============================================================

    def updateTelemetry(self):

        raw_packet = self.simulator.get_telemetry()

        telemetry = self.parser.parse(raw_packet)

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