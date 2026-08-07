class PacketFormatter:

    @staticmethod
    def to_hex(packet):

        return " ".join(f"{int(byte):02X}" for byte in packet)