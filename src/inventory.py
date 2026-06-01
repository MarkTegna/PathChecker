"""Inventory engine module for Directory Freshness Monitor.

Handles inventory mode operations: reading and writing the inventory INI file,
and orchestrating the inventory mode execution.
"""

from __future__ import annotations

import configparser
import os
import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.config import AppConfig
    from src.logger import RunLogger


def write_inventory(active_dirs: list[str], inventory_path: str) -> None:
    """Write inventory INI file with [ActiveDirectories] section.

    Each key is a sequential integer starting at 1, and each value is the
    full path of an active directory.

    Args:
        active_dirs: List of directory paths to write.
        inventory_path: Full path where the inventory INI file will be written.

    Raises:
        OSError: If the file cannot be written.
    """
    parser = configparser.ConfigParser()
    parser.add_section("ActiveDirectories")

    for idx, dir_path in enumerate(active_dirs, start=1):
        parser.set("ActiveDirectories", str(idx), dir_path)

    inventory_dir = os.path.dirname(inventory_path)
    if inventory_dir:
        os.makedirs(inventory_dir, exist_ok=True)

    with open(inventory_path, "w", encoding="utf-8") as f:
        parser.write(f)


def read_inventory(inventory_path: str) -> list[str]:
    """Read directory list from inventory INI file.

    Parses the [ActiveDirectories] section and returns an ordered list of
    directory paths sorted by their integer keys.

    Args:
        inventory_path: Full path to the inventory INI file.

    Returns:
        Ordered list of directory path strings.

    Raises:
        FileNotFoundError: If the inventory file does not exist.
        configparser.Error: If the file cannot be parsed.
    """
    if not os.path.exists(inventory_path):
        raise FileNotFoundError(
            f"Inventory file not found: {inventory_path}"
        )

    parser = configparser.ConfigParser()
    parser.read(inventory_path, encoding="utf-8")

    if not parser.has_section("ActiveDirectories"):
        return []

    # Sort by integer key to maintain order
    items = parser.items("ActiveDirectories")
    sorted_items = sorted(items, key=lambda x: int(x[0]))
    return [value for _key, value in sorted_items]


def run_inventory(
    config: "AppConfig",
    logger: "RunLogger",
    timeout_event: threading.Event,
) -> int:
    """Execute inventory mode. Returns exit code.

    Walks the configured UNC path, identifies active directories, and writes
    the inventory file.

    Args:
        config: Application configuration.
        logger: Run logger instance.
        timeout_event: Threading event for timeout checking.

    Returns:
        Exit code: 0 for success, 1 for failure.
    """
    from src.walker import walk_and_evaluate  # pylint: disable=import-outside-toplevel

    logger.info(f"Starting inventory mode for: {config.unc_path}")

    try:
        results = walk_and_evaluate(
            unc_path=config.unc_path,
            file_pattern=config.file_pattern,
            staleness_threshold=config.staleness_threshold,
            logger=logger,
            timeout_event=timeout_event,
        )
    except TimeoutError as e:
        logger.error(str(e))
        return 1

    # Filter to only fresh (active) directories
    active_dirs = [r.path for r in results if r.is_fresh]

    total_scanned = len(results)
    active_count = len(active_dirs)

    logger.info(
        f"Scanned {total_scanned} directories: {active_count} active"
    )

    if active_count == 0:
        logger.warning("Zero new active directories discovered in this scan")

    # Merge with existing inventory (additive — never remove existing entries)
    existing_dirs: list[str] = []
    if os.path.exists(config.inventory_file):
        try:
            existing_dirs = read_inventory(config.inventory_file)
            logger.info(f"Loaded {len(existing_dirs)} existing directories from inventory")
        except (FileNotFoundError, configparser.Error) as e:
            logger.warning(f"Could not read existing inventory, starting fresh: {e}")

    # Build merged set: existing + new (preserving order, no duplicates)
    # Normalize paths for case-insensitive comparison (Windows)
    existing_normalized = {d.lower() for d in existing_dirs}
    new_dirs = [d for d in active_dirs if d.lower() not in existing_normalized]
    merged_dirs = existing_dirs + new_dirs

    new_count = len(new_dirs)
    logger.info(
        f"Inventory update: {len(existing_dirs)} existing + {new_count} new = {len(merged_dirs)} total"
    )

    # Write inventory file
    try:
        write_inventory(merged_dirs, config.inventory_file)
        logger.info(f"Inventory written to {config.inventory_file}")
    except OSError as e:
        logger.error(f"Failed to write inventory file: {e}")
        return 1

    return 0
