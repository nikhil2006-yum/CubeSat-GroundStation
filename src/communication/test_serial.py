from communication.serial_manager import SerialManager


def main():

    serial_manager = SerialManager()

    print("Available COM ports:")

    ports = serial_manager.scan_ports()

    for port in ports:
        print(port)

    print()
    print("SerialManager ready.")


if __name__ == "__main__":
    main()