import sys
import time
import csv
import shutil
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QGroupBox,
    QScrollArea,
    QFrame,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QFileDialog,
    QMessageBox,
    QHeaderView,
)

import pyqtgraph as pg

from simulator.satellite_simulator import SatelliteSimulator
from simulator.satellite_command_simulator import (
    SatelliteCommandSimulator
)

from communication.serial_manager import SerialManager
from communication.packet_parser import PacketParser
from communication.telemetry_packet_builder import (
    TelemetryPacketBuilder
)

from communication.command_packet_builder import (
    CommandPacketBuilder,
    CommandType
)

from communication.protocol import (
    Header,
    PacketType
)

from telemetry.telemetry_logger import TelemetryLogger


class MainWindow(QMainWindow):

    # ============================================================
    # COLORS
    # ============================================================

    BG = "#0B1015"
    PANEL = "#121A21"
    CARD = "#19232C"
    CARD_HOVER = "#1E2B35"

    CYAN = "#00D9FF"
    BLUE = "#4DA6FF"
    GREEN = "#00E676"
    ORANGE = "#FFB300"
    RED = "#FF5252"
    PURPLE = "#B388FF"

    WHITE = "#F5F7FA"
    TEXT = "#D5DEE5"
    MUTED = "#82909B"
    BORDER = "#30404B"

    # ============================================================
    # COMMAND NAMES
    # ============================================================

    COMMAND_NAMES = {
        CommandType.PING: "PING",
        CommandType.REQUEST_TELEMETRY:
            "REQUEST TELEMETRY",
        CommandType.SAFE_MODE: "SAFE MODE",
        CommandType.NORMAL_MODE:
            "NORMAL MODE",
        CommandType.RESET: "RESET",
    }

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "CubeSat Ground Station"
        )

        self.resize(
            1250,
            950
        )

        self.setMinimumSize(
            1000,
            700
        )

        # ========================================================
        # BACKEND
        # ========================================================

        self.simulator = SatelliteSimulator()

        self.command_simulator = (
            SatelliteCommandSimulator()
        )

        self.serial_manager = SerialManager()

        self.parser = PacketParser()

        self.telemetry_logger = TelemetryLogger()

        # ========================================================
        # LOG FILE
        # ========================================================

        self.log_file = Path(
            self.telemetry_logger.filename
        )

        # ========================================================
        # PACKET STATISTICS
        # ========================================================

        self.packets_received = 0
        self.packets_lost = 0
        self.crc_errors = 0
        self.duplicate_packets = 0
        self.invalid_packets = 0

        self.expected_sequence = None
        self.current_sequence = None

        self.last_packet_count = 0

        # ========================================================
        # COMMAND STATE
        # ========================================================

        self.last_command = None

        self.last_command_sequence = None

        self.last_command_response = None

        self.satellite_mode = "NORMAL"

        self.command_history = []

        self.pending_command = None

        self.pending_command_sequence = None

        self.pending_command_time = None

        # ========================================================
        # SATELLITE
        # ========================================================

        self.satellite_id = "COD-01"

        self.session_start_time = None

        # ========================================================
        # GRAPH SETTINGS
        # ========================================================

        self.max_graph_points = 100

        self.graph_start_time = time.time()

        self.graph_time = []

        self.temperature_data = []
        self.humidity_data = []

        self.voltage_data = []
        self.current_data = []

        self.accel_x_data = []
        self.accel_y_data = []
        self.accel_z_data = []

        self.gyro_x_data = []
        self.gyro_y_data = []
        self.gyro_z_data = []

        # ========================================================
        # GRAPH THROTTLING
        # ========================================================

        self.latest_telemetry = None

        self.graph_update_pending = False

        # ========================================================
        # TIMERS
        # ========================================================

        # Simulation = 1 packet/second.
        self.simulation_timer = QTimer()

        self.simulation_timer.timeout.connect(
            self.updateTelemetry
        )

        # Serial polling.
        self.serial_timer = QTimer()

        self.serial_timer.timeout.connect(
            self.receiveSerialPacket
        )

        # Mission timer.
        self.mission_timer = QTimer()

        self.mission_timer.timeout.connect(
            self.updateMissionTime
        )

        # Packet rate.
        self.packet_rate_timer = QTimer()

        self.packet_rate_timer.timeout.connect(
            self.updatePacketRate
        )

        # History refresh.
        self.history_timer = QTimer()

        self.history_timer.timeout.connect(
            self.refreshHistory
        )

        # Graph refresh.
        self.graph_timer = QTimer()

        self.graph_timer.timeout.connect(
            self.updateGraphTimer
        )

        self.graph_timer.start(
            250
        )

        # Command timeout.
        self.command_timeout_timer = QTimer()

        self.command_timeout_timer.timeout.connect(
            self.checkCommandTimeout
        )

        self.command_timeout_timer.start(
            100
        )

        # ========================================================
        # UI
        # ========================================================

        self.createUI()

        self.refreshPorts()

        self.refreshHistory()

        # ========================================================
        # INITIAL STATUS
        # ========================================================

        self.setConnectionStatus(
            "● DISCONNECTED",
            self.MUTED
        )

        self.setStatus(
            "● IDLE",
            self.MUTED
        )

        self.setDataSource(
            "● NONE",
            self.MUTED
        )

        self.setPacketStatus(
            "● WAITING",
            self.MUTED
        )

        self.updateStatistics()

        self.updateCommandUI()

    # ============================================================
    # STYLE
    # ============================================================

    def applyStyle(self):

        self.setStyleSheet(
            f"""
            QMainWindow {{
                background-color: {self.BG};
            }}

            QWidget {{
                background-color: {self.BG};
                color: {self.TEXT};
                font-family: "Segoe UI";
                font-size: 10pt;
            }}

            QGroupBox {{
                background-color: {self.PANEL};
                border: 1px solid {self.BORDER};
                border-radius: 10px;
                margin-top: 16px;
                padding: 16px 10px 10px 10px;
                color: {self.CYAN};
                font-weight: bold;
            }}

            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 15px;
                padding: 0px 8px;
                color: {self.CYAN};
                background-color: {self.PANEL};
            }}

            QLabel {{
                background-color: transparent;
                color: {self.TEXT};
            }}

            QPushButton {{
                background-color: {self.CARD};
                border: 1px solid {self.BORDER};
                border-radius: 6px;
                padding: 8px 16px;
                color: {self.WHITE};
                font-weight: 500;
            }}

            QPushButton:hover {{
                background-color: {self.CARD_HOVER};
                border: 1px solid {self.CYAN};
                color: {self.CYAN};
            }}

            QPushButton:pressed {{
                background-color: {self.CYAN};
                color: {self.BG};
            }}

            QPushButton:disabled {{
                background-color: #11171C;
                color: #4C5962;
                border: 1px solid #222D34;
            }}

            QComboBox {{
                background-color: {self.CARD};
                border: 1px solid {self.BORDER};
                border-radius: 6px;
                padding: 7px 10px;
                color: {self.WHITE};
            }}

            QComboBox:hover {{
                border: 1px solid {self.CYAN};
            }}

            QComboBox QAbstractItemView {{
                background-color: {self.CARD};
                color: {self.WHITE};
                selection-background-color: {self.CYAN};
                selection-color: {self.BG};
            }}

            QTableWidget {{
                background-color: {self.CARD};
                alternate-background-color: {self.PANEL};
                border: 1px solid {self.BORDER};
                gridline-color: {self.BORDER};
                color: {self.TEXT};
                selection-background-color: #214452;
                selection-color: {self.WHITE};
            }}

            QTableWidget::item {{
                padding: 5px;
            }}

            QHeaderView::section {{
                background-color: #101820;
                color: {self.CYAN};
                border: none;
                border-bottom: 1px solid {self.BORDER};
                padding: 7px;
                font-weight: bold;
            }}

            QScrollArea {{
                background-color: {self.BG};
                border: none;
            }}

            QScrollBar:vertical {{
                background-color: {self.PANEL};
                width: 12px;
                margin: 2px;
                border-radius: 6px;
            }}

            QScrollBar::handle:vertical {{
                background-color: {self.BORDER};
                min-height: 40px;
                border-radius: 6px;
            }}

            QScrollBar::handle:vertical:hover {{
                background-color: {self.CYAN};
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            """
        )

    # ============================================================
    # CREATE UI
    # ============================================================

    def createUI(self):

        self.applyStyle()

        central = QWidget()

        self.setCentralWidget(
            central
        )

        central_layout = QVBoxLayout(
            central
        )

        central_layout.setContentsMargins(
            0,
            0,
            0,
            0
        )

        # ========================================================
        # SCROLL AREA
        # ========================================================

        scroll = QScrollArea()

        scroll.setWidgetResizable(
            True
        )

        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        central_layout.addWidget(
            scroll
        )

        content = QWidget()

        main_layout = QVBoxLayout(
            content
        )

        main_layout.setContentsMargins(
            20,
            20,
            20,
            40
        )

        main_layout.setSpacing(
            14
        )

        # ========================================================
        # HEADER
        # ========================================================

        header = QFrame()

        header.setStyleSheet(
            f"""
            QFrame {{
                background-color: {self.PANEL};
                border: 1px solid {self.BORDER};
                border-top: 3px solid {self.CYAN};
                border-radius: 10px;
            }}
            """
        )

        header_layout = QVBoxLayout(
            header
        )

        header_layout.setContentsMargins(
            18,
            14,
            18,
            14
        )

        title = QLabel(
            "CUBESAT GROUND STATION"
        )

        title_font = QFont(
            "Segoe UI"
        )

        title_font.setPointSize(
            25
        )

        title_font.setBold(
            True
        )

        title.setFont(
            title_font
        )

        title.setAlignment(
            Qt.AlignCenter
        )

        title.setStyleSheet(
            f"""
            color: {self.WHITE};
            letter-spacing: 2px;
            border: none;
            """
        )

        header_layout.addWidget(
            title
        )

        subtitle = QLabel(
            "TELEMETRY • COMMUNICATION • "
            "COMMAND & CONTROL"
        )

        subtitle.setAlignment(
            Qt.AlignCenter
        )

        subtitle.setStyleSheet(
            f"""
            color: {self.CYAN};
            font-size: 9pt;
            letter-spacing: 3px;
            border: none;
            """
        )

        header_layout.addWidget(
            subtitle
        )

        # ========================================================
        # MISSION INFORMATION
        # ========================================================

        mission_layout = QGridLayout()

        mission_layout.setSpacing(
            10
        )

        self.satellite_id_value = (
            self.createHeaderValue(
                mission_layout,
                0,
                0,
                "SATELLITE ID",
                self.satellite_id,
                self.CYAN
            )
        )

        self.mission_time_value = (
            self.createHeaderValue(
                mission_layout,
                0,
                1,
                "MISSION TIME",
                "00:00:00",
                self.BLUE
            )
        )

        self.uptime_value = (
            self.createHeaderValue(
                mission_layout,
                0,
                2,
                "SESSION UPTIME",
                "00:00:00",
                self.PURPLE
            )
        )

        self.packet_rate_value = (
            self.createHeaderValue(
                mission_layout,
                0,
                3,
                "PACKET RATE",
                "0.00 Hz",
                self.GREEN
            )
        )

        self.sequence_value = (
            self.createHeaderValue(
                mission_layout,
                0,
                4,
                "CURRENT SEQUENCE",
                "--",
                self.ORANGE
            )
        )

        header_layout.addLayout(
            mission_layout
        )

        main_layout.addWidget(
            header
        )

        # ========================================================
        # SERIAL COMMUNICATION
        # ========================================================

        connection_box = QGroupBox(
            "SERIAL COMMUNICATION"
        )

        connection_layout = QGridLayout(
            connection_box
        )

        connection_layout.setSpacing(
            10
        )

        connection_layout.addWidget(
            QLabel("COM PORT"),
            0,
            0
        )

        self.port_combo = QComboBox()

        self.port_combo.setMinimumWidth(
            180
        )

        connection_layout.addWidget(
            self.port_combo,
            0,
            1
        )

        connection_layout.addWidget(
            QLabel("BAUD RATE"),
            0,
            2
        )

        self.baud_combo = QComboBox()

        self.baud_combo.addItems([
            "9600",
            "19200",
            "38400",
            "57600",
            "115200"
        ])

        self.baud_combo.setCurrentText(
            "9600"
        )

        connection_layout.addWidget(
            self.baud_combo,
            0,
            3
        )

        self.refresh_button = QPushButton(
            "REFRESH PORTS"
        )

        self.refresh_button.clicked.connect(
            self.refreshPorts
        )

        connection_layout.addWidget(
            self.refresh_button,
            0,
            4
        )

        self.connect_button = QPushButton(
            "CONNECT"
        )

        self.connect_button.clicked.connect(
            self.connectSerial
        )

        connection_layout.addWidget(
            self.connect_button,
            0,
            5
        )

        self.disconnect_button = QPushButton(
            "DISCONNECT"
        )

        self.disconnect_button.clicked.connect(
            self.disconnectSerial
        )

        connection_layout.addWidget(
            self.disconnect_button,
            0,
            6
        )

        connection_layout.addWidget(
            QLabel("CONNECTION"),
            1,
            0
        )

        self.connection_status = QLabel(
            "● DISCONNECTED"
        )

        connection_layout.addWidget(
            self.connection_status,
            1,
            1,
            1,
            2
        )

        connection_layout.addWidget(
            QLabel("DATA SOURCE"),
            1,
            3
        )

        self.data_source = QLabel(
            "● NONE"
        )

        connection_layout.addWidget(
            self.data_source,
            1,
            4,
            1,
            3
        )

        main_layout.addWidget(
            connection_box
        )

        # ========================================================
        # SIMULATION
        # ========================================================

        simulation_box = QGroupBox(
            "SATELLITE SIMULATION"
        )

        simulation_layout = QHBoxLayout(
            simulation_box
        )

        self.start_button = QPushButton(
            "▶  START SIMULATION"
        )

        self.start_button.clicked.connect(
            self.startSimulation
        )

        simulation_layout.addWidget(
            self.start_button
        )

        self.stop_button = QPushButton(
            "■  STOP SIMULATION"
        )

        self.stop_button.clicked.connect(
            self.stopSimulation
        )

        simulation_layout.addWidget(
            self.stop_button
        )

        simulation_layout.addStretch()

        main_layout.addWidget(
            simulation_box
        )

        # ========================================================
        # COMMAND & CONTROL
        # ========================================================

        command_box = QGroupBox(
            "COMMAND & CONTROL"
        )

        command_layout = QVBoxLayout(
            command_box
        )

        command_layout.setSpacing(
            10
        )

        # --------------------------------------------------------
        # First row
        # --------------------------------------------------------

        command_row_1 = QHBoxLayout()

        self.ping_button = QPushButton(
            "PING"
        )

        self.ping_button.clicked.connect(
            lambda:
            self.sendCommand(
                CommandType.PING
            )
        )

        command_row_1.addWidget(
            self.ping_button
        )

        self.request_telemetry_button = (
            QPushButton(
                "REQUEST TELEMETRY"
            )
        )

        self.request_telemetry_button.clicked.connect(
            lambda:
            self.sendCommand(
                CommandType.REQUEST_TELEMETRY
            )
        )

        command_row_1.addWidget(
            self.request_telemetry_button
        )

        command_layout.addLayout(
            command_row_1
        )

        # --------------------------------------------------------
        # Second row
        # --------------------------------------------------------

        command_row_2 = QHBoxLayout()

        self.normal_mode_button = QPushButton(
            "NORMAL MODE"
        )

        self.normal_mode_button.clicked.connect(
            lambda:
            self.sendCommand(
                CommandType.NORMAL_MODE
            )
        )

        command_row_2.addWidget(
            self.normal_mode_button
        )

        self.safe_mode_button = QPushButton(
            "SAFE MODE"
        )

        self.safe_mode_button.clicked.connect(
            lambda:
            self.sendCommand(
                CommandType.SAFE_MODE
            )
        )

        command_row_2.addWidget(
            self.safe_mode_button
        )

        self.reset_button = QPushButton(
            "RESET SATELLITE"
        )

        self.reset_button.clicked.connect(
            self.sendResetCommand
        )

        command_row_2.addWidget(
            self.reset_button
        )

        command_layout.addLayout(
            command_row_2
        )

        # --------------------------------------------------------
        # Command information
        # --------------------------------------------------------

        command_info = QGridLayout()

        command_info.addWidget(
            QLabel("LAST COMMAND"),
            0,
            0
        )

        self.last_command_value = QLabel(
            "--"
        )

        command_info.addWidget(
            self.last_command_value,
            0,
            1
        )

        command_info.addWidget(
            QLabel("COMMAND SEQUENCE"),
            0,
            2
        )

        self.command_sequence_value = QLabel(
            "--"
        )

        command_info.addWidget(
            self.command_sequence_value,
            0,
            3
        )

        command_info.addWidget(
            QLabel("RESPONSE"),
            1,
            0
        )

        self.command_response_value = QLabel(
            "● WAITING"
        )

        command_info.addWidget(
            self.command_response_value,
            1,
            1
        )

        command_info.addWidget(
            QLabel("SATELLITE MODE"),
            1,
            2
        )

        self.satellite_mode_value = QLabel(
            "NORMAL"
        )

        command_info.addWidget(
            self.satellite_mode_value,
            1,
            3
        )

        command_layout.addLayout(
            command_info
        )

        # --------------------------------------------------------
        # Command log
        # --------------------------------------------------------

        self.command_log_label = QLabel(
            "Command console ready."
        )

        self.command_log_label.setWordWrap(
            True
        )

        self.command_log_label.setMinimumHeight(
            45
        )

        self.command_log_label.setStyleSheet(
            f"""
            color: {self.MUTED};
            background-color: #0D141A;
            border: 1px solid {self.BORDER};
            border-radius: 6px;
            padding: 8px;
            """
        )

        command_layout.addWidget(
            self.command_log_label
        )

        main_layout.addWidget(
            command_box
        )

        # ========================================================
        # LIVE TELEMETRY
        # ========================================================

        telemetry_box = QGroupBox(
            "LIVE TELEMETRY"
        )

        telemetry_layout = QGridLayout(
            telemetry_box
        )

        telemetry_layout.setSpacing(
            9
        )

        self.temperature_value = (
            self.createTelemetryCard(
                telemetry_layout,
                0,
                0,
                "TEMPERATURE",
                "0.0 °C",
                self.CYAN
            )
        )

        self.humidity_value = (
            self.createTelemetryCard(
                telemetry_layout,
                0,
                1,
                "HUMIDITY",
                "0.0 %",
                self.BLUE
            )
        )

        self.pressure_value = (
            self.createTelemetryCard(
                telemetry_layout,
                0,
                2,
                "PRESSURE",
                "0.0 hPa",
                self.PURPLE
            )
        )

        self.voltage_value = (
            self.createTelemetryCard(
                telemetry_layout,
                1,
                0,
                "BATTERY VOLTAGE",
                "0.00 V",
                self.GREEN
            )
        )

        self.current_value = (
            self.createTelemetryCard(
                telemetry_layout,
                1,
                1,
                "BATTERY CURRENT",
                "0.00 A",
                self.ORANGE
            )
        )

        self.accel_x_value = (
            self.createTelemetryCard(
                telemetry_layout,
                1,
                2,
                "ACCELERATION X",
                "0.00 g",
                self.CYAN
            )
        )

        self.accel_y_value = (
            self.createTelemetryCard(
                telemetry_layout,
                2,
                0,
                "ACCELERATION Y",
                "0.00 g",
                self.BLUE
            )
        )

        self.accel_z_value = (
            self.createTelemetryCard(
                telemetry_layout,
                2,
                1,
                "ACCELERATION Z",
                "0.00 g",
                self.PURPLE
            )
        )

        self.gyro_x_value = (
            self.createTelemetryCard(
                telemetry_layout,
                2,
                2,
                "GYROSCOPE X",
                "0.00 °/s",
                self.CYAN
            )
        )

        self.gyro_y_value = (
            self.createTelemetryCard(
                telemetry_layout,
                3,
                0,
                "GYROSCOPE Y",
                "0.00 °/s",
                self.BLUE
            )
        )

        self.gyro_z_value = (
            self.createTelemetryCard(
                telemetry_layout,
                3,
                1,
                "GYROSCOPE Z",
                "0.00 °/s",
                self.PURPLE
            )
        )

        main_layout.addWidget(
            telemetry_box
        )

        # ========================================================
        # PACKET STATISTICS
        # ========================================================

        statistics_box = QGroupBox(
            "PACKET STATISTICS"
        )

        statistics_layout = QGridLayout(
            statistics_box
        )

        self.packets_received_value = (
            self.createStatisticCard(
                statistics_layout,
                0,
                0,
                "PACKETS RECEIVED",
                "0",
                self.CYAN
            )
        )

        self.packets_lost_value = (
            self.createStatisticCard(
                statistics_layout,
                0,
                1,
                "PACKETS LOST",
                "0",
                self.GREEN
            )
        )

        self.packet_loss_rate_value = (
            self.createStatisticCard(
                statistics_layout,
                0,
                2,
                "LOSS RATE",
                "0.00 %",
                self.GREEN
            )
        )

        self.crc_errors_value = (
            self.createStatisticCard(
                statistics_layout,
                1,
                0,
                "CRC ERRORS",
                "0",
                self.GREEN
            )
        )

        self.duplicate_packets_value = (
            self.createStatisticCard(
                statistics_layout,
                1,
                1,
                "DUPLICATES",
                "0",
                self.PURPLE
            )
        )

        self.invalid_packets_value = (
            self.createStatisticCard(
                statistics_layout,
                1,
                2,
                "INVALID PACKETS",
                "0",
                self.RED
            )
        )

        main_layout.addWidget(
            statistics_box
        )

        # ========================================================
        # SYSTEM STATUS
        # ========================================================

        status_box = QGroupBox(
            "SYSTEM STATUS"
        )

        status_layout = QGridLayout(
            status_box
        )

        status_layout.addWidget(
            QLabel("PACKET STATUS"),
            0,
            0
        )

        self.packet_status_value = QLabel(
            "● WAITING"
        )

        status_layout.addWidget(
            self.packet_status_value,
            0,
            1
        )

        status_layout.addWidget(
            QLabel("SYSTEM"),
            0,
            2
        )

        self.status_value = QLabel(
            "● IDLE"
        )

        status_layout.addWidget(
            self.status_value,
            0,
            3
        )

        status_layout.addWidget(
            QLabel("LOGGING"),
            1,
            0
        )

        self.logging_status_value = QLabel(
            "● READY"
        )

        status_layout.addWidget(
            self.logging_status_value,
            1,
            1
        )

        status_layout.addWidget(
            QLabel("LAST PACKET"),
            1,
            2
        )

        self.last_packet_time_value = QLabel(
            "--:--:--"
        )

        status_layout.addWidget(
            self.last_packet_time_value,
            1,
            3
        )

        main_layout.addWidget(
            status_box
        )

        # ========================================================
        # TELEMETRY HISTORY
        # ========================================================

        history_box = QGroupBox(
            "TELEMETRY HISTORY"
        )

        history_layout = QVBoxLayout(
            history_box
        )

        history_controls = QHBoxLayout()

        self.refresh_history_button = QPushButton(
            "↻  REFRESH HISTORY"
        )

        self.refresh_history_button.clicked.connect(
            self.refreshHistory
        )

        history_controls.addWidget(
            self.refresh_history_button
        )

        self.export_button = QPushButton(
            "↓  EXPORT CSV"
        )

        self.export_button.clicked.connect(
            self.exportCSV
        )

        history_controls.addWidget(
            self.export_button
        )

        self.clear_log_button = QPushButton(
            "✕  CLEAR LOG"
        )

        self.clear_log_button.clicked.connect(
            self.clearLog
        )

        history_controls.addWidget(
            self.clear_log_button
        )

        history_controls.addStretch()

        self.history_count_label = QLabel(
            "Records: 0"
        )

        history_controls.addWidget(
            self.history_count_label
        )

        history_layout.addLayout(
            history_controls
        )

        self.history_table = QTableWidget()

        self.history_table.setColumnCount(
            13
        )

        self.history_table.setHorizontalHeaderLabels([
            "Timestamp",
            "Seq",
            "Temp °C",
            "Humidity %",
            "Pressure hPa",
            "Battery V",
            "Battery A",
            "Accel X",
            "Accel Y",
            "Accel Z",
            "Gyro X",
            "Gyro Y",
            "Gyro Z"
        ])

        self.history_table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )

        self.history_table.setSelectionBehavior(
            QTableWidget.SelectRows
        )

        self.history_table.setAlternatingRowColors(
            True
        )

        self.history_table.setMinimumHeight(
            300
        )

        self.history_table.setMaximumHeight(
            420
        )

        self.history_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Interactive
        )

        self.history_table.horizontalHeader().setStretchLastSection(
            True
        )

        history_layout.addWidget(
            self.history_table
        )

        main_layout.addWidget(
            history_box
        )

        # ========================================================
        # GRAPHS
        # ========================================================

        graph_box = QGroupBox(
            "LIVE TELEMETRY GRAPHS"
        )

        graph_layout = QVBoxLayout(
            graph_box
        )

        graph_layout.setContentsMargins(
            10,
            15,
            10,
            15
        )

        # --------------------------------------------------------
        # Temperature
        # --------------------------------------------------------

        self.temperature_plot = self.createPlot(
            "TEMPERATURE / HUMIDITY"
        )

        self.temperature_curve = (
            self.temperature_plot.plot(
                pen=pg.mkPen(
                    self.CYAN,
                    width=2
                )
            )
        )

        self.humidity_curve = (
            self.temperature_plot.plot(
                pen=pg.mkPen(
                    self.BLUE,
                    width=2
                )
            )
        )

        graph_layout.addWidget(
            self.temperature_plot
        )

        # --------------------------------------------------------
        # Battery
        # --------------------------------------------------------

        self.battery_plot = self.createPlot(
            "BATTERY VOLTAGE / CURRENT"
        )

        self.voltage_curve = (
            self.battery_plot.plot(
                pen=pg.mkPen(
                    self.GREEN,
                    width=2
                )
            )
        )

        self.current_curve = (
            self.battery_plot.plot(
                pen=pg.mkPen(
                    self.ORANGE,
                    width=2
                )
            )
        )

        graph_layout.addWidget(
            self.battery_plot
        )

        # --------------------------------------------------------
        # Accelerometer
        # --------------------------------------------------------

        self.accel_plot = self.createPlot(
            "ACCELEROMETER X / Y / Z"
        )

        self.accel_x_curve = (
            self.accel_plot.plot(
                pen=pg.mkPen(
                    self.CYAN,
                    width=2
                )
            )
        )

        self.accel_y_curve = (
            self.accel_plot.plot(
                pen=pg.mkPen(
                    self.BLUE,
                    width=2
                )
            )
        )

        self.accel_z_curve = (
            self.accel_plot.plot(
                pen=pg.mkPen(
                    self.PURPLE,
                    width=2
                )
            )
        )

        graph_layout.addWidget(
            self.accel_plot
        )

        # --------------------------------------------------------
        # Gyroscope
        # --------------------------------------------------------

        self.gyro_plot = self.createPlot(
            "GYROSCOPE X / Y / Z"
        )

        self.gyro_x_curve = (
            self.gyro_plot.plot(
                pen=pg.mkPen(
                    self.CYAN,
                    width=2
                )
            )
        )

        self.gyro_y_curve = (
            self.gyro_plot.plot(
                pen=pg.mkPen(
                    self.BLUE,
                    width=2
                )
            )
        )

        self.gyro_z_curve = (
            self.gyro_plot.plot(
                pen=pg.mkPen(
                    self.PURPLE,
                    width=2
                )
            )
        )

        graph_layout.addWidget(
            self.gyro_plot
        )

        main_layout.addWidget(
            graph_box
        )

        # ========================================================
        # FOOTER
        # ========================================================

        footer = QLabel(
            "CUBESAT TELEMETRY GROUND SEGMENT • COD-01"
        )

        footer.setAlignment(
            Qt.AlignCenter
        )

        footer.setStyleSheet(
            f"""
            color: {self.MUTED};
            font-size: 8pt;
            padding: 10px;
            """
        )

        main_layout.addWidget(
            footer
        )

        scroll.setWidget(
            content
        )

    # ============================================================
    # HEADER CARD
    # ============================================================

    def createHeaderValue(
        self,
        layout,
        row,
        column,
        title,
        value,
        accent
    ):

        frame = QFrame()

        frame.setStyleSheet(
            f"""
            QFrame {{
                background-color: {self.CARD};
                border: 1px solid {self.BORDER};
                border-radius: 6px;
            }}
            """
        )

        frame_layout = QVBoxLayout(
            frame
        )

        frame_layout.setContentsMargins(
            8,
            5,
            8,
            5
        )

        title_label = QLabel(
            title
        )

        title_label.setAlignment(
            Qt.AlignCenter
        )

        title_label.setStyleSheet(
            f"""
            color: {self.MUTED};
            font-size: 7pt;
            font-weight: bold;
            background: transparent;
            border: none;
            """
        )

        value_label = QLabel(
            value
        )

        value_label.setAlignment(
            Qt.AlignCenter
        )

        value_label.setStyleSheet(
            f"""
            color: {accent};
            font-size: 11pt;
            font-weight: bold;
            background: transparent;
            border: none;
            """
        )

        frame_layout.addWidget(
            title_label
        )

        frame_layout.addWidget(
            value_label
        )

        layout.addWidget(
            frame,
            row,
            column
        )

        return value_label

    # ============================================================
    # TELEMETRY CARD
    # ============================================================

    def createTelemetryCard(
        self,
        layout,
        row,
        column,
        title,
        initial_value,
        accent
    ):

        frame = QFrame()

        frame.setMinimumHeight(
            85
        )

        frame.setStyleSheet(
            f"""
            QFrame {{
                background-color: {self.CARD};
                border: 1px solid {self.BORDER};
                border-left: 3px solid {accent};
                border-radius: 7px;
            }}
            """
        )

        card_layout = QVBoxLayout(
            frame
        )

        title_label = QLabel(
            title
        )

        title_label.setAlignment(
            Qt.AlignCenter
        )

        title_label.setStyleSheet(
            f"""
            color: {self.MUTED};
            font-size: 8pt;
            font-weight: bold;
            background: transparent;
            border: none;
            """
        )

        value_label = QLabel(
            initial_value
        )

        value_label.setAlignment(
            Qt.AlignCenter
        )

        value_font = QFont(
            "Segoe UI"
        )

        value_font.setPointSize(
            15
        )

        value_font.setBold(
            True
        )

        value_label.setFont(
            value_font
        )

        value_label.setStyleSheet(
            f"""
            color: {accent};
            background: transparent;
            border: none;
            """
        )

        card_layout.addWidget(
            title_label
        )

        card_layout.addWidget(
            value_label
        )

        layout.addWidget(
            frame,
            row,
            column
        )

        return value_label

    # ============================================================
    # STATISTIC CARD
    # ============================================================

    def createStatisticCard(
        self,
        layout,
        row,
        column,
        title,
        value,
        accent
    ):

        frame = QFrame()

        frame.setMinimumHeight(
            70
        )

        frame.setStyleSheet(
            f"""
            QFrame {{
                background-color: {self.CARD};
                border: 1px solid {self.BORDER};
                border-left: 3px solid {accent};
                border-radius: 7px;
            }}
            """
        )

        card_layout = QVBoxLayout(
            frame
        )

        title_label = QLabel(
            title
        )

        title_label.setAlignment(
            Qt.AlignCenter
        )

        title_label.setStyleSheet(
            f"""
            color: {self.MUTED};
            font-size: 7pt;
            font-weight: bold;
            background: transparent;
            border: none;
            """
        )

        value_label = QLabel(
            value
        )

        value_label.setAlignment(
            Qt.AlignCenter
        )

        value_label.setStyleSheet(
            f"""
            color: {accent};
            font-size: 14pt;
            font-weight: bold;
            background: transparent;
            border: none;
            """
        )

        card_layout.addWidget(
            title_label
        )

        card_layout.addWidget(
            value_label
        )

        layout.addWidget(
            frame,
            row,
            column
        )

        return value_label

    # ============================================================
    # GRAPH
    # ============================================================

    def createPlot(
        self,
        title
    ):

        plot = pg.PlotWidget()

        plot.setMinimumHeight(
            280
        )

        plot.setMaximumHeight(
            320
        )

        plot.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        plot.setBackground(
            self.BG
        )

        plot.setTitle(
            title,
            color=self.WHITE,
            size="11pt"
        )

        plot.showGrid(
            x=True,
            y=True,
            alpha=0.20
        )

        plot.setLabel(
            "bottom",
            "TIME",
            units="s"
        )

        plot.getAxis(
            "left"
        ).setTextPen(
            pg.mkPen(
                self.MUTED
            )
        )

        plot.getAxis(
            "bottom"
        ).setTextPen(
            pg.mkPen(
                self.MUTED
            )
        )

        plot.getAxis(
            "left"
        ).setPen(
            pg.mkPen(
                self.BORDER
            )
        )

        plot.getAxis(
            "bottom"
        ).setPen(
            pg.mkPen(
                self.BORDER
            )
        )

        return plot

    # ============================================================
    # PORTS
    # ============================================================

    def refreshPorts(self):

        try:

            ports = (
                self.serial_manager.scan_ports()
            )

        except Exception as e:

            print(
                "Port scan error:",
                e
            )

            ports = []

        self.port_combo.clear()

        if ports:

            self.port_combo.addItems(
                ports
            )

            self.setConnectionStatus(
                "● DISCONNECTED",
                self.MUTED
            )

        else:

            self.port_combo.addItem(
                "No Ports Available"
            )

            self.setConnectionStatus(
                "● NO USB SERIAL PORT",
                self.RED
            )

    # ============================================================
    # CONNECT SERIAL
    # ============================================================

    def connectSerial(self):

        port = (
            self.port_combo.currentText()
        )

        if (
            not port
            or port == "No Ports Available"
        ):

            self.setConnectionStatus(
                "● NO USB SERIAL PORT",
                self.RED
            )

            return

        try:

            baudrate = int(
                self.baud_combo.currentText()
            )

        except ValueError:

            self.setConnectionStatus(
                "● INVALID BAUD",
                self.RED
            )

            return

        if self.simulation_timer.isActive():

            self.simulation_timer.stop()

        self.resetPacketStatistics()

        try:

            success = (
                self.serial_manager.connect(
                    port,
                    baudrate
                )
            )

        except Exception as e:

            print(
                "Serial connection error:",
                e
            )

            success = False

        if success:

            self.session_start_time = (
                time.time()
            )

            self.graph_start_time = (
                time.time()
            )

            self.mission_timer.start(
                1000
            )

            self.packet_rate_timer.start(
                1000
            )

            self.serial_timer.start(
                50
            )

            self.history_timer.start(
                5000
            )

            self.setConnectionStatus(
                f"● CONNECTED: {port}",
                self.GREEN
            )

            self.setStatus(
                "● WAITING FOR TELEMETRY",
                self.CYAN
            )

            self.setPacketStatus(
                "● WAITING",
                self.CYAN
            )

            self.setDataSource(
                "● LIVE SERIAL",
                self.GREEN
            )

            self.logging_status_value.setText(
                "● LOGGING READY"
            )

            self.updateCommandUI()

        else:

            self.setConnectionStatus(
                "● CONNECTION FAILED",
                self.RED
            )

            self.setStatus(
                "● SERIAL ERROR",
                self.RED
            )

    # ============================================================
    # DISCONNECT
    # ============================================================

    def disconnectSerial(self):

        self.serial_timer.stop()

        self.history_timer.stop()

        self.packet_rate_timer.stop()

        try:

            self.serial_manager.disconnect()

        except Exception as e:

            print(
                "Disconnect error:",
                e
            )

        self.setConnectionStatus(
            "● DISCONNECTED",
            self.MUTED
        )

        self.setStatus(
            "● IDLE",
            self.MUTED
        )

        self.setPacketStatus(
            "● IDLE",
            self.MUTED
        )

        self.setDataSource(
            "● NONE",
            self.MUTED
        )

        self.pending_command = None
        self.pending_command_sequence = None
        self.pending_command_time = None

        self.updateCommandUI()

    # ============================================================
    # START SIMULATION
    # ============================================================

    def startSimulation(self):

        if self.serial_manager.is_connected():

            self.disconnectSerial()

        self.resetPacketStatistics()

        self.resetGraphs()

        # Reset command simulator state.
        self.command_simulator = (
            SatelliteCommandSimulator()
        )

        self.last_command = None
        self.last_command_sequence = None
        self.last_command_response = None

        self.satellite_mode = "NORMAL"

        self.pending_command = None
        self.pending_command_sequence = None
        self.pending_command_time = None

        self.updateCommandUI()

        self.graph_start_time = (
            time.time()
        )

        self.session_start_time = (
            time.time()
        )

        self.mission_timer.start(
            1000
        )

        self.packet_rate_timer.start(
            1000
        )

        self.simulation_timer.start(
            1000
        )

        self.history_timer.start(
            5000
        )

        self.setDataSource(
            "● SIMULATION",
            self.ORANGE
        )

        self.setStatus(
            "● SIMULATION RUNNING",
            self.ORANGE
        )

        self.setPacketStatus(
            "● WAITING",
            self.ORANGE
        )

        self.logging_status_value.setText(
            "● LOGGING ACTIVE"
        )

    # ============================================================
    # STOP SIMULATION
    # ============================================================

    def stopSimulation(self):

        self.simulation_timer.stop()

        self.history_timer.stop()

        self.packet_rate_timer.stop()

        self.pending_command = None
        self.pending_command_sequence = None
        self.pending_command_time = None

        if self.serial_manager.is_connected():

            self.setStatus(
                "● LIVE SERIAL ACTIVE",
                self.GREEN
            )

            self.setDataSource(
                "● LIVE SERIAL",
                self.GREEN
            )

        else:

            self.setStatus(
                "● SIMULATION STOPPED",
                self.MUTED
            )

            self.setDataSource(
                "● NONE",
                self.MUTED
            )

        self.setPacketStatus(
            "● IDLE",
            self.MUTED
        )

        self.updateCommandUI()

    # ============================================================
    # MISSION TIMER
    # ============================================================

    def updateMissionTime(self):

        if self.session_start_time is None:

            return

        elapsed = int(
            time.time()
            - self.session_start_time
        )

        hours = elapsed // 3600

        minutes = (
            elapsed % 3600
        ) // 60

        seconds = (
            elapsed % 60
        )

        mission_time = (
            f"{hours:02d}:"
            f"{minutes:02d}:"
            f"{seconds:02d}"
        )

        self.mission_time_value.setText(
            mission_time
        )

        self.uptime_value.setText(
            mission_time
        )

    # ============================================================
    # PACKET RATE
    # ============================================================

    def updatePacketRate(self):

        current_count = (
            self.packets_received
        )

        packets_this_second = (
            current_count
            - self.last_packet_count
        )

        self.last_packet_count = (
            current_count
        )

        self.packet_rate_value.setText(
            f"{packets_this_second:.2f} Hz"
        )

    # ============================================================
    # RESET STATISTICS
    # ============================================================

    def resetPacketStatistics(self):

        self.packets_received = 0
        self.packets_lost = 0
        self.crc_errors = 0
        self.duplicate_packets = 0
        self.invalid_packets = 0

        self.expected_sequence = None
        self.current_sequence = None

        self.last_packet_count = 0

        self.sequence_value.setText(
            "--"
        )

        self.packet_rate_value.setText(
            "0.00 Hz"
        )

        self.updateStatistics()

    # ============================================================
    # UPDATE STATISTICS
    # ============================================================

    def updateStatistics(self):

        self.packets_received_value.setText(
            str(
                self.packets_received
            )
        )

        self.packets_lost_value.setText(
            str(
                self.packets_lost
            )
        )

        total_expected = (
            self.packets_received
            + self.packets_lost
        )

        if total_expected > 0:

            loss_rate = (
                self.packets_lost
                / total_expected
            ) * 100

        else:

            loss_rate = 0.0

        self.packet_loss_rate_value.setText(
            f"{loss_rate:.2f} %"
        )

        self.crc_errors_value.setText(
            str(
                self.crc_errors
            )
        )

        self.duplicate_packets_value.setText(
            str(
                self.duplicate_packets
            )
        )

        self.invalid_packets_value.setText(
            str(
                self.invalid_packets
            )
        )

    # ============================================================
    # COMMAND UI
    # ============================================================

    def updateCommandUI(self):

        if self.last_command is None:

            self.last_command_value.setText(
                "--"
            )

        else:

            name = self.COMMAND_NAMES.get(
                self.last_command,
                f"UNKNOWN 0x{int(self.last_command):02X}"
            )

            self.last_command_value.setText(
                name
            )

        if self.last_command_sequence is None:

            self.command_sequence_value.setText(
                "--"
            )

        else:

            self.command_sequence_value.setText(
                str(
                    self.last_command_sequence
                )
            )

        self.satellite_mode_value.setText(
            self.satellite_mode
        )

        if self.satellite_mode == "SAFE":

            self.satellite_mode_value.setStyleSheet(
                f"""
                color: {self.ORANGE};
                font-weight: bold;
                """
            )

        else:

            self.satellite_mode_value.setStyleSheet(
                f"""
                color: {self.GREEN};
                font-weight: bold;
                """
            )

    # ============================================================
    # SEND COMMAND
    # ============================================================

    def sendCommand(
        self,
        command
    ):

        # --------------------------------------------------------
        # Don't send another command while one is waiting for
        # an ACK in live serial mode.
        # --------------------------------------------------------

        if (
            self.pending_command_sequence is not None
        ):

            self.setCommandResponse(
                "● COMMAND PENDING",
                self.ORANGE
            )

            return

        try:

            packet = (
                CommandPacketBuilder.build(
                    int(command)
                )
            )

        except Exception as e:

            print(
                "Command build error:",
                e
            )

            self.setCommandResponse(
                "● BUILD ERROR",
                self.RED
            )

            return

        # ========================================================
        # Extract command sequence
        # ========================================================

        sequence = packet[2]

        self.last_command = command

        self.last_command_sequence = sequence

        self.last_command_response = None

        self.pending_command = command

        self.pending_command_sequence = sequence

        self.pending_command_time = time.time()

        command_name = (
            self.COMMAND_NAMES.get(
                command,
                f"UNKNOWN 0x{int(command):02X}"
            )
        )

        self.command_log_label.setText(
            f"TX → {command_name}   "
            f"SEQ={sequence}   "
            f"PACKET="
            + " ".join(
                f"{byte:02X}"
                for byte in packet
            )
        )

        self.setCommandResponse(
            "● WAITING FOR ACK",
            self.ORANGE
        )

        self.updateCommandUI()

        # ========================================================
        # SIMULATION
        # ========================================================

        if self.simulation_timer.isActive():

            try:

                response = (
                    self.command_simulator
                    .process_command(
                        packet
                    )
                )

                if response is None:

                    self.pending_command = None
                    self.pending_command_sequence = None
                    self.pending_command_time = None

                    self.setCommandResponse(
                        "● NO RESPONSE",
                        self.RED
                    )

                    return

                # Handle ACK/NACK.
                self.processCommandResponse(
                    response
                )

                # Request telemetry command causes an
                # immediate telemetry packet in simulation.
                if (
                    command
                    == CommandType.REQUEST_TELEMETRY
                ):

                    QTimer.singleShot(
                        100,
                        self.updateTelemetry
                    )

            except Exception as e:

                print(
                    "Command simulation error:",
                    e
                )

                self.pending_command = None
                self.pending_command_sequence = None
                self.pending_command_time = None

                self.setCommandResponse(
                    "● SIMULATION ERROR",
                    self.RED
                )

            return

        # ========================================================
        # LIVE SERIAL
        # ========================================================

        if self.serial_manager.is_connected():

            try:

                self.serial_manager.send_packet(
                    packet
                )

                self.command_log_label.setText(
                    f"TX → {command_name}   "
                    f"SEQ={sequence}   "
                    f"Waiting for satellite response..."
                )

            except Exception as e:

                print(
                    "Command send error:",
                    e
                )

                self.pending_command = None
                self.pending_command_sequence = None
                self.pending_command_time = None

                self.setCommandResponse(
                    "● SEND ERROR",
                    self.RED
                )

            return

        # ========================================================
        # NO CONNECTION
        # ========================================================

        self.pending_command = None
        self.pending_command_sequence = None
        self.pending_command_time = None

        self.setCommandResponse(
            "● NO SATELLITE CONNECTION",
            self.RED
        )

    # ============================================================
    # RESET COMMAND
    # ============================================================

    def sendResetCommand(self):

        answer = QMessageBox.question(
            self,
            "Reset Satellite",
            "Send RESET command to the satellite?\n\n"
            "This will reset the simulated satellite state.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:

            return

        self.sendCommand(
            CommandType.RESET
        )

    # ============================================================
    # COMMAND RESPONSE
    # ============================================================

    def processCommandResponse(
        self,
        packet
    ):

        if packet is None:

            return False

        try:

            # ----------------------------------------------------
            # Minimum packet:
            #
            # AA TYPE SEQ LENGTH CRC
            # ----------------------------------------------------

            if len(packet) < 5:

                return False

            # ----------------------------------------------------
            # START BYTE
            # ----------------------------------------------------

            if packet[0] != Header.START:

                return False

            packet_type = packet[1]

            sequence = packet[2]

            payload_length = packet[3]

            expected_length = (
                5 + payload_length
            )

            if len(packet) != expected_length:

                return False

            # ----------------------------------------------------
            # CRC
            # ----------------------------------------------------

            received_crc = packet[-1]

            calculated_crc = (
                sum(packet[:-1])
                & 0xFF
            )

            if received_crc != calculated_crc:

                self.crc_errors += 1

                self.updateStatistics()

                self.setCommandResponse(
                    "● RESPONSE CRC ERROR",
                    self.RED
                )

                return False

            # ----------------------------------------------------
            # ACK
            # ----------------------------------------------------

            if packet_type == PacketType.ACK:

                return self.processAck(
                    packet
                )

            # ----------------------------------------------------
            # NACK
            # ----------------------------------------------------

            if packet_type == PacketType.NACK:

                return self.processNack(
                    packet
                )

            return False

        except Exception as e:

            print(
                "Command response error:",
                e
            )

            return False

    # ============================================================
    # ACK
    # ============================================================

    def processAck(
        self,
        packet
    ):

        if len(packet) < 7:

            return False

        sequence = packet[2]

        command = packet[5]

        # --------------------------------------------------------
        # Check against pending command
        # --------------------------------------------------------

        if (
            self.pending_command_sequence
            is not None
            and sequence
            != self.pending_command_sequence
        ):

            self.setCommandResponse(
                "● ACK SEQUENCE MISMATCH",
                self.RED
            )

            return False

        command_name = (
            self.COMMAND_NAMES.get(
                command,
                f"UNKNOWN 0x{command:02X}"
            )
        )

        self.last_command = command

        self.last_command_sequence = sequence

        self.last_command_response = "ACK"

        self.pending_command = None
        self.pending_command_sequence = None
        self.pending_command_time = None

        # --------------------------------------------------------
        # Update satellite mode
        # --------------------------------------------------------

        if command == CommandType.SAFE_MODE:

            self.satellite_mode = "SAFE"

        elif command == CommandType.NORMAL_MODE:

            self.satellite_mode = "NORMAL"

        elif command == CommandType.RESET:

            self.satellite_mode = "NORMAL"

        # --------------------------------------------------------
        # UI
        # --------------------------------------------------------

        self.setCommandResponse(
            "● ACK RECEIVED",
            self.GREEN
        )

        self.command_log_label.setText(
            f"RX ← ACK   "
            f"{command_name}   "
            f"SEQ={sequence}"
        )

        self.setPacketStatus(
            "● COMMAND ACK",
            self.GREEN
        )

        self.updateCommandUI()

        return True

    # ============================================================
    # NACK
    # ============================================================

    def processNack(
        self,
        packet
    ):

        if len(packet) < 8:

            return False

        sequence = packet[2]

        command = packet[5]

        error_code = packet[6]

        command_name = (
            self.COMMAND_NAMES.get(
                command,
                f"UNKNOWN 0x{command:02X}"
            )
        )

        error_names = {
            0x01: "UNKNOWN ERROR",
            0x02: "INVALID LENGTH",
            0x03: "EMPTY COMMAND",
            0x04: "CRC ERROR",
            0x05: "UNKNOWN COMMAND",
        }

        error_name = error_names.get(
            error_code,
            f"ERROR 0x{error_code:02X}"
        )

        self.last_command = command

        self.last_command_sequence = sequence

        self.last_command_response = "NACK"

        self.pending_command = None
        self.pending_command_sequence = None
        self.pending_command_time = None

        self.setCommandResponse(
            f"● NACK: {error_name}",
            self.RED
        )

        self.command_log_label.setText(
            f"RX ← NACK   "
            f"{command_name}   "
            f"SEQ={sequence}   "
            f"{error_name}"
        )

        self.setPacketStatus(
            "● COMMAND NACK",
            self.RED
        )

        self.updateCommandUI()

        return True

    # ============================================================
    # COMMAND TIMEOUT
    # ============================================================

    def checkCommandTimeout(self):

        if self.pending_command_sequence is None:

            return

        if self.pending_command_time is None:

            return

        elapsed = (
            time.time()
            - self.pending_command_time
        )

        # 2 second command timeout.
        if elapsed >= 2.0:

            command_name = (
                self.COMMAND_NAMES.get(
                    self.pending_command,
                    "UNKNOWN"
                )
            )

            sequence = (
                self.pending_command_sequence
            )

            self.pending_command = None
            self.pending_command_sequence = None
            self.pending_command_time = None

            self.last_command_response = (
                "TIMEOUT"
            )

            self.setCommandResponse(
                "● COMMAND TIMEOUT",
                self.RED
            )

            self.command_log_label.setText(
                f"TIMEOUT   "
                f"{command_name}   "
                f"SEQ={sequence}"
            )

    # ============================================================
    # SIMULATION TELEMETRY
    # ============================================================

    def buildSimulationPacket(self):

        telemetry = (
            self.simulator.get_telemetry()
        )

        packet = (
            TelemetryPacketBuilder.build(
                telemetry
            )
        )

        return packet

    # ============================================================
    # SIMULATION UPDATE
    # ============================================================

    def updateTelemetry(self):

        try:

            packet = (
                self.buildSimulationPacket()
            )

            self.processPacket(
                packet,
                "Simulation"
            )

        except Exception as e:

            print(
                "Simulation Error:",
                e
            )

            self.setPacketStatus(
                "● SIMULATION ERROR",
                self.RED
            )

            self.setStatus(
                "● SIMULATION ERROR",
                self.RED
            )

    # ============================================================
    # SERIAL RECEIVE
    # ============================================================

    def receiveSerialPacket(self):

        try:

            while True:

                packet = (
                    self.serial_manager.receive_packet()
                )

                if packet is None:

                    break

                # ------------------------------------------------
                # ACK / NACK packets belong to C2.
                # ------------------------------------------------

                if len(packet) >= 2:

                    packet_type = packet[1]

                    if (
                        packet_type
                        == PacketType.ACK
                        or packet_type
                        == PacketType.NACK
                    ):

                        self.processCommandResponse(
                            packet
                        )

                        continue

                # ------------------------------------------------
                # Everything else should be telemetry.
                # ------------------------------------------------

                self.processPacket(
                    packet,
                    "Live Serial"
                )

        except Exception as e:

            print(
                "Serial receive error:",
                e
            )

    # ============================================================
    # SEQUENCE PROCESSING
    # ============================================================

    def processSequenceNumber(
        self,
        sequence
    ):

        self.current_sequence = sequence

        self.sequence_value.setText(
            str(
                sequence
            )
        )

        if self.expected_sequence is None:

            self.expected_sequence = (
                (sequence + 1) % 256
            )

            return False, 0, True

        if sequence == self.expected_sequence:

            self.expected_sequence = (
                (sequence + 1) % 256
            )

            return False, 0, True

        distance = (
            sequence
            - self.expected_sequence
        ) % 256

        if 0 < distance < 128:

            self.packets_lost += distance

            self.expected_sequence = (
                (sequence + 1) % 256
            )

            return True, distance, True

        self.duplicate_packets += 1

        return False, 0, False

    # ============================================================
    # PROCESS TELEMETRY PACKET
    # ============================================================

    def processPacket(
        self,
        packet,
        source
    ):

        if packet is None:

            return False

        try:

            if len(packet) < 5:

                self.invalid_packets += 1

                self.updateStatistics()

                return False

            # ----------------------------------------------------
            # Don't accidentally parse command/ACK packets as
            # telemetry.
            # ----------------------------------------------------

            packet_type = packet[1]

            if packet_type != PacketType.TELEMETRY:

                return False

            sequence = packet[2]

            try:

                telemetry = (
                    self.parser.parse(
                        packet
                    )
                )

            except Exception as e:

                self.crc_errors += 1

                self.updateStatistics()

                print(
                    "Telemetry packet rejected:",
                    e
                )

                self.setPacketStatus(
                    "● CRC ERROR",
                    self.RED
                )

                return False

            (
                packet_loss,
                lost_count,
                valid_sequence
            ) = self.processSequenceNumber(
                sequence
            )

            if not valid_sequence:

                self.updateStatistics()

                self.setPacketStatus(
                    "● DUPLICATE / OUT OF ORDER",
                    self.ORANGE
                )

                return False

            # ----------------------------------------------------
            # LOG
            # ----------------------------------------------------

            try:

                self.telemetry_logger.log(
                    telemetry,
                    sequence
                )

                self.logging_status_value.setText(
                    "● LOGGING ACTIVE"
                )

                self.logging_status_value.setStyleSheet(
                    f"""
                    color: {self.GREEN};
                    font-weight: bold;
                    """
                )

            except Exception as e:

                print(
                    "Logging error:",
                    e
                )

                self.logging_status_value.setText(
                    "● LOGGING ERROR"
                )

                self.logging_status_value.setStyleSheet(
                    f"""
                    color: {self.RED};
                    font-weight: bold;
                    """
                )

            # ----------------------------------------------------
            # LIVE DISPLAY
            # ----------------------------------------------------

            self.updateTelemetryDisplay(
                telemetry
            )

            # ----------------------------------------------------
            # GRAPH THROTTLING
            # ----------------------------------------------------

            self.latest_telemetry = telemetry

            self.graph_update_pending = True

            # ----------------------------------------------------
            # Statistics
            # ----------------------------------------------------

            self.packets_received += 1

            self.last_packet_time_value.setText(
                time.strftime(
                    "%H:%M:%S"
                )
            )

            self.updateStatistics()

            # ----------------------------------------------------
            # Status
            # ----------------------------------------------------

            if packet_loss:

                self.setPacketStatus(
                    f"● PACKET LOSS: {lost_count}",
                    self.RED
                )

            else:

                self.setPacketStatus(
                    "● CRC OK",
                    self.GREEN
                )

            if source == "Simulation":

                self.setDataSource(
                    "● SIMULATION",
                    self.ORANGE
                )

                self.setStatus(
                    "● SIMULATION RUNNING",
                    self.ORANGE
                )

            else:

                self.setDataSource(
                    "● LIVE SERIAL",
                    self.GREEN
                )

                self.setStatus(
                    "● LIVE TELEMETRY",
                    self.GREEN
                )

            return True

        except Exception as e:

            self.invalid_packets += 1

            self.updateStatistics()

            print(
                "Packet processing error:",
                e
            )

            self.setPacketStatus(
                "● INVALID PACKET",
                self.RED
            )

            return False

    # ============================================================
    # TELEMETRY DISPLAY
    # ============================================================

    def updateTelemetryDisplay(
        self,
        telemetry
    ):

        self.temperature_value.setText(
            f"{telemetry.temperature:.1f} °C"
        )

        self.humidity_value.setText(
            f"{telemetry.humidity:.1f} %"
        )

        self.pressure_value.setText(
            f"{telemetry.pressure:.1f} hPa"
        )

        self.voltage_value.setText(
            f"{telemetry.battery_voltage:.2f} V"
        )

        self.current_value.setText(
            f"{telemetry.battery_current:.2f} A"
        )

        self.accel_x_value.setText(
            f"{telemetry.accel_x:.2f} g"
        )

        self.accel_y_value.setText(
            f"{telemetry.accel_y:.2f} g"
        )

        self.accel_z_value.setText(
            f"{telemetry.accel_z:.2f} g"
        )

        self.gyro_x_value.setText(
            f"{telemetry.gyro_x:.2f} °/s"
        )

        self.gyro_y_value.setText(
            f"{telemetry.gyro_y:.2f} °/s"
        )

        self.gyro_z_value.setText(
            f"{telemetry.gyro_z:.2f} °/s"
        )

    # ============================================================
    # GRAPH TIMER
    # ============================================================

    def updateGraphTimer(self):

        if not self.graph_update_pending:

            return

        if self.latest_telemetry is None:

            return

        self.updateGraphs(
            self.latest_telemetry
        )

        self.graph_update_pending = False

    # ============================================================
    # GRAPH UPDATE
    # ============================================================

    def updateGraphs(
        self,
        telemetry
    ):

        current_time = (
            time.time()
            - self.graph_start_time
        )

        self.graph_time.append(
            current_time
        )

        self.temperature_data.append(
            telemetry.temperature
        )

        self.humidity_data.append(
            telemetry.humidity
        )

        self.voltage_data.append(
            telemetry.battery_voltage
        )

        self.current_data.append(
            telemetry.battery_current
        )

        self.accel_x_data.append(
            telemetry.accel_x
        )

        self.accel_y_data.append(
            telemetry.accel_y
        )

        self.accel_z_data.append(
            telemetry.accel_z
        )

        self.gyro_x_data.append(
            telemetry.gyro_x
        )

        self.gyro_y_data.append(
            telemetry.gyro_y
        )

        self.gyro_z_data.append(
            telemetry.gyro_z
        )

        # --------------------------------------------------------
        # Limit graph buffer
        # --------------------------------------------------------

        if len(
            self.graph_time
        ) > self.max_graph_points:

            self.graph_time = (
                self.graph_time[
                    -self.max_graph_points:
                ]
            )

            self.temperature_data = (
                self.temperature_data[
                    -self.max_graph_points:
                ]
            )

            self.humidity_data = (
                self.humidity_data[
                    -self.max_graph_points:
                ]
            )

            self.voltage_data = (
                self.voltage_data[
                    -self.max_graph_points:
                ]
            )

            self.current_data = (
                self.current_data[
                    -self.max_graph_points:
                ]
            )

            self.accel_x_data = (
                self.accel_x_data[
                    -self.max_graph_points:
                ]
            )

            self.accel_y_data = (
                self.accel_y_data[
                    -self.max_graph_points:
                ]
            )

            self.accel_z_data = (
                self.accel_z_data[
                    -self.max_graph_points:
                ]
            )

            self.gyro_x_data = (
                self.gyro_x_data[
                    -self.max_graph_points:
                ]
            )

            self.gyro_y_data = (
                self.gyro_y_data[
                    -self.max_graph_points:
                ]
            )

            self.gyro_z_data = (
                self.gyro_z_data[
                    -self.max_graph_points:
                ]
            )

        # --------------------------------------------------------
        # Update curves
        # --------------------------------------------------------

        self.temperature_curve.setData(
            self.graph_time,
            self.temperature_data
        )

        self.humidity_curve.setData(
            self.graph_time,
            self.humidity_data
        )

        self.voltage_curve.setData(
            self.graph_time,
            self.voltage_data
        )

        self.current_curve.setData(
            self.graph_time,
            self.current_data
        )

        self.accel_x_curve.setData(
            self.graph_time,
            self.accel_x_data
        )

        self.accel_y_curve.setData(
            self.graph_time,
            self.accel_y_data
        )

        self.accel_z_curve.setData(
            self.graph_time,
            self.accel_z_data
        )

        self.gyro_x_curve.setData(
            self.graph_time,
            self.gyro_x_data
        )

        self.gyro_y_curve.setData(
            self.graph_time,
            self.gyro_y_data
        )

        self.gyro_z_curve.setData(
            self.graph_time,
            self.gyro_z_data
        )

    # ============================================================
    # RESET GRAPHS
    # ============================================================

    def resetGraphs(self):

        self.graph_time.clear()

        self.temperature_data.clear()
        self.humidity_data.clear()

        self.voltage_data.clear()
        self.current_data.clear()

        self.accel_x_data.clear()
        self.accel_y_data.clear()
        self.accel_z_data.clear()

        self.gyro_x_data.clear()
        self.gyro_y_data.clear()
        self.gyro_z_data.clear()

        self.temperature_curve.clear()
        self.humidity_curve.clear()

        self.voltage_curve.clear()
        self.current_curve.clear()

        self.accel_x_curve.clear()
        self.accel_y_curve.clear()
        self.accel_z_curve.clear()

        self.gyro_x_curve.clear()
        self.gyro_y_curve.clear()
        self.gyro_z_curve.clear()

        self.latest_telemetry = None

        self.graph_update_pending = False

    # ============================================================
    # HISTORY
    # ============================================================

    def refreshHistory(self):

        if not self.log_file.exists():

            self.history_table.setRowCount(
                0
            )

            self.history_count_label.setText(
                "Records: 0"
            )

            return

        try:

            if self.telemetry_logger.is_logging():

                try:

                    self.telemetry_logger.file.flush()

                except Exception:

                    pass

            latest_rows = []

            with open(
                self.log_file,
                "r",
                newline="",
                encoding="utf-8"
            ) as file:

                reader = csv.reader(
                    file
                )

                header = next(
                    reader,
                    None
                )

                if header is None:

                    return

                for row in reader:

                    latest_rows.append(
                        row
                    )

                    if len(
                        latest_rows
                    ) > 50:

                        latest_rows.pop(
                            0
                        )

            self.history_table.setUpdatesEnabled(
                False
            )

            self.history_table.setRowCount(
                len(latest_rows)
            )

            for row_index, row_data in enumerate(
                latest_rows
            ):

                for column_index, value in enumerate(
                    row_data
                ):

                    if column_index >= 13:

                        break

                    item = QTableWidgetItem(
                        str(value)
                    )

                    item.setTextAlignment(
                        Qt.AlignCenter
                    )

                    self.history_table.setItem(
                        row_index,
                        column_index,
                        item
                    )

            self.history_table.setUpdatesEnabled(
                True
            )

            try:

                with open(
                    self.log_file,
                    "r",
                    encoding="utf-8"
                ) as file:

                    total_records = max(
                        sum(
                            1
                            for _ in file
                        ) - 1,
                        0
                    )

            except Exception:

                total_records = len(
                    latest_rows
                )

            self.history_count_label.setText(
                f"Records: {total_records}"
            )

        except Exception as e:

            self.history_table.setUpdatesEnabled(
                True
            )

            print(
                "History read error:",
                e
            )

    # ============================================================
    # EXPORT CSV
    # ============================================================

    def exportCSV(self):

        if not self.log_file.exists():

            QMessageBox.warning(
                self,
                "No Telemetry Data",
                "There is no telemetry log to export."
            )

            return

        try:

            if self.telemetry_logger.is_logging():

                self.telemetry_logger.file.flush()

        except Exception:

            pass

        destination, _ = (
            QFileDialog.getSaveFileName(
                self,
                "Export Telemetry CSV",
                "telemetry_export.csv",
                "CSV Files (*.csv)"
            )
        )

        if not destination:

            return

        try:

            shutil.copy2(
                self.log_file,
                destination
            )

            QMessageBox.information(
                self,
                "Export Successful",
                "Telemetry exported successfully.\n\n"
                f"File:\n{destination}"
            )

        except Exception as e:

            QMessageBox.critical(
                self,
                "Export Failed",
                "Could not export telemetry.\n\n"
                f"Error:\n{e}"
            )

    # ============================================================
    # CLEAR LOG
    # ============================================================

    def clearLog(self):

        answer = QMessageBox.question(
            self,
            "Clear Telemetry Log",
            "This will permanently delete the current "
            "telemetry history.\n\n"
            "Are you sure?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:

            return

        try:

            self.telemetry_logger.clear()

            self.refreshHistory()

            self.logging_status_value.setText(
                "● LOGGING READY"
            )

            self.logging_status_value.setStyleSheet(
                f"""
                color: {self.GREEN};
                font-weight: bold;
                """
            )

        except Exception as e:

            QMessageBox.critical(
                self,
                "Clear Failed",
                "Could not clear telemetry log.\n\n"
                f"Error:\n{e}"
            )

    # ============================================================
    # STATUS HELPERS
    # ============================================================

    def setConnectionStatus(
        self,
        text,
        color
    ):

        self.connection_status.setText(
            text
        )

        self.connection_status.setStyleSheet(
            f"""
            color: {color};
            font-weight: bold;
            """
        )

    def setDataSource(
        self,
        text,
        color
    ):

        self.data_source.setText(
            text
        )

        self.data_source.setStyleSheet(
            f"""
            color: {color};
            font-weight: bold;
            """
        )

    def setPacketStatus(
        self,
        text,
        color
    ):

        self.packet_status_value.setText(
            text
        )

        self.packet_status_value.setStyleSheet(
            f"""
            color: {color};
            font-weight: bold;
            """
        )

    def setStatus(
        self,
        text,
        color
    ):

        self.status_value.setText(
            text
        )

        self.status_value.setStyleSheet(
            f"""
            color: {color};
            font-weight: bold;
            """
        )

    def setCommandResponse(
        self,
        text,
        color
    ):

        self.command_response_value.setText(
            text
        )

        self.command_response_value.setStyleSheet(
            f"""
            color: {color};
            font-weight: bold;
            """
        )

    # ============================================================
    # CLOSE
    # ============================================================

    def closeEvent(
        self,
        event
    ):

        self.simulation_timer.stop()

        self.serial_timer.stop()

        self.mission_timer.stop()

        self.packet_rate_timer.stop()

        self.history_timer.stop()

        self.graph_timer.stop()

        self.command_timeout_timer.stop()

        try:

            self.serial_manager.disconnect()

        except Exception as e:

            print(
                "Serial shutdown error:",
                e
            )

        try:

            self.telemetry_logger.close()

        except Exception as e:

            print(
                "Logger shutdown error:",
                e
            )

        event.accept()


# ====================================================================
# APPLICATION ENTRY POINT
# ====================================================================

if __name__ == "__main__":

    app = QApplication(
        sys.argv
    )

    window = MainWindow()

    window.show()

    sys.exit(
        app.exec()
    )