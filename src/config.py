"""Configuration manager for PathChecker.

Loads, validates, and provides access to application settings from config.ini.
"""

import configparser
import fnmatch
import logging
import os
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Default configuration values
DEFAULTS = {
    "unc_path": r"\\eit-pripiifs01\Traffic",
    "staleness_threshold": 3,
    "file_pattern": "*.*",
    "inventory_file": r".\inventory.ini",
    "report_dir": r".\REPORTS",
    "log_dir": r".\LOGS",
    "timeout_seconds": 900,
}

# Mapping from INI keys to AppConfig field names
INI_KEY_MAP = {
    "UNC_Path": "unc_path",
    "Staleness_Threshold": "staleness_threshold",
    "File_Pattern": "file_pattern",
    "Inventory_File": "inventory_file",
    "Report_Dir": "report_dir",
    "Log_Dir": "log_dir",
    "Timeout_Seconds": "timeout_seconds",
}


@dataclass
class AppConfig:
    """Immutable configuration container."""

    unc_path: str
    staleness_threshold: int
    file_pattern: str
    inventory_file: str
    report_dir: str
    log_dir: str
    timeout_seconds: int


def load_config(exe_dir: str) -> AppConfig:
    """Load configuration from config.ini in the exe directory.

    Creates a default config.ini if one does not exist. Applies defaults
    for any missing settings and logs warnings for each defaulted setting.

    Args:
        exe_dir: Path to the directory containing the executable/script.

    Returns:
        AppConfig instance with all settings populated.

    Raises:
        SystemExit: If the config file contains invalid INI syntax.
    """
    config_path = os.path.join(exe_dir, "config.ini")

    if not os.path.exists(config_path):
        logger.info("Configuration file not found. Generating default: %s", config_path)
        generate_default_config(config_path)

    parser = configparser.ConfigParser()
    try:
        parser.read(config_path, encoding="utf-8")
    except configparser.Error as e:
        raise SystemExit(
            f"Configuration file cannot be parsed: {config_path}\n{e}"
        ) from e

    # Extract settings from [Settings] section, applying defaults for missing keys
    settings = {}
    for ini_key, field_name in INI_KEY_MAP.items():
        if parser.has_option("Settings", ini_key):
            value = parser.get("Settings", ini_key).strip()
            if value:
                settings[field_name] = value
            else:
                # Empty value treated as missing
                settings[field_name] = DEFAULTS[field_name]
                logger.warning(
                    "Setting '%s' is empty in config.ini. Using default: %s",
                    ini_key,
                    DEFAULTS[field_name],
                )
        else:
            settings[field_name] = DEFAULTS[field_name]
            logger.warning(
                "Setting '%s' missing from config.ini. Using default: %s",
                ini_key,
                DEFAULTS[field_name],
            )

    # Convert staleness_threshold to integer
    try:
        settings["staleness_threshold"] = int(settings["staleness_threshold"])
    except (ValueError, TypeError):
        # Leave as-is for validate_config to catch
        pass

    # Convert timeout_seconds to integer
    try:
        settings["timeout_seconds"] = int(settings["timeout_seconds"])
    except (ValueError, TypeError):
        # Leave as-is for validate_config to catch
        pass

    return AppConfig(
        unc_path=settings["unc_path"],
        staleness_threshold=settings["staleness_threshold"],
        file_pattern=settings["file_pattern"],
        inventory_file=settings["inventory_file"],
        report_dir=settings["report_dir"],
        log_dir=settings["log_dir"],
        timeout_seconds=settings["timeout_seconds"],
    )


