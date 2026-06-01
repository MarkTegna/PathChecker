"""Logger manager module for Directory Freshness Monitor.

Manages timestamped log file creation and writing for each execution run.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import TYPE_CHECKING

from src.version import __version__

if TYPE_CHECKING:
    from src.config import AppConfig


class RunLogger:
    """Manages timestamped log file creation and writing."""

    def __init__(self, log_dir: str, start_time: datetime) -> None:
        """Create log file with YYYYMMDD-HH-MM format, handling duplicates.

        Args:
            log_dir: Directory path where log files are written.
            start_time: Execution start time used for filename and log entries.
        """
        self.log_dir = log_dir
        self.start_time = start_time
        self._log_path: str = ""

        # Create LOGS directory if it doesn't exist
        os.makedirs(log_dir, exist_ok=True)

        # Generate log filename with collision avoidance
        self._log_path = self._generate_log_path()

        # Write the START line
        self._write_line(
            f"START - Directory Freshness Monitor v{__version__}"
        )

    def _generate_log_path(self) -> str:
        """Generate a unique log file path, appending numeric suffix on collision.

        Returns:
            Full path to the log file.
        """
        base_name = format_timestamp_filename(self.start_time)
        candidate = os.path.join(self.log_dir, f"{base_name}.log")

        if not os.path.exists(candidate):
            return candidate

        # Collision: append _2, _3, etc.
        suffix = 2
        while True:
            candidate = os.path.join(self.log_dir, f"{base_name}_{suffix}.log")
            if not os.path.exists(candidate):
                return candidate
            suffix += 1

    def _write_line(self, message: str) -> None:
        """Write a single timestamped line to the log file.

        Args:
            message: The message content (without timestamp prefix).
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{timestamp}] {message}\n"
        with open(self._log_path, "a", encoding="utf-8") as f:
            f.write(line)

    @property
    def log_path(self) -> str:
        """Return the full path to the current log file."""
        return self._log_path

    def info(self, message: str) -> None:
        """Write an INFO-level log entry.

        Args:
            message: The informational message to log.
        """
        self._write_line(f"INFO: {message}")

    def warning(self, message: str) -> None:
        """Write a WARNING-level log entry.

        Args:
            message: The warning message to log.
        """
        self._write_line(f"WARNING: {message}")

    def error(self, message: str) -> None:
        """Write an ERROR-level log entry.

        Args:
            message: The error message to log.
        """
        self._write_line(f"ERROR: {message}")

    def log_mode(self, mode: str) -> None:
        """Write the operating mode to the log.

        Args:
            mode: The operating mode ('inventory' or 'check').
        """
        self._write_line(f"MODE: {mode}")

    def log_config(self, config: "AppConfig") -> None:
        """Log all configuration setting values.

        Args:
            config: The application configuration object.
        """
        self._write_line(f"CONFIG: UNC_Path = {config.unc_path}")
        self._write_line(
            f"CONFIG: Staleness_Threshold = {config.staleness_threshold}"
        )
        self._write_line(f"CONFIG: File_Pattern = {config.file_pattern}")
        self._write_line(f"CONFIG: Inventory_File = {config.inventory_file}")
        self._write_line(f"CONFIG: Report_Dir = {config.report_dir}")
        self._write_line(f"CONFIG: Log_Dir = {config.log_dir}")
        self._write_line(f"CONFIG: Timeout_Seconds = {config.timeout_seconds}")

    def log_completion(self, status: str) -> None:
        """Log the execution end time and completion status.

        Args:
            status: Completion status, either 'SUCCESS' or 'FAILURE'.
        """
        self._write_line(f"END - Status: {status}")


def format_timestamp_filename(dt: datetime) -> str:
    """Format a datetime into the YYYYMMDD-HH-MM filename format.

    Args:
        dt: The datetime to format.

    Returns:
        Formatted string in YYYYMMDD-HH-MM format (24-hour).
    """
    return dt.strftime("%Y%m%d-%H-%M")
