"""Directory walker module for Directory Freshness Monitor.

Recursively traverses directories under a UNC path and evaluates each
directory for freshness based on file modification timestamps and glob patterns.
"""

from __future__ import annotations

import fnmatch
import os
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.logger import RunLogger


@dataclass
class DirectoryStatus:
    """Result of evaluating a single directory.

    Attributes:
        path: Full path of the evaluated directory.
        is_fresh: True if the directory contains at least one matching file
                  with mtime within the staleness threshold.
        newest_file_date: Modification time of the most recent matching file,
                         or None if no matching files exist.
        error: Error message if the directory could not be evaluated, or None.
    """

    path: str
    is_fresh: bool
    newest_file_date: datetime | None
    error: str | None


def walk_and_evaluate(
    unc_path: str,
    file_pattern: str,
    staleness_threshold: int,
    logger: "RunLogger",
    timeout_event: threading.Event,
) -> list[DirectoryStatus]:
    """Walk all subdirectories under unc_path and evaluate freshness of each.

    Uses os.walk() for recursive traversal. Checks timeout_event between
    directory evaluations and raises TimeoutError if set. Permission errors
    on individual directories are logged as warnings and processing continues.

    Args:
        unc_path: Root UNC path to traverse.
        file_pattern: Glob pattern for matching files (case-insensitive).
        staleness_threshold: Number of days; directories with no matching file
                            modified within this many days are considered stale.
        logger: RunLogger instance for logging warnings about inaccessible dirs.
        timeout_event: threading.Event checked between directory evaluations;
                      if set, TimeoutError is raised.

    Returns:
        List of DirectoryStatus results, one per directory visited.

    Raises:
        TimeoutError: If timeout_event is set during traversal.
    """
    threshold_date = datetime.now() - timedelta(days=staleness_threshold)
    results: list[DirectoryStatus] = []

    # Track directories that had permission errors via onerror
    error_dirs: dict[str, str] = {}

    def _on_error(error: OSError) -> None:
        """Handle os.walk errors (permission denied, etc.)."""
        dir_path = error.filename if error.filename else str(error)
        error_msg = f"{type(error).__name__}: {error}"
        error_dirs[dir_path] = error_msg
        logger.warning(f"Cannot access {dir_path} - {error_msg}")

    for dirpath, _dirnames, _filenames in os.walk(unc_path, onerror=_on_error):
        # Check timeout before evaluating each directory
        if timeout_event.is_set():
            raise TimeoutError("Execution timeout exceeded during directory traversal")

        # If this directory had an error reported via onerror, record it
        if dirpath in error_dirs:
            results.append(
                DirectoryStatus(
                    path=dirpath,
                    is_fresh=False,
                    newest_file_date=None,
                    error=error_dirs[dirpath],
                )
            )
            continue

        # Evaluate the directory for freshness
        status = evaluate_directory(dirpath, file_pattern, threshold_date)
        results.append(status)

    return results


def evaluate_directory(
    dir_path: str,
    file_pattern: str,
    threshold_date: datetime,
) -> DirectoryStatus:
    """Evaluate a single directory for freshness.

    A directory is considered "fresh" if it contains at least one direct child
    file matching the file_pattern with a modification time >= threshold_date.
    Only direct child files are checked (not files in subdirectories).

    Uses fnmatch.fnmatch() for case-insensitive glob matching consistent with
    Windows filesystem behavior.

    Args:
        dir_path: Full path of the directory to evaluate.
        file_pattern: Glob pattern for matching filenames (case-insensitive).
        threshold_date: Cutoff datetime; files modified on or after this date
                       are considered fresh.

    Returns:
        DirectoryStatus with evaluation results.
    """
    newest_date: datetime | None = None
    is_fresh = False

    try:
        entries = os.listdir(dir_path)
    except (PermissionError, OSError) as e:
        return DirectoryStatus(
            path=dir_path,
            is_fresh=False,
            newest_file_date=None,
            error=f"{type(e).__name__}: {e}",
        )

    for entry in entries:
        # Case-insensitive glob matching (Windows behavior)
        if not fnmatch.fnmatch(entry.lower(), file_pattern.lower()):
            continue

        full_path = os.path.join(dir_path, entry)

        # Only consider direct child files, not subdirectories
        try:
            if not os.path.isfile(full_path):
                continue
        except (PermissionError, OSError):
            continue

        # Get modification time
        try:
            mtime = os.path.getmtime(full_path)
        except (PermissionError, OSError):
            continue

        file_date = datetime.fromtimestamp(mtime)

        # Track the newest matching file
        if newest_date is None or file_date > newest_date:
            newest_date = file_date

        # Check if this file makes the directory fresh
        if file_date >= threshold_date:
            is_fresh = True

    return DirectoryStatus(
        path=dir_path,
        is_fresh=is_fresh,
        newest_file_date=newest_date,
        error=None,
    )
