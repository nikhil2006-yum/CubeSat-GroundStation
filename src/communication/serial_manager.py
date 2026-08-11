import serial
import serial.tools.list_ports


class SerialManager:

    def __init__(self):

        self.serial_port = None

        # Buffer for incoming binary data
        self.receive_buffer = bytearray()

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
    # Connect to serial port
    # ============================================================

    def connect(self, port, baudrate=9600):

        try:

            self.serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                timeout=0
            )

            # Clear any old data
            self.receive_buffer.clear()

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

        # Clear received data
        self.receive_buffer.clear()

    # ============================================================
    # Send binary packet
    # ============================================================

    def send_packet(self, packet: bytes):

        if not self.is_connected():
            raise ConnectionError(
                "Serial port is not connected"
            )

        self.serial_port.write(packet)

    # ============================================================
    # Receive data from serial port
    # ============================================================

    def receive_packet(self):

        if not self.is_connected():
            return None

        # Read bytes currently available
        if self.serial_port.in_waiting > 0:

            data = self.serial_port.read(
                self.serial_port.in_waiting
            )

            self.receive_buffer.extend(data)

        # Try to extract a complete packet
        return self.extract_packet()

    # ============================================================
    # Extract one complete packet from buffer
    # ============================================================

    def extract_packet(self):

        START_BYTE = 0xAA

        while True:

            # ----------------------------------------------------
            # No data available
            # ----------------------------------------------------

            if len(self.receive_buffer) < 1:
                return None

            # ----------------------------------------------------
            # Find packet start byte
            # ----------------------------------------------------

            try:

                start_index = self.receive_buffer.index(
                    START_BYTE
                )

            except ValueError:

                # No start byte found
                self.receive_buffer.clear()

                return None

            # ----------------------------------------------------
            # Remove garbage before start byte
            # ----------------------------------------------------

            if start_index > 0:

                del self.receive_buffer[:start_index]

            # ----------------------------------------------------
            # Need at least:
            #
            # AA | TYPE | LENGTH
            # ----------------------------------------------------

            if len(self.receive_buffer) < 3:
                return None

            # ----------------------------------------------------
            # Read payload length
            # ----------------------------------------------------

            payload_length = self.receive_buffer[2]

            # ----------------------------------------------------
            # Calculate complete packet length
            #
            # START  = 1 byte
            # TYPE   = 1 byte
            # LENGTH = 1 byte
            # PAYLOAD = N bytes
            # CRC    = 1 byte
            #
            # Total = 4 + payload_length
            # ----------------------------------------------------

            total_length = 4 + payload_length

            # ----------------------------------------------------
            # Packet hasn't completely arrived yet
            # ----------------------------------------------------

            if len(self.receive_buffer) < total_length:
                return None

            # ----------------------------------------------------
            # Extract complete packet
            # ----------------------------------------------------

            packet = bytes(
                self.receive_buffer[:total_length]
            )

            # ----------------------------------------------------
            # Remove extracted packet from buffer
            # ----------------------------------------------------

            del self.receive_buffer[:total_length]

            return packet

    # ============================================================
    # Check connection status
    # ============================================================

    def is_connected(self):

        if self.serial_port is None:
            return False

        return self.serial_port.is_open