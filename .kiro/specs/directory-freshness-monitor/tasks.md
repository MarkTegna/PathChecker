# Implementation Plan: Directory Freshness Monitor

## Overview

This plan implements the Directory Freshness Monitor as a standalone Python CLI application compiled to a Windows executable via PyInstaller. The implementation follows the layered architecture defined in the design, building foundational modules first (config, logger, timeout, UNC validation), then core logic (walker, inventory, check, report), and finally wiring everything together in the main entry point. Property-based tests validate correctness properties alongside implementation.

## Tasks

- [ ] 1. Set up project structure and dependencies
  - [ ] 1.1 Create project directory structure and install dependencies
    - Create directories: `src/`, `tests/`, `dist/`, `LOGS/`, `REPORTS/`
    - Create `requirements.txt` with: `openpyxl`, `pytest`, `hypothesis`, `pyinstaller`
    - Create `src/__init__.py` and `tests/__init__.py`
    - Create `src/version.py` with `__version__ = "0.0.1"`, `__author__ = "Mark Oldham"`, `__compile_date__` placeholder
    - _Requirements: 11.1, 11.2_

- [ ] 2. Implement CLI parser module
  - [ ] 2.1 Implement `src/cli.py` with argparse-based argument parsing
    - Define `parse_args(argv)` function accepting `--mode {inventory|check}`, `--verbose`, `--version`, `--help`
    - `--mode` is required unless `--version` or `--help` is specified
    - `--version` prints version, author, and compile date in `Label: Value` format and exits with code 0
    - Invalid mode values must produce an error message indicating accepted values
    - _Requirements: 1.3, 1.4, 9.3, 11.1, 11.3_

  - [ ]* 2.2 Write property test for invalid mode argument rejection
    - **Property 3: Invalid mode argument rejection**
    - **Validates: Requirements 1.3**
    - For any string that is not exactly "inventory" or "check", the CLI parser SHALL reject it as an invalid mode value

  - [ ]* 2.3 Write unit tests for CLI parser
    - Test valid mode arguments ("inventory", "check")
    - Test `--version` flag output format
    - Test `--verbose` flag
    - Test missing mode argument error
    - _Requirements: 1.3, 1.4, 11.1, 11.3_

- [ ] 3. Implement configuration manager module
  - [ ] 3.1 Implement `src/config.py` with AppConfig dataclass and INI loading
    - Define `AppConfig` dataclass with fields: `unc_path`, `staleness_threshold`, `file_pattern`, `inventory_file`, `report_dir`, `log_dir`
    - Implement `load_config(exe_dir)` that reads config.ini from exe directory, creates default if missing
    - Implement `generate_default_config(config_path)` with commented-out alternatives and `[email]` placeholder section
    - Implement `validate_config(config)` that checks staleness_threshold (1-365), UNC path format, and file pattern validity
    - Apply defaults for any missing settings and log warnings
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 5.1, 5.5, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8_

  - [ ]* 3.2 Write property test for staleness threshold validation
    - **Property 5: Staleness threshold validation**
    - **Validates: Requirements 4.4, 8.8**
    - For any value that is not a positive integer between 1 and 365 inclusive, the validator SHALL reject it as invalid

  - [ ]* 3.3 Write property test for configuration defaults
    - **Property 9: Configuration defaults for missing settings**
    - **Validates: Requirements 8.7**
    - For any subset of settings absent from the INI file, the loader SHALL apply correct defaults while preserving explicit settings

  - [ ]* 3.4 Write unit tests for configuration manager
    - Test default config generation with commented alternatives
    - Test loading config with all settings present
    - Test loading config with missing settings (defaults applied)
    - Test invalid INI syntax error handling
    - Test invalid staleness threshold values (0, -1, 366, "abc", 3.5)
    - _Requirements: 4.2, 4.3, 4.4, 8.3, 8.6, 8.7, 8.8_

- [ ] 4. Implement logger manager module
  - [ ] 4.1 Implement `src/logger.py` with RunLogger class
    - Create `RunLogger` class with `__init__(log_dir, start_time)` that creates LOGS directory if missing
    - Generate log filename in `YYYYMMDD-HH-MM.log` format with numeric suffix for collisions
    - Implement `info()`, `warning()`, `error()` methods writing timestamped entries
    - Implement `log_config(config)` to log all configuration values
    - Implement `log_completion(status)` to log end time and SUCCESS/FAILURE status
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7_

  - [ ]* 4.2 Write property test for timestamp filename formatting
    - **Property 6: Timestamp filename formatting**
    - **Validates: Requirements 6.3, 7.3**
    - For any valid datetime, the formatting function SHALL produce a string matching `YYYYMMDD-HH-MM` pattern

  - [ ]* 4.3 Write property test for log filename collision avoidance
    - **Property 8: Log filename collision avoidance**
    - **Validates: Requirements 7.7**
    - For any set of N existing log files with the same base timestamp, the next filename SHALL have suffix N+1

  - [ ]* 4.4 Write unit tests for logger manager
    - Test log file creation in correct directory
    - Test log entry format with timestamps
    - Test duplicate filename handling with numeric suffix
    - Test LOGS directory auto-creation
    - _Requirements: 7.1, 7.2, 7.3, 7.6, 7.7_

