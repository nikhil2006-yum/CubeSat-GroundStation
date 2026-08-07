import serial
import serial.tools.list_ports

from communication import serial_manager


class SerialManager:

    def __init__(self):

        self.serial_port = None

    def scan_ports(self):
        ports = serial.tools.list_ports.comports()

        available_ports = []

        for port in ports:
            available_ports.append(port.device)

        return available_ports

    def connect(self, port, baudrate=115200):

        try:

            self.serial_port = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=1
            )

            return True

        except Exception as e:

            print("Connection Error:", e)

            return False

    def disconnect(self):

        if self.serial_port is not None:

            self.serial_port.close()

            self.serial_port = None

    def send_packet(self, packet):
        pass

    def receive_packet(self):
        pass

    def is_connected(self):

        if self.serial_port is None:
            return False

        return self.serial_port.is_open
    
        if serial_manager.is_connected():
            print("Connected")