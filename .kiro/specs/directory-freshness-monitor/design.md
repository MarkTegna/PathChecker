# Design Document: Directory Freshness Monitor

## Overview

The Directory Freshness Monitor is a standalone Python CLI application compiled to a Windows executable via PyInstaller. It runs unattended as a Windows scheduled task to monitor a UNC network path for directory freshness. The program operates in two modes:

1. **Inventory Mode**: Recursively walks a configured UNC path, identifies directories containing recently-modified files, and writes a baseline inventory file in INI format.
2. **Check Mode**: Reads the inventory baseline, evaluates each listed directory for staleness (no recent file updates), and generates an XLSX report of stale directories.

The application uses INI-based configuration, writes timestamped log files for every execution, and enforces a 300-second execution timeout. It produces no console output by default (silent execution for scheduled tasks) unless `--verbose` or `--help` is specified.

**Key Design Decisions:**
- Single-file executable via PyInstaller `--onefile` for simple deployment
- All paths resolved relative to the executable location (not CWD)
- Standard library used wherever possible to minimize executable size
- Only external dependency: `openpyxl` for XLSX report generation

## Architecture

The application follows a layered architecture with clear separation of concerns:

```mermaid
graph TD
    A[main.py - Entry Point] --> B[CLI Parser]
    A --> C[Configuration Manager]
    A --> D[Logger Manager]
    A --> E[Timeout Guard]
    
    B --> F[Mode Router]
    F --> G[Inventory Engine]
    F --> H[Check Engine]
    
    G --> I[Directory Walker]
    G --> J[Inventory Writer]
    
    H --> I
    H --> K[Inventory Reader]
    H --> L[Report Generator]
    
    I --> M[File Pattern Matcher]
    
    C --> N[config.ini]
    J --> O[inventory.ini]
    K --> O
    L --> P[REPORTS/*.xlsx]
    D --> Q[LOGS/*.log]
```

**Execution Flow:**

```mermaid
sequenceDiagram
    participant OS as Windows Scheduler
    participant App as PathChecker.exe
    participant Config as config.ini
    participant UNC as UNC Path
    participant Inv as inventory.ini
    participant Report as XLSX Report
    participant Log as Run Log

    OS->>App: Execute with --mode argument
    App->>Log: Create run log
    App->>Config: Load configuration
    App->>UNC: Validate accessibility (30s timeout)
    
    alt Inventory Mode
        App->>UNC: Recursive directory walk
        App->>Inv: Write active directories
    else Check Mode
        App->>Inv: Read baseline
        App->>UNC: Evaluate each directory
        App->>Report: Generate stale report (if any)
    end
    
    App->>Log: Write completion status
    App->>OS: Return exit code (0 or 1)
```

**Design Rationale:**
- Layered architecture keeps each concern isolated and testable
- Directory walker is shared between modes to avoid duplication
- Timeout guard wraps the entire execution to enforce the 300-second limit
- All file I/O errors are caught and logged without crashing

## Components and Interfaces

### 1. Entry Point (`main.py`)

Orchestrates the application lifecycle:

```python
def main() -> int:
    """Entry point. Returns exit code 0 (success) or 1 (failure)."""
```

Responsibilities:
- Parse command-line arguments
- Initialize logging
- Load and validate configuration
- Start timeout guard
- Route to appropriate mode engine
- Return exit code

### 2. CLI Parser (`cli.py`)

Handles command-line argument parsing using `argparse`:

```python
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.
    
    Arguments:
        --mode {inventory|check}  Operating mode (required unless --version/--help)
        --verbose                 Enable console output
        --version                 Print version info and exit
        --help                    Print help and exit
    """
```

### 3. Configuration Manager (`config.py`)

Loads, validates, and provides access to configuration settings:

```python
class AppConfig:
    """Immutable configuration container."""
    unc_path: str           # Default: \\eit-pripiifs01\Traffic
    staleness_threshold: int  # Default: 3 (days, 1-365)
    file_pattern: str       # Default: *.*
    inventory_file: str     # Default: .\inventory.ini
    report_dir: str         # Default: .\REPORTS
    log_dir: str            # Default: .\LOGS

def load_config(exe_dir: str) -> AppConfig:
    """Load config from INI file. Creates default if missing."""

def generate_default_config(config_path: str) -> None:
    """Write default config.ini with commented alternatives."""

def validate_config(config: AppConfig) -> list[str]:
    """Validate all settings. Returns list of error messages."""
```

### 4. Logger Manager (`logger.py`)

Manages run log creation and writing:

