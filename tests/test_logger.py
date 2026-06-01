"""Unit tests for the RunLogger class."""

import os
from datetime import datetime
from unittest.mock import patch

from src.logger import RunLogger, format_timestamp_filename


class TestFormatTimestampFilename:
    """Tests for the format_timestamp_filename function."""

    def test_basic_formatting(self):
        dt = datetime(2025, 1, 15, 14, 30)
        assert format_timestamp_filename(dt) == "20250115-14-30"

    def test_midnight(self):
        dt = datetime(2025, 6, 1, 0, 0)
        assert format_timestamp_filename(dt) == "20250601-00-00"

    def test_end_of_day(self):
        dt = datetime(2025, 12, 31, 23, 59)
        assert format_timestamp_filename(dt) == "20251231-23-59"

    def test_single_digit_month_day(self):
        dt = datetime(2025, 3, 5, 9, 7)
        assert format_timestamp_filename(dt) == "20250305-09-07"


class TestRunLoggerCreation:
    """Tests for RunLogger initialization and file creation."""

    def test_creates_log_directory(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        assert os.path.isdir(log_dir)
        assert os.path.isfile(logger.log_path)

    def test_log_filename_format(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        filename = os.path.basename(logger.log_path)
        assert filename == "20250115-14-30.log"

    def test_start_line_written(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "START - Directory Freshness Monitor v" in content

    def test_duplicate_filename_gets_suffix(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)

        # Create first logger
        logger1 = RunLogger(log_dir, start_time)
        assert os.path.basename(logger1.log_path) == "20250115-14-30.log"

        # Create second logger with same timestamp
        logger2 = RunLogger(log_dir, start_time)
        assert os.path.basename(logger2.log_path) == "20250115-14-30_2.log"

        # Create third logger with same timestamp
        logger3 = RunLogger(log_dir, start_time)
        assert os.path.basename(logger3.log_path) == "20250115-14-30_3.log"


class TestRunLoggerMethods:
    """Tests for RunLogger logging methods."""

    def test_info_method(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        logger.info("Test info message")

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "INFO: Test info message" in content

    def test_warning_method(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        logger.warning("Test warning message")

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "WARNING: Test warning message" in content

    def test_error_method(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        logger.error("Test error message")

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "ERROR: Test error message" in content

    def test_log_entry_has_timestamp_format(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        logger.info("check format")

        with open(logger.log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Each line should start with [YYYY-MM-DD HH:MM:SS]
        for line in lines:
            assert line.startswith("[")
            assert "] " in line
            # Verify timestamp portion
            timestamp_str = line[1:20]
            # Should be parseable as datetime
            datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")

    def test_log_mode(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        logger.log_mode("check")

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "MODE: check" in content

    def test_log_completion_success(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        logger.log_completion("SUCCESS")

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "END - Status: SUCCESS" in content

    def test_log_completion_failure(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        logger.log_completion("FAILURE")

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "END - Status: FAILURE" in content


class TestLogConfig:
    """Tests for the log_config method."""

    def test_log_config_all_fields(self, tmp_path):
        log_dir = str(tmp_path / "LOGS")
        start_time = datetime(2025, 1, 15, 14, 30)
        logger = RunLogger(log_dir, start_time)

        # Create a mock config object with the expected attributes
        class MockConfig:
            unc_path = r"\\eit-pripiifs01\Traffic"
            staleness_threshold = 3
            file_pattern = "*.*"
            inventory_file = r".\inventory.ini"
            report_dir = r".\REPORTS"
            log_dir = r".\LOGS"
            timeout_seconds = 900

        config = MockConfig()
        logger.log_config(config)

        with open(logger.log_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert r"CONFIG: UNC_Path = \\eit-pripiifs01\Traffic" in content
        assert "CONFIG: Staleness_Threshold = 3" in content
        assert "CONFIG: File_Pattern = *.*" in content
        assert r"CONFIG: Inventory_File = .\inventory.ini" in content
        assert r"CONFIG: Report_Dir = .\REPORTS" in content
        assert r"CONFIG: Log_Dir = .\LOGS" in content
        assert "CONFIG: Timeout_Seconds = 900" in content
