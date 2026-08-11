from PySide6.QtWidgets import QMainWindow
from PySide6.QtCore import QTimer

from ui_main_window import Ui_MainWindow

from simulator.satellite_simulator import SatelliteSimulator
from communication.serial_manager import SerialManager
from communication.packet_parser import PacketParser


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        # ============================================================
        # LOAD UI
        # ============================================================

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        # ============================================================
        # BACKEND
        # ============================================================

        self.simulator = SatelliteSimulator()
        self.serial_manager = SerialManager()
        self.parser = PacketParser()

        # ============================================================
        # PACKET COUNTERS
        # ============================================================

        self.packets_received = 0
        self.packets_lost = 0

        # ============================================================
        # SIMULATION TIMER
        # ============================================================

        self.timer = QTimer()
        self.timer.timeout.connect(self.updateTelemetry)

        # ============================================================
        # SERIAL RECEIVE TIMER
        # ============================================================

        self.serial_timer = QTimer()
        self.serial_timer.timeout.connect(
            self.receiveSerialPacket
        )

        # ============================================================
        # BUTTON CONNECTIONS
        # ============================================================

        self.ui.startButton.clicked.connect(
            self.startSimulation
        )

        self.ui.stopButton.clicked.connect(
            self.stopSimulation
        )

        self.ui.refreshPortButton.clicked.connect(
            self.refreshPorts
        )

        self.ui.connectButton.clicked.connect(
            self.connectSerial
        )

        self.ui.disconnectButton.clicked.connect(
            self.disconnectSerial
        )

        # ============================================================
        # INITIAL GUI STATE
        # ============================================================

        self.ui.connectionStatusValue.setText(
            "Disconnected"
        )

        self.ui.statusValue.setText(
            "Idle"
        )

        self.ui.packetStatusValue.setText(
            "CRC OK"
        )

        self.ui.packetsReceivedValue.setText(
            "0"
        )

        self.ui.packetsLostValue.setText(
            "0"
        )

        # ============================================================
        # INITIAL TELEMETRY VALUES
        # ============================================================

        self.ui.temperatureValue.setText(
            "0.0 °C"
        )

        self.ui.humidityValue.setText(
            "0.0 %"
        )

        self.ui.pressureValue.setText(
            "0.0 hPa"
        )

        self.ui.voltageValue.setText(
            "0.00 V"
        )

        self.ui.currentValue.setText(
            "0.00 A"
        )

        # ============================================================
        # LOAD COM PORTS
        # ============================================================

        self.refreshPorts()

    # ================================================================
    # REFRESH COM PORTS
    # ================================================================

    def refreshPorts(self):

        ports = self.serial_manager.scan_ports()

        self.ui.portComboBox.clear()

        if ports:

            self.ui.portComboBox.addItems(ports)

            self.ui.connectionStatusValue.setText(
                "Disconnected"
            )

        else:

            self.ui.connectionStatusValue.setText(
                "No COM Ports Found"
            )

    # ================================================================
    # CONNECT SERIAL PORT
    # ================================================================

    def connectSerial(self):

        port = self.ui.portComboBox.currentText()

        # ------------------------------------------------------------
        # Check COM port
        # ------------------------------------------------------------

        if not port:

            self.ui.connectionStatusValue.setText(
                "No COM Port Selected"
            )

            return

        # ------------------------------------------------------------
        # Read baud rate
        # ------------------------------------------------------------

        try:

            baudrate = int(
                self.ui.baudComboBox.currentText()
            )

        except ValueError:

            self.ui.connectionStatusValue.setText(
                "Invalid Baud Rate"
            )

            return

        # ------------------------------------------------------------
        # Connect
        # ------------------------------------------------------------

        success = self.serial_manager.connect(
            port,
            baudrate
        )

        if success:

            # Stop simulation if it is running
            self.timer.stop()

            # Start serial reception
            self.serial_timer.start(50)

            self.ui.connectionStatusValue.setText(
                f"Connected to {port}"
            )

            self.ui.statusValue.setText(
                "Waiting for Telemetry"
            )

        else:

            self.ui.connectionStatusValue.setText(
                "Connection Failed"
            )

            self.ui.statusValue.setText(
                "Serial Error"
            )

    # ================================================================
    # DISCONNECT SERIAL PORT
    # ================================================================

    def disconnectSerial(self):

        # Stop serial polling
        self.serial_timer.stop()

        # Disconnect COM port
        self.serial_manager.disconnect()

        self.ui.connectionStatusValue.setText(
            "Disconnected"
        )

        self.ui.statusValue.setText(
            "Idle"
        )

    # ================================================================
    # START SIMULATION
    # ================================================================

    def startSimulation(self):

        # ------------------------------------------------------------
        # Do not allow simulation and live serial mode simultaneously
        # ------------------------------------------------------------

        if self.serial_manager.is_connected():

            self.ui.statusValue.setText(
                "Disconnect Serial First"
            )

            return

        # ------------------------------------------------------------
        # Start simulation
        # ------------------------------------------------------------

        self.timer.start(1000)

        self.ui.statusValue.setText(
            "Simulation Running"
        )

        self.ui.packetStatusValue.setText(
            "Simulation Data"
        )

    # ================================================================
    # STOP SIMULATION
    # ================================================================

    def stopSimulation(self):

        self.timer.stop()

        self.ui.statusValue.setText(
            "Simulation Stopped"
        )

    # ================================================================
    # UPDATE SIMULATED TELEMETRY
    # ================================================================

    def updateTelemetry(self):

        try:

            # --------------------------------------------------------
            # IMPORTANT:
            #
            # SatelliteSimulator.get_telemetry()
            # already returns TelemetryData.
            #
            # Therefore we DO NOT call PacketParser here.
            # --------------------------------------------------------

            telemetry = self.simulator.get_telemetry()

            print(
                "Simulator telemetry received:"
            )

            print(
                telemetry
            )

            # --------------------------------------------------------
            # Update telemetry values
            # --------------------------------------------------------

            self.updateTelemetryDisplay(
                telemetry
            )

            # --------------------------------------------------------
            # Count received simulation data
            # --------------------------------------------------------

            self.packets_received += 1

            self.ui.packetsReceivedValue.setText(
                str(self.packets_received)
            )

            # --------------------------------------------------------
            # Update status
            # --------------------------------------------------------

            self.ui.packetStatusValue.setText(
                "Simulation Data"
            )

            self.ui.statusValue.setText(
                "Simulation Running"
            )

        except Exception as e:

            print(
                "Simulation Error:",
                e
            )

            self.packets_lost += 1

            self.ui.packetsLostValue.setText(
                str(self.packets_lost)
            )

            self.ui.packetStatusValue.setText(
                "Simulation Error"
            )

    # ================================================================
    # RECEIVE SERIAL PACKET
    # ================================================================

    def receiveSerialPacket(self):

        try:

            # --------------------------------------------------------
            # Get complete packet from SerialManager
            # --------------------------------------------------------

            packet = self.serial_manager.receive_packet()

            # No complete packet available
            if packet is None:

                return

            print(
                "Serial packet received:"
            )

            print(
                packet.hex(" ").upper()
            )

            # --------------------------------------------------------
            # Parse binary packet
            # --------------------------------------------------------

            telemetry = self.parser.parse(
                packet
            )

            print(
                "Parsed serial telemetry:"
            )

            print(
                telemetry
            )

            # --------------------------------------------------------
            # Update telemetry
            # --------------------------------------------------------

            self.updateTelemetryDisplay(
                telemetry
            )

            # --------------------------------------------------------
            # Update packet counter
            # --------------------------------------------------------

            self.packets_received += 1

            self.ui.packetsReceivedValue.setText(
                str(self.packets_received)
            )

            # --------------------------------------------------------
            # Update packet status
            # --------------------------------------------------------

            self.ui.packetStatusValue.setText(
                "CRC OK"
            )

            self.ui.statusValue.setText(
                "Packet Received"
            )

        except ValueError as e:

            print(
                "Packet parsing error:",
                e
            )

            self.packets_lost += 1

            self.ui.packetsLostValue.setText(
                str(self.packets_lost)
            )

            self.ui.packetStatusValue.setText(
                str(e)
            )

            self.ui.statusValue.setText(
                "Invalid Packet"
            )

        except Exception as e:

            print(
                "Serial Error:",
                e
            )

            self.ui.statusValue.setText(
                "Serial Error"
            )

    # ================================================================
    # UPDATE TELEMETRY DISPLAY
    # ================================================================

    def updateTelemetryDisplay(
        self,
        telemetry
    ):

        # ------------------------------------------------------------
        # Temperature
        # ------------------------------------------------------------

        self.ui.temperatureValue.setText(
            f"{telemetry.temperature:.1f} °C"
        )

        # ------------------------------------------------------------
        # Humidity
        # ------------------------------------------------------------

        self.ui.humidityValue.setText(
            f"{telemetry.humidity:.1f} %"
        )

        # ------------------------------------------------------------
        # Pressure
        # ------------------------------------------------------------

        self.ui.pressureValue.setText(
            f"{telemetry.pressure:.1f} hPa"
        )

        # ------------------------------------------------------------
        # Battery Voltage
        # ------------------------------------------------------------

        self.ui.voltageValue.setText(
            f"{telemetry.battery_voltage:.2f} V"
        )

        # ------------------------------------------------------------
        # Battery Current
        # ------------------------------------------------------------

        self.ui.currentValue.setText(
            f"{telemetry.battery_current:.2f} A"
        )

    # ================================================================
    # CLOSE APPLICATION
    # ================================================================

    def closeEvent(
        self,
        event
    ):

        # ------------------------------------------------------------
        # Stop timers
        # ------------------------------------------------------------

        self.timer.stop()

        self.serial_timer.stop()

        # ------------------------------------------------------------
        # Disconnect serial
        # ------------------------------------------------------------

        self.serial_manager.disconnect()

        # ------------------------------------------------------------
        # Close application
        # ------------------------------------------------------------

        event.accept()