def generate_default_config(config_path: str) -> None:
    """Write a default config.ini with commented-out alternatives.

    The generated file includes:
    - [Settings] section with all default values
    - Commented-out alternatives for File_Pattern and Staleness_Threshold
    - [email] section with commented-out placeholder keys

    Args:
        config_path: Full path where config.ini should be written.
    """
    content = """\
[Settings]
; UNC path to monitor for directory freshness
UNC_Path = \\\\eit-pripiifs01\\Traffic

; Number of days before a directory is considered stale (1-365)
Staleness_Threshold = 3
; Staleness_Threshold = 1
; Staleness_Threshold = 5
; Staleness_Threshold = 7

; File pattern to match when evaluating freshness
File_Pattern = *.*
; File_Pattern = *.csv
; File_Pattern = *.xml
; File_Pattern = *.txt

; Path to inventory file (relative to executable)
Inventory_File = .\\inventory.ini

; Directory for XLSX reports (relative to executable)
Report_Dir = .\\REPORTS

; Directory for log files (relative to executable)
Log_Dir = .\\LOGS

; Maximum execution time in seconds (60-3600)
Timeout_Seconds = 900
; Timeout_Seconds = 300
; Timeout_Seconds = 1800
; Timeout_Seconds = 3600

[email]
; Future email notification settings
; smtp_server = smtp.example.com
; smtp_port = 587
; from_address = monitor@example.com
; to_address = admin@example.com
; subject_prefix = [PathChecker]
"""
    config_dir = os.path.dirname(config_path)
    if config_dir:
        os.makedirs(config_dir, exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as f:
        f.write(content)


def validate_config(config: AppConfig) -> list[str]:
    """Validate all configuration settings.

    Checks:
    - staleness_threshold is an integer between 1 and 365 inclusive
    - unc_path starts with \\\\
    - file_pattern is a valid glob pattern

    Args:
        config: AppConfig instance to validate.

    Returns:
        List of error messages. Empty list means configuration is valid.
    """
    errors = []

    # Validate staleness_threshold
    if not isinstance(config.staleness_threshold, int):
        errors.append(
            f"Staleness_Threshold must be a positive integer between 1 and 365. "
            f"Got: '{config.staleness_threshold}'"
        )
    elif config.staleness_threshold < 1 or config.staleness_threshold > 365:
        errors.append(
            f"Staleness_Threshold must be between 1 and 365. "
            f"Got: {config.staleness_threshold}"
        )

    # Validate UNC path format: must start with \\ followed by server\share
    if not config.unc_path.startswith("\\\\"):
        errors.append(
            f"UNC_Path must start with '\\\\'. Got: '{config.unc_path}'"
        )
    else:
        # Check for \\server\share format (non-empty server and share)
        # Remove the leading \\ and check for at least one more backslash
        remainder = config.unc_path[2:]
        parts = remainder.split("\\", 1)
        if len(parts) < 2 or not parts[0] or not parts[1]:
            errors.append(
                f"UNC_Path must be in '\\\\server\\share' format with non-empty "
                f"server and share names. Got: '{config.unc_path}'"
            )

    # Validate file pattern (must be a valid glob)
    if not _is_valid_glob(config.file_pattern):
        errors.append(
            f"File_Pattern is not a valid glob pattern. Got: '{config.file_pattern}'"
        )

    # Validate timeout_seconds
    if not isinstance(config.timeout_seconds, int):
        errors.append(
            f"Timeout_Seconds must be a positive integer between 60 and 3600. "
            f"Got: '{config.timeout_seconds}'"
        )
    elif config.timeout_seconds < 60 or config.timeout_seconds > 3600:
        errors.append(
            f"Timeout_Seconds must be between 60 and 3600. "
            f"Got: {config.timeout_seconds}"
        )

    return errors


def _is_valid_glob(pattern: str) -> bool:
    """Check if a string is a valid glob pattern.

    A valid glob pattern must:
    - Not be empty
    - Not contain unmatched brackets
    - Be usable with fnmatch without raising an error

    Args:
        pattern: The glob pattern string to validate.

    Returns:
        True if the pattern is valid, False otherwise.
    """
    if not pattern:
        return False

    try:
        # Attempt to translate the pattern to regex - this validates it
        fnmatch.translate(pattern)
        return True
    except (ValueError, TypeError, re.error):
        return False
