"""Command-line argument parsing for PathChecker."""

import argparse
import sys

from src.version import __version__, __author__, __compile_date__


def _version_string() -> str:
    """Format version information as Label: Value lines."""
    return (
        f"Version: {__version__}\n"
        f"Author: {__author__}\n"
        f"Compile Date: {__compile_date__}"
    )


class _VersionAction(argparse.Action):
    """Custom action to print version info and exit with code 0."""

    def __init__(self, option_strings, dest=argparse.SUPPRESS,
                 default=argparse.SUPPRESS, help=None):  # noqa: A002  # pylint: disable=redefined-builtin
        super().__init__(option_strings=option_strings, dest=dest,
                         default=default, nargs=0, help=help)

    def __call__(self, parser, namespace, values, option_string=None):
        print(_version_string())
        sys.exit(0)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Arguments:
        --mode {inventory|check}  Operating mode (required unless --version/--help)
        --verbose                 Enable console output
        --version                 Print version info and exit
        --help                    Print help and exit

    Args:
        argv: List of argument strings. Uses sys.argv[1:] if None.

    Returns:
        argparse.Namespace with parsed arguments.
    """
    parser = argparse.ArgumentParser(
        prog="PathChecker",
        description="Directory Freshness Monitor - monitors directories for staleness.",
        add_help=True,
    )

    parser.add_argument(
        "--mode",
        choices=["inventory", "check"],
        help="Operating mode: 'inventory' to build baseline, 'check' to evaluate freshness",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        default=False,
        help="Enable console output",
    )

    parser.add_argument(
        "--version",
        action=_VersionAction,
        help="Print version info and exit",
    )

    args = parser.parse_args(argv)

    # --mode is required unless --version or --help was used (both exit before here)
    if args.mode is None:
        parser.error("the following arguments are required: --mode")

    return args
