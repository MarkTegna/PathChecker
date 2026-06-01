"""Timeout guard module for enforcing execution time limits.

Uses threading.Timer to set a flag after a configurable timeout period.
The main loop checks the timeout_event periodically and raises TimeoutError if set.
"""

import threading


class TimeoutGuard:
    """Context manager that enforces execution timeout using threading.Timer.

    Usage:
        with TimeoutGuard(300) as guard:
            while not guard.timeout_event.is_set():
                # do work
                pass

    The timeout_event is a threading.Event that gets set when the timer fires.
    The main loop and walker should check this event periodically and raise
    TimeoutError if set.
    """

    def __init__(self, timeout_seconds: int = 300):
        """Initialize the timeout guard.

        Args:
            timeout_seconds: Maximum execution time in seconds (default 300).
        """
        self.timeout_seconds = timeout_seconds
        self.timeout_event = threading.Event()
        self._timer: threading.Timer | None = None

    def _on_timeout(self) -> None:
        """Callback fired when the timer expires. Sets the timeout event flag."""
        self.timeout_event.set()

    def __enter__(self) -> "TimeoutGuard":
        """Start the timeout timer and return self."""
        self._timer = threading.Timer(self.timeout_seconds, self._on_timeout)
        self._timer.daemon = True
        self._timer.start()
        return self

    def __exit__(self, *args) -> None:
        """Cancel the timer on normal exit to clean up the background thread."""
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
