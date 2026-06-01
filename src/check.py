"""Check engine module for Directory Freshness Monitor.

Handles check mode operations: reading the inventory baseline, evaluating
each listed directory for staleness, and generating reports of stale directories.
"""

from __future__ import annotations

import os
import threading
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from src.inventory import read_inventory
from src.report import generate_report
from src.walker import DirectoryStatus, evaluate_directory

if TYPE_CHECKING:
    from src.config import AppConfig
    from src.logger import RunLogger


def run_check(
    config: "AppConfig",
    logger: "RunLogger",
    timeout_event: threading.Event,
) -> int:
    """Execute check mode. Returns exit code.

    Reads the inventory file, evaluates each inventoried directory for
    freshness, and generates a report if stale directories are found.

    Args:
        config: Application configuration.
        logger: Run logger instance.
        timeout_event: Threading event for timeout checking.

    Returns:
        Exit code: 0 for success, 1 for failure.
    """
    start_time = datetime.now()

    # Check if inventory file exists
    if not os.path.exists(config.inventory_file):
        logger.error(
            f"Inventory file not found: {config.inventory_file}. "
            "Run inventory mode first."
        )
        return 1

    # Read inventory
    try:
        directories = read_inventory(config.inventory_file)
    except (OSError, ValueError) as e:
        logger.error(f"Failed to read inventory file: {e}")
        return 1

    if not directories:
        logger.info("Inventory file is empty. No directories to evaluate.")
        logger.info("Evaluated 0 directories: 0 fresh, 0 stale")
        return 0

    logger.info(f"Loaded {len(directories)} directories from inventory")

    # Calculate threshold date
    threshold_date = datetime.now() - timedelta(days=config.staleness_threshold)

    # Evaluate each directory
    results: list[DirectoryStatus] = []
    for dir_path in directories:
        # Check timeout before evaluating each directory
        if timeout_event.is_set():
            logger.error("Execution timeout exceeded during check evaluation")
            return 1

        # Check if directory exists and is accessible
        if not os.path.exists(dir_path):
            logger.warning(f"Cannot access {dir_path} - directory does not exist")
            results.append(
                DirectoryStatus(
                    path=dir_path,
                    is_fresh=False,
                    newest_file_date=None,
                    error="Directory does not exist",
                )
            )
            continue

        if not os.path.isdir(dir_path):
            logger.warning(f"Cannot access {dir_path} - path is not a directory")
            results.append(
                DirectoryStatus(
                    path=dir_path,
                    is_fresh=False,
                    newest_file_date=None,
                    error="Path is not a directory",
                )
            )
            continue

        # Evaluate directory freshness
        status = evaluate_directory(dir_path, config.file_pattern, threshold_date)

        # If there was an access error, log a warning
        if status.error:
            logger.warning(f"Cannot access {dir_path} - {status.error}")

        results.append(status)

    # Calculate counts
    fresh_count = sum(1 for r in results if r.is_fresh)
    stale_count = sum(1 for r in results if not r.is_fresh)
    total_count = len(results)

    # Log counts
    logger.info(
        f"Evaluated {total_count} directories: "
        f"{fresh_count} fresh, {stale_count} stale"
    )

    # Generate report if stale directories found
    stale_dirs = [r for r in results if not r.is_fresh]

    if stale_dirs:
        try:
            report_path = generate_report(stale_dirs, config.report_dir, start_time)
            logger.info(f"Report written to {report_path}")
        except OSError as e:
            logger.error(f"Failed to write report: {e}")
            return 1
    else:
        logger.info("All monitored directories are fresh")

    return 0
