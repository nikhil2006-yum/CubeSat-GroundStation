<p align="center">
  <img src="assets/orbit-link-banner.svg" alt="ORBIT LINK CubeSat Ground Station" width="100%">
</p>

<p align="center">
  <a href="https://github.com/nikhil2006-yum/CubeSat-GroundStation"><img src="https://img.shields.io/badge/project-ORBIT%20LINK-16bfe8?style=for-the-badge" alt="ORBIT LINK"></a>
  <img src="https://img.shields.io/badge/dashboard-PySide6-41b883?style=for-the-badge" alt="PySide6 dashboard">
  <img src="https://img.shields.io/badge/OBC-STM32F103-5478d4?style=for-the-badge" alt="STM32F103 OBC">
  <img src="https://img.shields.io/badge/link-HC--05-6272a4?style=for-the-badge" alt="HC-05 Bluetooth link">
</p>

<h1 align="center">ORBIT LINK · CubeSat Ground Station</h1>

<p align="center">
  A desktop telemetry dashboard and command console for the ORBIT LINK onboard computer.
  Monitor live sensor data, explore simulation mode, and send commands over Bluetooth serial.
</p>

---

## At a glance

| Capability | What it does |
|---|---|
| **Live telemetry** | Displays temperature, voltage/current when available, and MPU6050 acceleration and gyro readings |
| **Command & control** | Sends PING, request telemetry, safe mode, normal mode, and reset commands |
| **Simulation** | Generates telemetry and responds to commands without connecting hardware |
| **Packet tools** | Checks frame length, sequence, and additive checksum |
| **History & export** | Logs telemetry and exports CSV data |

## System layout

```mermaid
flowchart LR
    UI[Ground Station<br/>PySide6 dashboard] <-->|Bluetooth serial<br/>HC-05 · 9600 baud| BT[HC-05]
    BT <-->|USART1 · PA9/PA10| OBC[STM32F103 OBC]
    MPU[MPU6050<br/>I²C1] --> OBC
    INA[INA219<br/>I²C1 · optional] --> OBC
    TEMP[DS18B20<br/>PB8 · 1-Wire] --> OBC
```

## Quick start

**Requirements:** Python 3 and a Bluetooth serial connection for live hardware.

```bash
python -m venv .venv
```

Activate the environment, then install and launch:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/main.py
```

On macOS/Linux, activate with `source .venv/bin/activate` before installing.

### Choose a data source

- **Simulation:** start the simulator in the dashboard to explore telemetry and command controls without hardware.
- **Live hardware:** pair the HC-05, select its Bluetooth serial COM port, choose **9600 baud**, then connect. The link uses **8 data bits, no parity, 1 stop bit**.
- Only one data source is active at a time. Switching to simulation closes the serial link; disconnecting stops hardware updates.

## Hardware and firmware

The STM32CubeIDE project is in [`firmware/ORBIT_LINK_OBC`](firmware/ORBIT_LINK_OBC). It reads MPU6050 over I²C, DS18B20 on PB8, and INA219 over I²C when that sensor is present. USART1 connects to the HC-05.

The OBC sends a 22-byte telemetry payload. Temperature and motion are included; voltage/current are included when INA219 is detected. Unsupported readings, including humidity and pressure, are marked unavailable and appear as **N/A** in the dashboard.

> The INA219 must be placed in series with the positive supply wire to measure load current. See [the serial protocol](docs/communication_protocol.md) for frame details.

## Commands

| Dashboard command | OBC behavior |
|---|---|
| **PING** | Replies with an ACK to confirm the command link |
| **REQUEST TELEMETRY** | Replies with an ACK and sends a telemetry frame immediately |
| **SAFE MODE** | Acknowledges and slows telemetry to 1 Hz |
| **NORMAL MODE** | Acknowledges and restores telemetry to 4 Hz |
| **RESET OBC** | Acknowledges, then reboots the board |

The dashboard waits for matching ACK/NACK replies and shows command status in the command panel. RESET interrupts telemetry briefly while the board restarts.

## Repository map

```text
src/                         Ground station application
  communication/             Serial transport and packet handling
  commands/                  Command definitions
  simulator/                 Telemetry and command simulation
  telemetry/                 Data models and CSV logging
firmware/ORBIT_LINK_OBC/      STM32CubeIDE firmware project
docs/communication_protocol.md  Packet and command protocol
assets/                       Repository artwork
```

## Run checks

```bash
pytest
```

## Notes

- HC-05 provides short-range Bluetooth serial communication; it is not a satellite-range radio.
- The simple additive checksum is modulo 256. It is not a CRC-8.
