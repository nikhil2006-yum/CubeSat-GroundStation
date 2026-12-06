import struct

import pytest

from communication.packet_parser import PacketParser
from communication.protocol import Header, PacketType


def make_packet(payload):
    packet = bytearray([Header.START, PacketType.TELEMETRY, 7, len(payload)])
    packet.extend(payload)
    packet.append(sum(packet) & 0xFF)
    return bytes(packet)


def test_hardware_packet_marks_missing_environmental_sensors_as_none():
    payload = struct.pack(">9h", 305, 740, 32, 10, -20, 98, 1000, -500, 2000)
    telemetry = PacketParser.parse(make_packet(payload))
    assert telemetry.temperature == pytest.approx(30.5)
    assert telemetry.humidity is None
    assert telemetry.pressure is None
    assert telemetry.battery_voltage == pytest.approx(7.4)
    assert telemetry.battery_current == pytest.approx(0.32)
    assert telemetry.accel_x == pytest.approx(0.10)
    assert telemetry.accel_y == pytest.approx(-0.20)
    assert telemetry.accel_z == pytest.approx(0.98)
    assert telemetry.gyro_x == pytest.approx(10.0)
    assert telemetry.gyro_y == pytest.approx(-5.0)
    assert telemetry.gyro_z == pytest.approx(20.0)


def test_hardware_packet_without_ina219_marks_voltage_and_current_none():
    payload = struct.pack(">7h", 301, 10, -20, 98, 1000, -500, 2000)
    telemetry = PacketParser.parse(make_packet(payload))
    assert telemetry.temperature == pytest.approx(30.1)
    assert telemetry.humidity is None
    assert telemetry.pressure is None
    assert telemetry.battery_voltage is None
    assert telemetry.battery_current is None
    assert telemetry.accel_x == pytest.approx(0.10)
    assert telemetry.accel_y == pytest.approx(-0.20)
    assert telemetry.accel_z == pytest.approx(0.98)
    assert telemetry.gyro_x == pytest.approx(10.0)
    assert telemetry.gyro_y == pytest.approx(-5.0)
    assert telemetry.gyro_z == pytest.approx(20.0)


def test_legacy_simulation_packet_keeps_humidity_and_pressure():
    payload = struct.pack(">11h", 305, 650, 1008, 740, 32, 10, -20, 98, 1000, -500, 2000)
    telemetry = PacketParser.parse(make_packet(payload))
    assert telemetry.humidity == pytest.approx(65.0)
    assert telemetry.pressure == pytest.approx(1008.0)


def test_parser_rejects_bad_checksum():
    payload = struct.pack(">9h", *([0] * 9))
    packet = bytearray(make_packet(payload))
    packet[-1] ^= 0x01
    with pytest.raises(ValueError, match="CRC"):
        PacketParser.parse(bytes(packet))
