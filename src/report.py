"""Report generator module for Directory Freshness Monitor.

Creates XLSX reports of stale directories using openpyxl.
"""

from __future__ import annotations

import os
from datetime import datetime

from openpyxl import Workbook

from src.logger import format_timestamp_filename
from src.walker import DirectoryStatus


def generate_report(
    stale_dirs: list[DirectoryStatus],
    report_dir: str,
    start_time: datetime,
) -> str:
    """Generate XLSX report of stale directories.

    Args:
        stale_dirs: List of DirectoryStatus objects for stale directories.
        report_dir: Directory path where the report file will be written.
        start_time: Execution start time used for the report filename.

    Returns:
        Full path to the created XLSX report file.

    Raises:
        OSError: If the report file cannot be written.
    """
    # Create REPORTS directory if it doesn't exist
    os.makedirs(report_dir, exist_ok=True)

    # Generate filename using YYYYMMDD-HH-MM.xlsx format
    filename = f"{format_timestamp_filename(start_time)}.xlsx"
    report_path = os.path.join(report_dir, filename)

    try:
        wb = Workbook()
        ws = wb.active

        # Write header row
        ws["A1"] = "Directory Path"
        ws["B1"] = "Most Recent File Date"

        # Write data rows
        for row_idx, dir_status in enumerate(stale_dirs, start=2):
            ws.cell(row=row_idx, column=1, value=dir_status.path)
            if dir_status.newest_file_date is not None:
                formatted_date = dir_status.newest_file_date.strftime(
                    "%Y-%m-%d %H:%M"
                )
                ws.cell(row=row_idx, column=2, value=formatted_date)
            else:
                ws.cell(row=row_idx, column=2, value="")

        wb.save(report_path)
    except OSError as e:
        raise OSError(
            f"Failed to write report file '{report_path}': {e}"
        ) from e

    return report_path
