import csv
from datetime import datetime
from pathlib import Path


class TelemetryLogger:

    def __init__(self, filename="database/telemetry_log.csv"):

        self.filename = Path(filename)

        # Create database directory if required
        self.filename.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.file = None
        self.writer = None
        self.logging = False

        self.start_logging()

    # ============================================================
    # START LOGGING
    # ============================================================

    def start_logging(self):

        if self.logging:
            return

        # --------------------------------------------------------
        # Open CSV in append mode
        # --------------------------------------------------------

        self.file = open(
            self.filename,
            "a",
            newline="",
            encoding="utf-8"
        )

        self.writer = csv.writer(
            self.file
        )

        # --------------------------------------------------------
        # Add header if file is empty
        # --------------------------------------------------------

        if self.file.tell() == 0:

            self.writer.writerow([
                "timestamp",
                "sequence",

                "temperature",
                "humidity",
                "pressure",

                "battery_voltage",
                "battery_current",

                "accel_x",
                "accel_y",
                "accel_z",

                "gyro_x",
                "gyro_y",
                "gyro_z"
            ])

            self.file.flush()

        self.logging = True

    # ============================================================
    # STOP LOGGING
    # ============================================================

    def stop_logging(self):

        if not self.logging:
            return

        if self.file is not None:

            self.file.flush()
            self.file.close()

        self.file = None
        self.writer = None
        self.logging = False

    # ============================================================
    # LOG TELEMETRY
    # ============================================================

    def log(
        self,
        telemetry,
        sequence
    ):

        if not self.logging:
            return

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S.%f"
        )

        self.writer.writerow([
            timestamp,
            sequence,

            "" if telemetry.temperature is None else telemetry.temperature,
            "" if telemetry.humidity is None else telemetry.humidity,
            "" if telemetry.pressure is None else telemetry.pressure,

            "" if telemetry.battery_voltage is None else telemetry.battery_voltage,
            "" if telemetry.battery_current is None else telemetry.battery_current,

            telemetry.accel_x,
            telemetry.accel_y,
            telemetry.accel_z,

            telemetry.gyro_x,
            telemetry.gyro_y,
            telemetry.gyro_z
        ])

        # --------------------------------------------------------
        # Immediately flush to disk
        #
        # This protects the log if the application crashes.
        # --------------------------------------------------------

        self.file.flush()

    # ============================================================
    # CLEAR LOG
    # ============================================================

    def clear(self):

        # --------------------------------------------------------
        # Stop current logger
        # --------------------------------------------------------

        was_logging = self.logging

        self.stop_logging()

        # --------------------------------------------------------
        # Delete existing file
        # --------------------------------------------------------

        if self.filename.exists():

            self.filename.unlink()

        # --------------------------------------------------------
        # Restart logger
        # --------------------------------------------------------

        if was_logging:

            self.start_logging()

    # ============================================================
    # CHECK LOGGER STATUS
    # ============================================================

    def is_logging(self):

        return self.logging

    # ============================================================
    # CLOSE
    # ============================================================

    def close(self):

        self.stop_logging()
