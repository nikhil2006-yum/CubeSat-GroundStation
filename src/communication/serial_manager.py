import serial
import serial.tools.list_ports


class SerialManager:

    def __init__(self):

        self.serial_port = None

    # ============================================================
    # Scan available COM ports
    # ============================================================

    def scan_ports(self):

        ports = serial.tools.list_ports.comports()

        available_ports = []

        for port in ports:
            available_ports.append(port.device)

        return available_ports

    # ============================================================
    # Connect
    # ============================================================

    def connect(self, port, baudrate=115200):

        try:

            self.serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                timeout=1
            )

            return True

        except serial.SerialException as e:

            print("Connection Error:", e)

            self.serial_port = None

            return False

    # ============================================================
    # Disconnect
    # ============================================================

    def disconnect(self):

        if self.serial_port is not None:

            if self.serial_port.is_open:
                self.serial_port.close()

            self.serial_port = None

    # ============================================================
    # Send packet
    # ============================================================

    def send_packet(self, packet):

        if not self.is_connected():

            raise ConnectionError("Serial port is not connected")

        self.serial_port.write(packet)

    # ============================================================
    # Receive packet
    # ============================================================

    def receive_packet(self):

        if not self.is_connected():

            raise ConnectionError("Serial port is not connected")

        # Read packet header
        header = self.serial_port.read(1)

        if not header:

            return None

        # Read packet type
        packet_type = self.serial_port.read(1)

        if not packet_type:

            return None

        # Read payload length
        length_byte = self.serial_port.read(1)

        if not length_byte:

            return None

        payload_length = length_byte[0]

        # Read payload
        payload = self.serial_port.read(payload_length)

        if len(payload) != payload_length:

            return None

        # Read CRC
        crc = self.serial_port.read(1)

        if len(crc) != 1:

            return None

        # Reconstruct complete packet
        packet = (
            header
            + packet_type
            + length_byte
            + payload
            + crc
        )

        return packet

    # ============================================================
    # Connection status
    # ============================================================

    def is_connected(self):

        if self.serial_port is None:

            return False

        return self.serial_port.is_open