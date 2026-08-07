"""Sample CubeSat Ground Station application."""

import logging
from datetime import datetime


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.info("CubeSat Ground Station app started")
    payload = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "status": "ready",
        "satellite_id": "CUBESAT-0001",
    }
    logging.info("Telemetry payload: %s", payload)
    print("CubeSat Ground Station app is ready.")


if __name__ == "__main__":
    main()