- [ ] 5. Implement timeout guard module
  - [ ] 5.1 Implement `src/timeout.py` with TimeoutGuard context manager
    - Use `threading.Timer` to set a `threading.Event` flag after timeout_seconds (default 300)
    - Implement `__enter__` and `__exit__` for context manager protocol
    - Expose `timeout_event` for main loop to check periodically
    - Cancel timer on normal exit
    - _Requirements: 9.6_

  - [ ]* 5.2 Write unit tests for timeout guard
    - Test that timeout event is set after specified duration (use short timeout for testing)
    - Test that timer is cancelled on normal context exit
    - Test context manager protocol
    - _Requirements: 9.6_

- [ ] 6. Implement UNC path validator module
  - [ ] 6.1 Implement `src/unc.py` with UNC format validation and access testing
    - Implement `validate_unc_format(path)` checking `\\server\share` format (non-empty server and share names)
    - Implement `test_unc_access(path, timeout_seconds=30)` using threading to enforce 30-second timeout on `os.listdir()`
    - Return tuple of (success, error_message)
    - _Requirements: 10.1, 10.2, 10.3_

  - [ ]* 6.2 Write property test for UNC path format validation
    - **Property 10: UNC path format validation**
    - **Validates: Requirements 10.2**
    - For any string, the validator SHALL accept it if and only if it begins with `\\` followed by non-empty server name and non-empty share name separated by `\`

  - [ ]* 6.3 Write unit tests for UNC path validator
    - Test valid UNC paths (e.g., `\\server\share`, `\\server\share\subfolder`)
    - Test invalid paths (e.g., `C:\local`, `\\server`, `\\`, empty string, relative paths)
    - Test access timeout behavior (mocked)
    - _Requirements: 10.2, 10.3_

- [ ] 7. Checkpoint - Ensure all foundational module tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Implement directory walker module
  - [ ] 8.1 Implement `src/walker.py` with directory traversal and freshness evaluation
    - Define `DirectoryStatus` dataclass with `path`, `is_fresh`, `newest_file_date`, `error` fields
    - Implement `walk_and_evaluate(unc_path, file_pattern, staleness_threshold, logger, timeout_event)` using `os.walk()`
    - Implement `evaluate_directory(dir_path, file_pattern, threshold_date)` using `fnmatch` for case-insensitive glob matching
    - Handle permission errors via `onerror` callback (log warning, continue)
    - Check timeout_event between directory evaluations
    - _Requirements: 2.1, 2.2, 3.1, 3.2, 10.4, 10.5_

  - [ ]* 8.2 Write property test for directory freshness evaluation
    - **Property 1: Directory freshness evaluation correctness**
    - **Validates: Requirements 2.2, 3.2, 3.3**
    - For any directory with files and timestamps, and any valid threshold and pattern, the directory SHALL be "fresh" iff it contains at least one matching file within the threshold

  - [ ]* 8.3 Write property test for file pattern matching case-insensitivity
    - **Property 4: File pattern matching case-insensitivity**
    - **Validates: Requirements 5.2, 5.3, 5.4**
    - For any filename and glob pattern, matching SHALL produce the same result regardless of case

  - [ ]* 8.4 Write unit tests for directory walker
    - Test fresh directory detection (file within threshold)
    - Test stale directory detection (file outside threshold)
    - Test empty directory handling
    - Test permission error handling (continue processing)
    - Test file pattern filtering (only matching files considered)
    - Test timeout flag check during traversal
    - _Requirements: 2.1, 2.2, 3.1, 3.2, 5.4, 9.6, 10.4_

- [ ] 9. Implement inventory engine module
  - [ ] 9.1 Implement `src/inventory.py` with inventory read/write and mode execution
    - Implement `write_inventory(active_dirs, inventory_path)` writing INI with `[ActiveDirectories]` section, sequential integer keys
    - Implement `read_inventory(inventory_path)` parsing INI and returning ordered list of paths
    - Implement `run_inventory(config, logger, timeout_event)` orchestrating inventory mode: walk, filter fresh, write, log counts
    - Overwrite existing inventory file on each run
    - Handle empty results (write empty section, log warning)
    - Handle write errors (log error, return exit code 1)
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_

  - [ ]* 9.2 Write property test for inventory file round-trip
    - **Property 2: Inventory file round-trip**
    - **Validates: Requirements 2.3**
    - For any list of valid directory path strings, writing to INI and reading back SHALL produce an identical ordered list

  - [ ]* 9.3 Write unit tests for inventory engine
    - Test writing inventory with multiple directories
    - Test writing empty inventory (zero active directories)
    - Test reading inventory file
    - Test overwriting existing inventory file
    - Test write error handling (permission denied)
    - _Requirements: 2.3, 2.4, 2.5, 2.6, 2.7_

- [ ] 10. Implement check engine module
  - [ ] 10.1 Implement `src/check.py` with check mode execution
    - Implement `run_check(config, logger, timeout_event)` orchestrating check mode
    - Read inventory file (error if missing, exit code 1)
    - Evaluate each inventoried directory for freshness
    - Mark inaccessible/missing directories as stale with warning
    - Generate report if stale directories found; skip report if all fresh
    - Log counts: total evaluated, fresh, stale
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8_

  - [ ]* 10.2 Write unit tests for check engine
    - Test check with all directories fresh (no report generated)
    - Test check with stale directories (report generated)
    - Test missing inventory file error
    - Test inaccessible directory handling (marked stale, warning logged)
    - Test logging of evaluation counts
    - _Requirements: 3.4, 3.5, 3.6, 3.7, 3.8_

- [ ] 11. Implement report generator module
  - [ ] 11.1 Implement `src/report.py` with XLSX report generation using openpyxl
    - Implement `generate_report(stale_dirs, report_dir, start_time)` returning path to created file
    - Create REPORTS directory if missing
    - Name file using `YYYYMMDD-HH-MM.xlsx` format from start_time
    - Write header row: "Directory Path", "Most Recent File Date"
    - Write one data row per stale directory with path and formatted date (YYYY-MM-DD HH:MM) or empty
    - Handle write errors (raise with descriptive message)
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7_

  - [ ]* 11.2 Write property test for report structure correctness
    - **Property 7: Report structure correctness**
    - **Validates: Requirements 6.4**
    - For any non-empty list of stale directories, the XLSX SHALL contain exactly one header row plus one data row per directory

  - [ ]* 11.3 Write unit tests for report generator
    - Test report file creation with correct filename format
    - Test header row content
    - Test data rows with dates and without dates (empty)
    - Test REPORTS directory auto-creation
    - Test write error handling
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7_

- [ ] 12. Checkpoint - Ensure all core module tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 13. Implement main entry point and wire all modules together
  - [ ] 13.1 Implement `src/main.py` entry point orchestrating the full application lifecycle
    - Parse CLI arguments; handle `--version` (print and exit 0) and invalid mode (error and exit 1)
    - Resolve exe directory (handle PyInstaller frozen vs script execution)
    - Initialize RunLogger as first operation after arg parsing
    - Load and validate configuration (exit 1 on errors)
    - Validate UNC path format and test accessibility (30s timeout, exit 1 on failure)
    - Start TimeoutGuard context manager (300s)
    - Route to `run_inventory()` or `run_check()` based on mode
    - Log completion status (SUCCESS/FAILURE)
    - Return exit code 0 or 1
    - Suppress all stdout output unless `--verbose` is specified
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 9.1, 9.2, 9.3, 9.4, 9.5, 9.6_

  - [ ]* 13.2 Write property test for silent execution
    - **Property 11: Silent execution without --verbose**
    - **Validates: Requirements 9.3**
    - For any valid execution without `--verbose`, the Monitor SHALL produce zero bytes on stdout

  - [ ]* 13.3 Write integration tests for end-to-end flows
    - Test full inventory mode flow (config → walk → write inventory)
    - Test full check mode flow (config → read inventory → evaluate → report)
    - Test check mode with no stale directories (no report generated)
    - Test exit code 0 on success, exit code 1 on failure
    - Test timeout enforcement during long operations
    - _Requirements: 1.1, 1.2, 9.4, 9.5, 9.6_

- [ ] 14. Configure PyInstaller build
  - [ ] 14.1 Create PyInstaller spec file and build script
    - Create `PathChecker.spec` for PyInstaller `--onefile` build targeting `src/main.py`
    - Create `build.py` script that updates `__compile_date__`, runs PyInstaller, and produces `dist/PathChecker.exe`
    - Ensure version info is embedded in the executable
    - Create `dist/` directory structure for output
    - _Requirements: 11.2_

- [ ] 15. Final checkpoint - Ensure all tests pass and build succeeds
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- The implementation language is Python as specified in the design
- External dependency: `openpyxl` for XLSX generation; all other modules use Python standard library
- Build target: single-file Windows executable via PyInstaller `--onefile`

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["2.1", "3.1", "4.1", "5.1"] },
    { "id": 2, "tasks": ["2.2", "2.3", "3.2", "3.3", "3.4", "4.2", "4.3", "4.4", "5.2", "6.1"] },
    { "id": 3, "tasks": ["6.2", "6.3"] },
    { "id": 4, "tasks": ["8.1"] },
    { "id": 5, "tasks": ["8.2", "8.3", "8.4", "9.1", "11.1"] },
    { "id": 6, "tasks": ["9.2", "9.3", "10.1", "11.2", "11.3"] },
    { "id": 7, "tasks": ["10.2"] },
    { "id": 8, "tasks": ["13.1"] },
    { "id": 9, "tasks": ["13.2", "13.3", "14.1"] }
  ]
}
```
