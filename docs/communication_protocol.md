# CubeSat Ground Station Communication Protocol
Version: 1.0
## Packet Types

| ID | Name |
|----|------|
| 0x01 | Ping |
| 0x02 | Pong |

## Packet Format

| Byte | Field |
|------|-------|
| 0 | Header (0xAA) |
| 1 | Packet Type |
| 2 | Payload Length |
| 3..N | Payload |
| Last | CRC |

### Example Ping Packet

```text
AA 01 00 CRC
```

## Telemetry Packet (Type = 0x03)

| Byte | Field | Size |
|------|-------|------|
| 0-1 | Battery Voltage (mV) | uint16 |
| 2-3 | Battery Current (mA) | uint16 |
| 4-5 | MCU Temperature (0.1°C) | uint16 |
| 6 | System Status | uint8 |
| 7 | Error Flags | uint8 |