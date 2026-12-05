import serial
import serial.tools.list_ports


class SerialManager:

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def __init__(self):

        self.serial_port = None

        self.receive_buffer = bytearray()

    # ============================================================
    # BLUETOOTH DETECTION
    # ============================================================

    @staticmethod
    def is_bluetooth_port(port):
        """
        Determine whether a Windows COM port is a Bluetooth
        virtual serial port.
        """

        description = (
            port.description or ""
        ).lower()

        manufacturer = (
            port.manufacturer or ""
        ).lower()

        product = (
            getattr(port, "product", "") or ""
        ).lower()

        interface = (
            getattr(port, "interface", "") or ""
        ).lower()

        combined_text = (
            f"{description} "
            f"{manufacturer} "
            f"{product} "
            f"{interface}"
        )

        bluetooth_keywords = [
            "bluetooth",
            "standard serial over bluetooth",
            "bluetooth link",
        ]

        for keyword in bluetooth_keywords:

            if keyword in combined_text:

                return True

        return False

    # ============================================================
    # SCAN PORTS
    # ============================================================

    def scan_ports(self):
        """
        Return usable non-Bluetooth COM ports.

        Example:
            ["COM5", "COM12"]
        """

        ports = (
            serial.tools.list_ports.comports()
        )

        available_ports = []

        for port in ports:

            # ----------------------------------------------------
            # Ignore Bluetooth virtual COM ports
            # ----------------------------------------------------

            if self.is_bluetooth_port(port):

                continue

            # ----------------------------------------------------
            # Add physical / USB serial port
            # ----------------------------------------------------

            available_ports.append(
                port.device
            )

        return available_ports

    # ============================================================
    # GET ALL PORT DETAILS
    # ============================================================

    def get_port_details(self):
        """
        Return detailed information about available non-Bluetooth
        serial devices.
        """

        ports = (
            serial.tools.list_ports.comports()
        )

        port_details = []

        for port in ports:

            if self.is_bluetooth_port(port):

                continue

            port_details.append({

                "device": (
                    port.device
                ),

                "description": (
                    port.description
                    or "Unknown device"
                ),

                "manufacturer": (
                    port.manufacturer
                    or "Unknown manufacturer"
                ),

                "product": (
                    getattr(
                        port,
                        "product",
                        None
                    )
                ),

                "interface": (
                    getattr(
                        port,
                        "interface",
                        None
                    )
                ),

                "vid": port.vid,

                "pid": port.pid,

                "serial_number": (
                    port.serial_number
                ),

                "location": (
                    port.location
                ),
            })

        return port_details

    # ============================================================
    # PRINT PORT INFORMATION
    # ============================================================

    def print_port_details(self):
        """
        Print detected USB/non-Bluetooth serial devices.
        Useful during development.
        """

        details = (
            self.get_port_details()
        )

        if not details:

            print(
                "No USB serial devices detected."
            )

            return

        print(
            "\nDetected serial devices:"
        )

        print(
            "-" * 60
        )

        for port in details:

            print(
                f"Port         : "
                f"{port['device']}"
            )

            print(
                f"Description  : "
                f"{port['description']}"
            )

            print(
                f"Manufacturer : "
                f"{port['manufacturer']}"
            )

            print(
                f"VID          : "
                f"{port['vid']}"
            )

            print(
                f"PID          : "
                f"{port['pid']}"
            )

            print(
                "-" * 60
            )

    # ============================================================
    # CONNECT
    # ============================================================

    def connect(
        self,
        port,
        baudrate=9600
    ):

        # --------------------------------------------------------
        # Disconnect existing connection first
        # --------------------------------------------------------

        if self.is_connected():

            self.disconnect()

        # --------------------------------------------------------
        # Validate port
        # --------------------------------------------------------

        if not port:

            print(
                "Connection Error: "
                "No COM port specified."
            )

            return False

        # --------------------------------------------------------
        # Prevent accidental Bluetooth connection
        # --------------------------------------------------------

        ports = (
            serial.tools.list_ports.comports()
        )

        for detected_port in ports:

            if (
                detected_port.device
                == port
            ):

                if self.is_bluetooth_port(
                    detected_port
                ):

                    print(
                        "Connection blocked: "
                        "Bluetooth virtual "
                        "COM ports are not "
                        "supported."
                    )

                    return False

                break

        # --------------------------------------------------------
        # Open serial port
        # --------------------------------------------------------

        try:

            self.serial_port = serial.Serial(

                port=port,

                baudrate=baudrate,

                bytesize=serial.EIGHTBITS,

                parity=serial.PARITY_NONE,

                stopbits=serial.STOPBITS_ONE,

                timeout=0,

                write_timeout=1
            )

            self.receive_buffer.clear()

            print(
                f"Connected to {port} "
                f"@ {baudrate} baud"
            )

            return True

        except serial.SerialException as e:

            print(
                "Connection Error:",
                e
            )

            self.serial_port = None

            return False

        except Exception as e:

            print(
                "Unexpected connection error:",
                e
            )

            self.serial_port = None

            return False

    # ============================================================
    # DISCONNECT
    # ============================================================

    def disconnect(self):

        if self.serial_port is None:

            self.receive_buffer.clear()

            return

        try:

            if self.serial_port.is_open:

                self.serial_port.close()

        except serial.SerialException as e:

            print(
                "Disconnect Error:",
                e
            )

        finally:

            self.serial_port = None

            self.receive_buffer.clear()

    # ============================================================
    # SEND PACKET
    # ============================================================

    def send_packet(
        self,
        packet: bytes
    ):

        if not self.is_connected():

            raise ConnectionError(
                "Serial port is not connected"
            )

        if not isinstance(
            packet,
            bytes
        ):

            packet = bytes(
                packet
            )

        try:

            self.serial_port.write(
                packet
            )

            self.serial_port.flush()

        except serial.SerialException as e:

            print(
                "Serial transmit error:",
                e
            )

            raise ConnectionError(
                str(e)
            )

    # ============================================================
    # RECEIVE PACKET
    # ============================================================

    def receive_packet(self):

        if not self.is_connected():

            return None

        try:

            waiting = (
                self.serial_port.in_waiting
            )

            if waiting > 0:

                data = (
                    self.serial_port.read(
                        waiting
                    )
                )

                if data:

                    self.receive_buffer.extend(
                        data
                    )

        except serial.SerialException as e:

            print(
                "Serial receive error:",
                e
            )

            return None

        return self.extract_packet()

    # ============================================================
    # EXTRACT PACKET
    # ============================================================

    def extract_packet(self):

        START_BYTE = 0xAA

        while True:

            # ----------------------------------------------------
            # Need at least one byte
            # ----------------------------------------------------

            if len(
                self.receive_buffer
            ) < 1:

                return None

            # ----------------------------------------------------
            # Find START byte
            # ----------------------------------------------------

            try:

                start_index = (
                    self.receive_buffer.index(
                        START_BYTE
                    )
                )

            except ValueError:

                # No START byte exists.
                # Everything currently stored is garbage.

                self.receive_buffer.clear()

                return None

            # ----------------------------------------------------
            # Remove garbage before START
            # ----------------------------------------------------

            if start_index > 0:

                del self.receive_buffer[
                    :start_index
                ]

            # ----------------------------------------------------
            # Need complete header
            #
            # AA | TYPE | SEQ | LENGTH
            # ----------------------------------------------------

            if len(
                self.receive_buffer
            ) < 4:

                return None

            # ----------------------------------------------------
            # Read payload length
            # ----------------------------------------------------

            payload_length = (
                self.receive_buffer[3]
            )

            # ----------------------------------------------------
            # Packet structure:
            #
            # START       1 byte
            # TYPE        1 byte
            # SEQUENCE    1 byte
            # LENGTH      1 byte
            # PAYLOAD     N bytes
            # CRC         1 byte
            #
            # TOTAL = 5 + payload_length
            # ----------------------------------------------------

            total_length = (
                5
                + payload_length
            )

            # ----------------------------------------------------
            # Wait until entire packet arrives
            # ----------------------------------------------------

            if len(
                self.receive_buffer
            ) < total_length:

                return None

            # ----------------------------------------------------
            # Extract packet
            # ----------------------------------------------------

            packet = bytes(
                self.receive_buffer[
                    :total_length
                ]
            )

            # ----------------------------------------------------
            # Remove packet from buffer
            # ----------------------------------------------------

            del self.receive_buffer[
                :total_length
            ]

            return packet

    # ============================================================
    # CONNECTION STATUS
    # ============================================================

    def is_connected(self):

        if self.serial_port is None:

            return False

        try:

            return (
                self.serial_port.is_open
            )

        except Exception:

            return False

    # ============================================================
    # GET CURRENT PORT
    # ============================================================

    def get_current_port(self):

        if not self.is_connected():

            return None

        return (
            self.serial_port.port
        )

    # ============================================================
    # GET BYTES AVAILABLE
    # ============================================================

    def bytes_available(self):

        if not self.is_connected():

            return 0

        try:

            return (
                self.serial_port.in_waiting
            )

        except Exception:

            return 0

    # ============================================================
    # CLEAR RECEIVE BUFFER
    # ============================================================

    def clear_buffer(self):

        self.receive_buffer.clear()

        if self.is_connected():

            try:

                self.serial_port.reset_input_buffer()

            except Exception as e:

                print(
                    "Buffer clear error:",
                    e
                )

    # ============================================================
    # VIRTUAL PACKET INJECTION
    # ============================================================

    def inject_packet(
        self,
        packet: bytes
    ):
        """
        Used for software testing without hardware.
        """

        if not isinstance(
            packet,
            bytes
        ):

            packet = bytes(
                packet
            )

        self.receive_buffer.extend(
            packet
        )

    # ============================================================
    # TEST WHETHER A PORT EXISTS
    # ============================================================

    def port_exists(
        self,
        port_name
    ):

        ports = (
            serial.tools.list_ports.comports()
        )

        for port in ports:

            if (
                port.device
                == port_name
            ):

                if self.is_bluetooth_port(
                    port
                ):

                    return False

                return True

        return False