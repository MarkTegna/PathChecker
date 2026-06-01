"""Main entry point for the Directory Freshness Monitor (PathChecker).

Orchestrates the full application lifecycle: argument parsing, configuration
loading, validation, mode routing, and exit code management.
"""

import os
import sys
from datetime import datetime

from src.cli import parse_args
from src.config import load_config, validate_config
from src.logger import RunLogger
from src.timeout import TimeoutGuard
from src.unc import test_unc_access, validate_unc_format


def _resolve_exe_dir() -> str:
    """Determine the executable/project root directory.

    For PyInstaller --onefile frozen executables, uses the directory
    containing the executable. For script execution, uses the parent
    of the src/ directory (project root).

    Returns:
        Absolute path to the project/executable root directory.
    """
    if getattr(sys, "frozen", False):
        # Running as PyInstaller frozen executable
        return os.path.dirname(sys.executable)
    # Running as script: src/main.py -> go up one level to project root
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _resolve_relative_path(path: str, exe_dir: str) -> str:
    """Resolve a potentially relative path against the exe directory.

    Paths starting with '.\\' or './' are treated as relative to exe_dir.
    Absolute paths (including UNC paths) are returned unchanged.

    Args:
        path: The path to resolve.
        exe_dir: The base directory for relative path resolution.

    Returns:
        Absolute path string.
    """
    if os.path.isabs(path):
        return path
    # Relative paths are resolved against exe_dir
    return os.path.normpath(os.path.join(exe_dir, path))


def main() -> int:  # pylint: disable=too-many-statements,too-many-branches,import-outside-toplevel
    """Entry point. Returns exit code 0 (success) or 1 (failure)."""
    # Parse CLI arguments first
    # argparse handles --version (exits 0) and --help (exits 0) internally
    # Invalid mode causes argparse to print error and exit with code 2
    try:
        args = parse_args()
    except SystemExit as e:
        # --version exits with 0, --help exits with 0, invalid args exit with 2
        # Map argparse exit code 2 (usage error) to 1 for our convention
        if e.code == 0:
            return 0
        return 1

    # Suppress stdout unless --verbose is specified
    _devnull = None
    if not args.verbose:
        _devnull = open(os.devnull, "w", encoding="utf-8")  # pylint: disable=consider-using-with
        sys.stdout = _devnull

    exit_code = 1
    logger = None

    try:
        # Determine exe directory
        exe_dir = _resolve_exe_dir()

        # Load configuration (may create default config.ini)
        config = load_config(exe_dir)

        # Resolve relative paths in config to absolute paths based on exe_dir
        config.log_dir = _resolve_relative_path(config.log_dir, exe_dir)
        config.inventory_file = _resolve_relative_path(config.inventory_file, exe_dir)
        config.report_dir = _resolve_relative_path(config.report_dir, exe_dir)

        # Initialize RunLogger with resolved log_dir
        start_time = datetime.now()
        logger = RunLogger(config.log_dir, start_time)

        # Log mode
        logger.log_mode(args.mode)

        # Validate configuration
        errors = validate_config(config)
        if errors:
            for error in errors:
                logger.error(f"Configuration error: {error}")
            return 1

        # Log configuration values
        logger.log_config(config)

        # Validate UNC path format
        if not validate_unc_format(config.unc_path):
            logger.error(
                f"UNC_Path is not a valid UNC path: '{config.unc_path}'. "
                "Expected format: \\\\server\\share"
            )
            return 1

        # Test UNC path accessibility (30-second timeout)
        accessible, error_msg = test_unc_access(config.unc_path, 30)
        if not accessible:
            logger.error(f"UNC path is not accessible: {error_msg}")
            return 1

        # Start timeout guard and route to appropriate mode
        with TimeoutGuard(config.timeout_seconds) as guard:
            if args.mode == "inventory":
                from src.inventory import run_inventory  # pylint: disable=import-outside-toplevel

                exit_code = run_inventory(config, logger, guard.timeout_event)
            elif args.mode == "check":
                from src.check import run_check  # pylint: disable=import-outside-toplevel

                exit_code = run_check(config, logger, guard.timeout_event)

    except TimeoutError:
        if logger:
            logger.error(f"Execution timeout exceeded ({config.timeout_seconds} seconds)")
        exit_code = 1
    except SystemExit as e:
        # load_config raises SystemExit on invalid INI syntax
        if logger:
            logger.error(f"Fatal error: {e}")
        exit_code = 1
    except Exception as e:  # pylint: disable=broad-exception-caught
        if logger:
            logger.error(f"Unexpected error: {type(e).__name__}: {e}")
        exit_code = 1
    finally:
        # Log completion status
        if logger:
            logger.log_completion("SUCCESS" if exit_code == 0 else "FAILURE")

        # Restore stdout if it was suppressed
        if sys.stdout != sys.__stdout__:
            sys.stdout.close()
            sys.stdout = sys.__stdout__

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
