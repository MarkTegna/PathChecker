# PathChecker - Directory Freshness Monitor

A standalone Windows executable that monitors UNC network paths and ensures directories are receiving regular file updates. Designed to run as a scheduled task with no user interaction.

## Features

- **Inventory Mode**: Recursively walks a UNC path and builds a baseline of active directories (those with recently-modified files)
- **Check Mode**: Compares current directory state against the inventory baseline and generates XLSX reports of stale directories
- **Configurable**: All settings in a single INI file (staleness threshold, file patterns, paths, timeout)
- **Silent Execution**: Runs without user interaction, suitable for Windows Task Scheduler
- **Logging**: Timestamped log files for every execution

## Usage

```
PathChecker.exe --mode inventory    # Build baseline of active directories
PathChecker.exe --mode check        # Check for stale directories, generate report
PathChecker.exe --version           # Show version info
PathChecker.exe --verbose --mode check  # Run with console output
```

## Configuration

On first run, a `config.ini` is auto-generated with defaults:

```ini
[Settings]
UNC_Path = \\eit-pripiifs01\Traffic
Staleness_Threshold = 3
File_Pattern = *.*
Inventory_File = .\inventory.ini
Report_Dir = .\REPORTS
Log_Dir = .\LOGS
Timeout_Seconds = 900
```

## Output

- **Inventory**: `inventory.ini` — list of active directories
- **Reports**: `REPORTS\YYYYMMDD-HH-MM.xlsx` — stale directory report (only generated when stale dirs found)
- **Logs**: `LOGS\YYYYMMDD-HH-MM.log` — execution log for every run

## Building

```
python build.py
```

Produces `dist/PathChecker.exe` and `dist/PathChecker_v{version}.zip`.

## Requirements (Development)

- Python 3.11+
- openpyxl
- pytest, hypothesis (testing)
- pyinstaller (building)

## Author

Mark Oldham

## Version

0.1.0 — 2026-05-31
