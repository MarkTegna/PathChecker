"""Unit tests for UNC path validator module."""

import os
import threading
import time
from unittest.mock import patch

import pytest

from src.unc import test_unc_access as unc_test_access, validate_unc_format


class TestValidateUncFormat:
    """Tests for validate_unc_format function."""

    def test_valid_server_share(self):
        """Valid \\\\server\\share path returns True."""
        assert validate_unc_format(r"\\server\share") is True

    def test_valid_server_share_subfolder(self):
        """Valid \\\\server\\share\\subfolder path returns True."""
        assert validate_unc_format(r"\\server\share\subfolder") is True

    def test_valid_server_share_deep_path(self):
        """Valid deep UNC path returns True."""
        assert validate_unc_format(r"\\server\share\sub1\sub2\sub3") is True

    def test_valid_with_hyphenated_names(self):
        """Server and share names with hyphens are valid."""
        assert validate_unc_format(r"\\eit-pripiifs01\Traffic") is True

    def test_invalid_local_drive(self):
        """Local drive path returns False."""
        assert validate_unc_format(r"C:\local") is False

    def test_invalid_single_backslash(self):
        """Single backslash prefix returns False."""
        assert validate_unc_format(r"\server\share") is False

    def test_invalid_server_only(self):
        """\\\\server without share returns False."""
        assert validate_unc_format(r"\\server") is False

    def test_invalid_double_backslash_only(self):
        """\\\\ alone returns False."""
        assert validate_unc_format("\\\\") is False

    def test_invalid_empty_string(self):
        """Empty string returns False."""
        assert validate_unc_format("") is False

    def test_invalid_empty_server_name(self):
        """Empty server name (\\\\\\\\share) returns False."""
        assert validate_unc_format(r"\\\share") is False

    def test_invalid_empty_share_name(self):
        """Empty share name (\\\\server\\) returns False."""
        assert validate_unc_format("\\\\server\\") is False

    def test_invalid_relative_path(self):
        """Relative path returns False."""
        assert validate_unc_format(r"relative\path") is False

    def test_invalid_forward_slashes(self):
        """Forward slashes are not valid UNC format."""
        assert validate_unc_format("//server/share") is False

    def test_invalid_non_string(self):
        """Non-string input returns False."""
        assert validate_unc_format(None) is False
        assert validate_unc_format(123) is False


class TestTestUncAccess:
    """Tests for test_unc_access function."""

    @patch("src.unc.os.listdir")
    def test_accessible_path(self, mock_listdir):
        """Accessible path returns (True, '')."""
        mock_listdir.return_value = ["file1.txt", "file2.txt"]
        success, error = unc_test_access(r"\\server\share")
        assert success is True
        assert error == ""

    @patch("src.unc.os.listdir")
    def test_permission_denied(self, mock_listdir):
        """PermissionError returns (False, error message)."""
        mock_listdir.side_effect = PermissionError("Access is denied")
        success, error = unc_test_access(r"\\server\share")
        assert success is False
        assert "Permission denied" in error

    @patch("src.unc.os.listdir")
    def test_os_error(self, mock_listdir):
        """OSError returns (False, error message)."""
        mock_listdir.side_effect = OSError("Network path not found")
        success, error = unc_test_access(r"\\server\share")
        assert success is False
        assert "OS error" in error

    @patch("src.unc.os.listdir")
    def test_timeout_exceeded(self, mock_listdir):
        """Path that takes too long returns timeout error."""

        def slow_listdir(path):
            time.sleep(5)
            return []

        mock_listdir.side_effect = slow_listdir
        success, error = unc_test_access(r"\\server\share", timeout_seconds=1)
        assert success is False
        assert "timed out" in error

    @patch("src.unc.os.listdir")
    def test_custom_timeout(self, mock_listdir):
        """Custom timeout value is respected."""
        mock_listdir.return_value = []
        success, error = unc_test_access(r"\\server\share", timeout_seconds=10)
        assert success is True
        assert error == ""

    @patch("src.unc.os.listdir")
    def test_empty_directory_accessible(self, mock_listdir):
        """Empty directory is still accessible."""
        mock_listdir.return_value = []
        success, error = unc_test_access(r"\\server\share")
        assert success is True
        assert error == ""