```python
class RunLogger:
    """Manages timestamped log file creation and writing."""
    
    def __init__(self, log_dir: str, start_time: datetime):
        """Create log file with YYYYMMDD-HH-MM format, handling duplicates."""
    
    def info(self, message: str) -> None: ...
    def warning(self, message: str) -> None: ...
    def error(self, message: str) -> None: ...
    def log_config(self, config: AppConfig) -> None: ...
    def log_completion(self, status: str) -> None: ...
```

### 5. Timeout Guard (`timeout.py`)

Enforces the 300-second execution timeout:

```python
class TimeoutGuard:
    """Context manager that enforces execution timeout using threading.Timer."""
    
    def __init__(self, timeout_seconds: int = 300): ...
    def __enter__(self) -> 'TimeoutGuard': ...
    def __exit__(self, *args) -> None: ...
```

Implementation uses `threading.Timer` to set a flag and `signal` is avoided (not reliable in threads on Windows). The main loop checks the timeout flag periodically.

### 6. Directory Walker (`walker.py`)

Recursively traverses directories and evaluates freshness:

```python
@dataclass
class DirectoryStatus:
    """Result of evaluating a single directory."""
    path: str
    is_fresh: bool
    newest_file_date: datetime | None
    error: str | None

def walk_and_evaluate(
    unc_path: str,
    file_pattern: str,
    staleness_threshold: int,
    logger: RunLogger
) -> list[DirectoryStatus]:
    """Walk all subdirectories, evaluate freshness of each."""

def evaluate_directory(
    dir_path: str,
    file_pattern: str,
    threshold_date: datetime
) -> DirectoryStatus:
    """Evaluate a single directory for freshness."""
```

Uses `os.walk()` for traversal and `fnmatch` for glob pattern matching (case-insensitive on Windows).

### 7. Inventory Engine (`inventory.py`)

Handles inventory mode operations:

```python
def run_inventory(
    config: AppConfig,
    logger: RunLogger,
    timeout_flag: threading.Event
) -> int:
    """Execute inventory mode. Returns exit code."""

def write_inventory(active_dirs: list[str], inventory_path: str) -> None:
    """Write inventory INI file with [ActiveDirectories] section."""

def read_inventory(inventory_path: str) -> list[str]:
    """Read directory list from inventory INI file."""
```

### 8. Check Engine (`check.py`)

Handles check mode operations:

```python
def run_check(
    config: AppConfig,
    logger: RunLogger,
    timeout_flag: threading.Event
) -> int:
    """Execute check mode. Returns exit code."""
```

### 9. Report Generator (`report.py`)

Creates XLSX reports using openpyxl:

```python
def generate_report(
    stale_dirs: list[DirectoryStatus],
    report_dir: str,
    start_time: datetime
) -> str:
    """Generate XLSX report. Returns path to created file."""
```

### 10. UNC Path Validator (`unc.py`)

Validates and tests UNC path accessibility:

```python
def validate_unc_format(path: str) -> bool:
    """Check if path matches \\server\share format."""

def test_unc_access(path: str, timeout_seconds: int = 30) -> tuple[bool, str]:
    """Test if UNC path is accessible within timeout. Returns (success, error_msg)."""
```

## Data Models

### Configuration File (`config.ini`)

```ini
[Settings]
; UNC path to monitor for directory freshness
UNC_Path = \\eit-pripiifs01\Traffic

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
Inventory_File = .\inventory.ini

; Directory for XLSX reports (relative to executable)
Report_Dir = .\REPORTS

; Directory for log files (relative to executable)
Log_Dir = .\LOGS

[email]
; Future email notification settings
; smtp_server = smtp.example.com
; smtp_port = 587
; from_address = monitor@example.com
; to_address = admin@example.com
; subject_prefix = [PathChecker]
```

### Inventory File (`inventory.ini`)

```ini
[ActiveDirectories]
1 = \\eit-pripiifs01\Traffic\StationA
2 = \\eit-pripiifs01\Traffic\StationB
3 = \\eit-pripiifs01\Traffic\StationC\SubDir
```

### Report File (`YYYYMMDD-HH-MM.xlsx`)

| Directory Path | Most Recent File Date |
|---|---|
| \\\\eit-pripiifs01\\Traffic\\StationA | 2025-01-10 08:30 |
| \\\\eit-pripiifs01\\Traffic\\StationB | |
| \\\\eit-pripiifs01\\Traffic\\StationC\\SubDir | 2025-01-12 14:15 |

Column A: "Directory Path" - Full UNC path of the stale directory
Column B: "Most Recent File Date" - Formatted as YYYY-MM-DD HH:MM, or empty if no matching files exist

### Log File (`YYYYMMDD-HH-MM.log`)

