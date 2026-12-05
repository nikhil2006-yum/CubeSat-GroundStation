# ORBIT LINK serial communication protocol

Version: 2.0

All multi-byte values are signed, big-endian 16-bit integers unless stated otherwise.

## Common frame

| Byte offset | Field | Size |
|---|---|---:|
| 0 | Start byte 0xAA | 1 byte |
| 1 | Packet type (0x03 = telemetry) | 1 byte |
| 2 | Sequence number, wraps 255 to 0 | 1 byte |
| 3 | Payload length in bytes | 1 byte |
| 4 onward | Payload | N bytes |
| Last | Sum of all preceding frame bytes modulo 256 | 1 byte |

The final check byte is a simple additive checksum, not a CRC-8. Existing code calls it CRC for historical reasons.

## Simulation telemetry (22-byte payload)

| Payload index | Field | Encoding |
|---:|---|---|
| 0 | Temperature | signed int16, °C × 10 |
| 1 | Humidity | signed int16, %RH × 10 |
| 2 | Pressure | signed int16, hPa |
| 3 | Battery voltage | signed int16, V × 100 |
| 4 | Battery current | signed int16, A × 100 |
| 5–7 | Acceleration X/Y/Z | signed int16, g × 100 |
| 8–10 | Gyroscope X/Y/Z | signed int16, °/s × 100 |

Total frame length: 27 bytes.

## Live hardware telemetry (18-byte payload)

The current Blue Pill hardware uses DS18B20, INA219 and MPU6050. It transmits only measurements available from these sensors.

| Payload index | Field | Encoding |
|---:|---|---|
| 0 | DS18B20 temperature | signed int16, °C × 10 |
| 1 | INA219 bus voltage | signed int16, V × 100 |
| 2 | INA219 current | signed int16, A × 100 |
| 3–5 | MPU6050 acceleration X/Y/Z | signed int16, g × 100 |
| 6–8 | MPU6050 gyroscope X/Y/Z | signed int16, °/s × 100 |

Humidity and atmospheric pressure are not transmitted. The dashboard shows N/A and CSV logging leaves those cells empty. Do not send zero placeholders.

Total frame length: 23 bytes.

## Packet types

| ID | Name |
|---|---|
| 0x01 | PING |
| 0x02 | PONG |
| 0x03 | TELEMETRY |
| 0x04 | COMMAND |
| 0x05 | ACK |
| 0x06 | NACK |

## Serial settings

Use the baud rate selected in the ground station (default 9600), 8 data bits, no parity and 1 stop bit. HC-05 is a short-range Bluetooth serial bridge, not a satellite-range radio.