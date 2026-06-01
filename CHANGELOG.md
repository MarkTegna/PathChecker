# Changelog

## [0.2.0] - 2026-05-31

### Changed
- Inventory mode is now additive — re-running inventory only adds new directories, never removes existing ones
- Existing inventory entries are preserved across runs (case-insensitive duplicate detection)

### Added
- Log message showing merge counts: "X existing + Y new = Z total"

## [0.1.0] - 2026-05-31

### Added
- Initial release
- Inventory mode: recursively walks UNC path, builds baseline of active directories
- Check mode: evaluates directories against inventory, generates XLSX report of stale ones
- Configurable staleness threshold (default 3 days)
- Configurable file pattern filtering (default *.*)
- Configurable execution timeout (default 900 seconds)
- XLSX report generation in REPORTS directory
- Timestamped log files in LOGS directory
- Auto-generated config.ini with all defaults and commented alternatives
- Silent execution mode for Windows scheduled tasks
- UNC path validation and 30-second accessibility timeout
- --version, --verbose, --help command-line flags
- PyInstaller single-file executable build

### Fixed
- Execution timeout increased from 300s to 900s default (large network shares)
- Timeout now configurable via config.ini