```
[2025-01-15 14:30:00] START - Directory Freshness Monitor v0.0.1
[2025-01-15 14:30:00] MODE: check
[2025-01-15 14:30:00] CONFIG: UNC_Path = \\eit-pripiifs01\Traffic
[2025-01-15 14:30:00] CONFIG: Staleness_Threshold = 3
[2025-01-15 14:30:00] CONFIG: File_Pattern = *.*
[2025-01-15 14:30:00] CONFIG: Inventory_File = .\inventory.ini
[2025-01-15 14:30:00] CONFIG: Report_Dir = .\REPORTS
[2025-01-15 14:30:00] CONFIG: Log_Dir = .\LOGS
[2025-01-15 14:30:01] INFO: Loaded 45 directories from inventory
[2025-01-15 14:30:15] WARNING: Cannot access \\eit-pripiifs01\Traffic\OldStation - PermissionError
[2025-01-15 14:30:30] INFO: Evaluated 45 directories: 40 fresh, 5 stale
[2025-01-15 14:30:31] INFO: Report written to .\REPORTS\20250115-14-30.xlsx
[2025-01-15 14:30:31] END - Status: SUCCESS
```

### Internal Data Structures

```python
@dataclass
class DirectoryStatus:
    """Evaluation result for a single directory."""
    path: str                      # Full UNC path
    is_fresh: bool                 # True if within threshold
    newest_file_date: datetime | None  # Most recent matching file mod time
    error: str | None              # Error message if inaccessible

@dataclass  
class AppConfig:
    """Validated application configuration."""
    unc_path: str
    staleness_threshold: int
    file_pattern: str
    inventory_file: str
    report_dir: str
    log_dir: str

@dataclass
class ExecutionResult:
    """Summary of a mode execution."""
    success: bool
    directories_scanned: int
    active_count: int       # Inventory mode
    fresh_count: int        # Check mode
    stale_count: int        # Check mode
    errors: list[str]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Directory freshness evaluation correctness

*For any* directory containing a set of files with modification timestamps, and *for any* valid staleness threshold (1-365 days) and file pattern, the directory SHALL be classified as "fresh" if and only if it contains at least one file matching the pattern with a modification date within the threshold period, and "stale" otherwise.

**Validates: Requirements 2.2, 3.2, 3.3**

### Property 2: Inventory file round-trip

*For any* list of valid directory path strings, writing them to the inventory INI format and reading them back SHALL produce an identical ordered list of paths.

**Validates: Requirements 2.3**

### Property 3: Invalid mode argument rejection

*For any* string that is not exactly "inventory" or "check", the CLI parser SHALL reject it as an invalid mode value.

**Validates: Requirements 1.3**

### Property 4: File pattern matching case-insensitivity

*For any* filename and *for any* glob pattern, the pattern matching SHALL produce the same result regardless of the case of the filename or the pattern, consistent with Windows filesystem behavior.

**Validates: Requirements 5.2, 5.3, 5.4**

### Property 5: Staleness threshold validation

*For any* value that is not a positive integer between 1 and 365 inclusive (including zero, negative numbers, values > 365, non-numeric strings, and floating-point numbers), the configuration validator SHALL reject it as invalid.

**Validates: Requirements 4.4, 8.8**

### Property 6: Timestamp filename formatting

*For any* valid datetime value, the filename formatting function SHALL produce a string matching the pattern `YYYYMMDD-HH-MM` where the components correctly represent the year, month, day, hour, and minute of the input datetime in 24-hour format.

**Validates: Requirements 6.3, 7.3**

### Property 7: Report structure correctness

*For any* non-empty list of stale directories (each with a path and optional newest file date), the generated XLSX report SHALL contain exactly one header row plus one data row per stale directory, where each data row contains the directory path and the formatted date (or empty string if no date).

**Validates: Requirements 6.4**

### Property 8: Log filename collision avoidance

*For any* set of N existing log files with the same base timestamp, the next log filename generated SHALL have a numeric suffix of N+1 (for N >= 1) and SHALL not collide with any existing filename.

**Validates: Requirements 7.7**

### Property 9: Configuration defaults for missing settings

*For any* subset of configuration settings that are absent from the INI file, the configuration loader SHALL apply the correct default value for each missing setting while preserving all explicitly-provided settings unchanged.

**Validates: Requirements 8.7**

### Property 10: UNC path format validation

*For any* string, the UNC path validator SHALL accept it if and only if it begins with `\\` followed by a non-empty server name and a non-empty share name separated by `\`.

**Validates: Requirements 10.2**

### Property 11: Silent execution without --verbose

*For any* valid execution (inventory or check mode) without the `--verbose` flag, the Monitor SHALL produce zero bytes of output on stdout.

**Validates: Requirements 9.3**

## Error Handling

The application uses a hierarchical error handling strategy:

### Error Categories

| Category | Behavior | Exit Code |
|----------|----------|-----------|
| **Configuration Error** | Log error, exit immediately | 1 |
| **Missing Prerequisite** | Log error, exit immediately | 1 |
| **Network/Access Error (root)** | Log error, exit immediately | 1 |
| **Network/Access Error (subdirectory)** | Log warning, continue processing | 0 (unless other fatal) |
| **Write Error (report/inventory)** | Log error, exit immediately | 1 |
| **Timeout** | Log timeout error, exit | 1 |

### Error Handling Strategy

1. **Fail-fast for configuration**: Invalid config, missing inventory file in check mode, or inaccessible root UNC path cause immediate termination with exit code 1.

2. **Resilient traversal**: Permission errors or network errors on individual subdirectories are logged as warnings and processing continues. These directories are marked as stale in check mode.

3. **Structured error propagation**: Each component returns error information in its result type (e.g., `DirectoryStatus.error`). The orchestrator decides whether to continue or abort.

4. **Guaranteed logging**: The run log is initialized as the first operation after argument parsing. All subsequent errors are captured in the log before exit.

5. **Timeout enforcement**: A background timer thread sets a flag at 300 seconds. The directory walker checks this flag between directory evaluations and raises a `TimeoutError` if set.

### Exception Handling Pattern

```python
# Top-level exception handler in main()
try:
    with TimeoutGuard(300) as guard:
        exit_code = run_mode(config, logger, guard.timeout_event)
