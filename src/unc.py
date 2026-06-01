"""UNC path validator module for PathChecker.

Validates UNC path format and tests network accessibility with timeout enforcement.
"""

import os
import threading


def validate_unc_format(path: str) -> bool:
    """Check if path matches \\\\server\\share format.

    A valid UNC path must begin with '\\\\' followed by a non-empty server name,
    then '\\', then a non-empty share name. Additional subfolders after the share
    name are permitted.

    Args:
        path: The path string to validate.

    Returns:
        True if the path is a valid UNC path, False otherwise.

    Examples:
        >>> validate_unc_format(r"\\\\server\\share")
        True
        >>> validate_unc_format(r"\\\\server\\share\\subfolder")
        True
        >>> validate_unc_format(r"C:\\local")
        False
        >>> validate_unc_format(r"\\\\server")
        False
        >>> validate_unc_format(r"\\\\")
        False
    """
    if not isinstance(path, str):
        return False

    # Must start with \\
    if not path.startswith("\\\\"):
        return False

    # Remove the leading \\ and split on the next backslash
    remainder = path[2:]

    # Must have at least one backslash separating server and share
    if "\\" not in remainder:
        return False

    parts = remainder.split("\\", 1)
    server = parts[0]
    share_and_rest = parts[1]

    # Server name must be non-empty
    if not server:
        return False

    # Share name must be non-empty (take first segment if there are subfolders)
    # share_and_rest could be "share" or "share\subfolder\..."
    share = share_and_rest.split("\\", 1)[0]
    if not share:
        return False

    return True


def test_unc_access(path: str, timeout_seconds: int = 30) -> tuple[bool, str]:
    """Test if a UNC path is accessible within the specified timeout.

    Uses a background thread to attempt os.listdir() on the path. If the call
    does not return within timeout_seconds, the path is considered unreachable.

    Args:
        path: The UNC path to test for accessibility.
        timeout_seconds: Maximum seconds to wait for access (default 30).

    Returns:
        A tuple of (success, error_message) where:
        - (True, "") if the path is accessible
        - (False, "error description") if not accessible or timeout exceeded
    """
    result: list[tuple[bool, str]] = []

    def _try_access():
        """Attempt to list the directory contents."""
        try:
            os.listdir(path)
            result.append((True, ""))
        except PermissionError as e:
            result.append((False, f"Permission denied: {e}"))
        except OSError as e:
            result.append((False, f"OS error: {e}"))

    thread = threading.Thread(target=_try_access, daemon=True)
    thread.start()
    thread.join(timeout=timeout_seconds)

    if thread.is_alive():
        # Thread did not complete within the timeout
        return (False, f"UNC path access timed out after {timeout_seconds} seconds: {path}")

    if result:
        return result[0]

    # Should not happen, but handle gracefully
    return (False, f"UNC path access failed with no result: {path}")
