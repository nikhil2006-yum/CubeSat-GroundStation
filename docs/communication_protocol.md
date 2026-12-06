# ORBIT LINK serial communication protocol

Version: 2.1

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

## Live hardware telemetry without INA219 (14-byte payload)

The current Blue Pill hardware uses DS18B20 and MPU6050. INA219 is not installed, so voltage and current are not included in this hardware payload.

| Payload index | Field | Encoding |
|---:|---|---|
| 0 | DS18B20 temperature | signed int16, °C × 10 |
| 1–3 | MPU6050 acceleration X/Y/Z | signed int16, g × 100 |
| 4–6 | MPU6050 gyroscope X/Y/Z | signed int16, °/s × 100 |

Humidity, atmospheric pressure, voltage and current are not transmitted. The dashboard displays N/A and CSV logging leaves those cells empty. Do not send zero placeholders.

Total frame length: 19 bytes.

## Legacy hardware telemetry with INA219 (18-byte payload)

For backwards compatibility, the parser still accepts the previous DS18B20 + INA219 + MPU6050 hardware payload: temperature, bus voltage, current, acceleration X/Y/Z, and gyroscope X/Y/Z. Total frame length: 23 bytes.

## Packet types

| ID | Name |
|---|---|
| 0x01 | PING |
| 0x02 | PONG |
| 0x03 | TELEMETRY |
| 0x04 | COMMAND |
| 0x05 | ACK |
| 0x06 | NACK |

## Commands

Commands are sent as packet type `0x04` with a one-byte payload:

| Command byte | Name | OBC action |
|---:|---|---|
| 0x01 | PING | Reply with ACK. |
| 0x02 | REQUEST TELEMETRY | Reply with ACK and transmit a telemetry frame immediately. |
| 0x03 | SAFE MODE | Reply with ACK and reduce the telemetry rate to one frame per second. |
| 0x04 | NORMAL MODE | Reply with ACK and restore the 4 Hz telemetry rate. |
| 0x05 | RESET | Reply with ACK, then reboot the OBC. |

ACK packet type `0x05` carries payload `[command sequence, command byte]`. NACK packet type `0x06` carries `[command sequence, command byte, error code]`. The header sequence and additive checksum follow the common frame format above.

## Serial settings

Use the baud rate selected in the ground station (default 9600), 8 data bits, no parity and 1 stop bit. HC-05 is a short-range Bluetooth serial bridge, not a satellite-range radio.