except TimeoutError:
    logger.error("Execution timeout exceeded (300 seconds)")
    exit_code = 1
except Exception as e:
    logger.error(f"Unexpected error: {type(e).__name__}: {e}")
    exit_code = 1
finally:
    logger.log_completion("SUCCESS" if exit_code == 0 else "FAILURE")
    return exit_code
```

### Specific Error Scenarios

- **UNC path unreachable**: `os.listdir()` with a 30-second timeout via `threading.Timer`. If the call doesn't return in time, log error and exit.
- **Permission denied on subdirectory**: Caught in `os.walk()` via `onerror` callback. Logged as warning, directory skipped.
- **Inventory file not found (check mode)**: Checked before traversal begins. Immediate exit with error.
- **XLSX write failure**: Caught around `workbook.save()`. Log the `OSError` details and exit.
- **Invalid INI syntax**: `configparser.Error` caught during `config.read()`. Log and exit.

## Testing Strategy

### Testing Framework

- **Unit tests**: `pytest` with standard assertions
- **Property-based tests**: `hypothesis` library (Python's standard PBT library)
- **Mocking**: `unittest.mock` for filesystem operations and time

### Property-Based Testing Configuration

Each property test runs a minimum of 100 iterations using Hypothesis:

```python
from hypothesis import given, settings, strategies as st

@settings(max_examples=100)
@given(...)
def test_property_name(...):
    # Feature: directory-freshness-monitor, Property N: <property text>
    ...
```

### Test Organization

```
tests/
├── test_walker.py          # Property 1: Freshness evaluation
├── test_inventory.py       # Property 2: Inventory round-trip
├── test_cli.py             # Property 3: Mode validation
├── test_pattern.py         # Property 4: Pattern matching
├── test_config.py          # Properties 5, 9: Threshold validation, defaults
├── test_filename.py        # Properties 6, 8: Timestamp formatting, collision
├── test_report.py          # Property 7: Report structure
├── test_unc.py             # Property 10: UNC validation
├── test_silent.py          # Property 11: Silent execution
└── test_integration.py     # Integration tests (end-to-end flows)
```

### Unit Test Coverage

Unit tests complement property tests by covering:
- Specific examples demonstrating correct behavior (e.g., known stale directory)
- Edge cases: empty directories, single file, boundary dates (exactly at threshold)
- Error conditions: permission denied, network timeout, disk full
- Integration points: config → walker → report pipeline

### Test Doubles

- **Filesystem**: Use `tmp_path` fixture and `unittest.mock.patch` for `os.walk`, `os.path.getmtime`
- **Time**: Mock `datetime.now()` to control "current time" for threshold calculations
- **Network**: Mock UNC path access to avoid requiring actual network shares in CI

### Dual Testing Approach Summary

| Aspect | Unit Tests | Property Tests |
|--------|-----------|----------------|
| Purpose | Specific examples, edge cases | Universal correctness |
| Input | Hand-crafted | Randomly generated |
| Coverage | Known scenarios | Broad input space |
| Speed | Fast (few cases) | Moderate (100+ iterations) |
| Debugging | Easy (concrete input) | Shrinking helps |

Property tests verify that the core logic is correct across all valid inputs. Unit tests verify specific scenarios, error handling, and integration between components.

