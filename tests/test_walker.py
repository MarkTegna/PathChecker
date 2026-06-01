"""Unit tests for the directory walker module."""

import os
import threading
import time
from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest

from src.walker import DirectoryStatus, evaluate_directory, walk_and_evaluate


class TestDirectoryStatus:
    """Tests for the DirectoryStatus dataclass."""

    def test_fresh_directory_status(self):
        """Test creating a fresh directory status."""
        now = datetime.now()
        status = DirectoryStatus(
            path=r"\\server\share\dir1",
            is_fresh=True,
            newest_file_date=now,
            error=None,
        )
        assert status.path == r"\\server\share\dir1"
        assert status.is_fresh is True
        assert status.newest_file_date == now
        assert status.error is None

    def test_stale_directory_status(self):
        """Test creating a stale directory status."""
        old_date = datetime(2020, 1, 1)
        status = DirectoryStatus(
            path=r"\\server\share\dir2",
            is_fresh=False,
            newest_file_date=old_date,
            error=None,
        )
        assert status.is_fresh is False
        assert status.newest_file_date == old_date

    def test_error_directory_status(self):
        """Test creating an error directory status."""
        status = DirectoryStatus(
            path=r"\\server\share\noaccess",
            is_fresh=False,
            newest_file_date=None,
            error="PermissionError: Access denied",
        )
        assert status.is_fresh is False
        assert status.newest_file_date is None
        assert "PermissionError" in status.error


class TestEvaluateDirectory:
    """Tests for the evaluate_directory function."""

    def test_fresh_directory(self, tmp_path):
        """Test directory with a recent file is marked fresh."""
        # Create a file with current timestamp
        test_file = tmp_path / "data.csv"
        test_file.write_text("test data")

        threshold_date = datetime.now() - timedelta(days=3)
        result = evaluate_directory(str(tmp_path), "*.csv", threshold_date)

        assert result.is_fresh is True
        assert result.newest_file_date is not None
        assert result.error is None

    def test_stale_directory(self, tmp_path):
        """Test directory with only old files is marked stale."""
        test_file = tmp_path / "old_data.csv"
        test_file.write_text("old data")
        # Set mtime to 10 days ago
        old_time = time.time() - (10 * 86400)
        os.utime(str(test_file), (old_time, old_time))

        threshold_date = datetime.now() - timedelta(days=3)
        result = evaluate_directory(str(tmp_path), "*.csv", threshold_date)

        assert result.is_fresh is False
        assert result.newest_file_date is not None
        assert result.error is None

    def test_empty_directory(self, tmp_path):
        """Test empty directory is marked stale with no newest date."""
        threshold_date = datetime.now() - timedelta(days=3)
        result = evaluate_directory(str(tmp_path), "*.*", threshold_date)

        assert result.is_fresh is False
        assert result.newest_file_date is None
        assert result.error is None

    def test_no_matching_files(self, tmp_path):
        """Test directory with files not matching pattern is stale."""
        test_file = tmp_path / "readme.txt"
        test_file.write_text("readme content")

        threshold_date = datetime.now() - timedelta(days=3)
        result = evaluate_directory(str(tmp_path), "*.csv", threshold_date)

        assert result.is_fresh is False
        assert result.newest_file_date is None
        assert result.error is None

    def test_pattern_matching_case_insensitive(self, tmp_path):
        """Test that pattern matching is case-insensitive."""
        test_file = tmp_path / "DATA.CSV"
        test_file.write_text("data")

        threshold_date = datetime.now() - timedelta(days=3)
        result = evaluate_directory(str(tmp_path), "*.csv", threshold_date)

        assert result.is_fresh is True

    def test_only_direct_children_checked(self, tmp_path):
        """Test that only direct child files are evaluated, not subdirectory files."""
        # Create a subdirectory with a fresh file
        sub_dir = tmp_path / "subdir"
        sub_dir.mkdir()
        sub_file = sub_dir / "fresh.csv"
        sub_file.write_text("fresh data")

        # Parent directory has no direct matching files
        threshold_date = datetime.now() - timedelta(days=3)
        result = evaluate_directory(str(tmp_path), "*.csv", threshold_date)

        assert result.is_fresh is False
        assert result.newest_file_date is None

    def test_nonexistent_directory(self):
        """Test evaluating a directory that doesn't exist."""
        result = evaluate_directory(
            r"C:\nonexistent_path_xyz", "*.*", datetime.now()
        )
        assert result.is_fresh is False
        assert result.newest_file_date is None
        assert result.error is not None

    def test_newest_file_date_tracks_most_recent(self, tmp_path):
        """Test that newest_file_date reflects the most recent matching file."""
        # Create two files with different mtimes
        file1 = tmp_path / "old.csv"
        file1.write_text("old")
        old_time = time.time() - (5 * 86400)
        os.utime(str(file1), (old_time, old_time))

        file2 = tmp_path / "new.csv"
        file2.write_text("new")
        # file2 has current mtime

        threshold_date = datetime.now() - timedelta(days=3)
        result = evaluate_directory(str(tmp_path), "*.csv", threshold_date)

        assert result.is_fresh is True
        # newest_file_date should be close to now (file2's mtime)
        assert result.newest_file_date is not None
        assert (datetime.now() - result.newest_file_date).total_seconds() < 60


class TestWalkAndEvaluate:
    """Tests for the walk_and_evaluate function."""

    def test_basic_traversal(self, tmp_path):
        """Test basic directory traversal returns results for all dirs."""
        # Create structure: root/dir1, root/dir2
        dir1 = tmp_path / "dir1"
        dir1.mkdir()
        dir2 = tmp_path / "dir2"
        dir2.mkdir()

        # Add a fresh file to dir1
        (dir1 / "data.csv").write_text("data")

        logger = MagicMock()
        timeout_event = threading.Event()

        results = walk_and_evaluate(
            str(tmp_path), "*.*", 3, logger, timeout_event
        )

        # Should have results for root, dir1, and dir2
        paths = [r.path for r in results]
        assert str(tmp_path) in paths
        assert str(dir1) in paths
        assert str(dir2) in paths

    def test_timeout_raises_error(self, tmp_path):
        """Test that a set timeout_event raises TimeoutError."""
        (tmp_path / "dir1").mkdir()

        logger = MagicMock()
        timeout_event = threading.Event()
        timeout_event.set()  # Already timed out

        with pytest.raises(TimeoutError):
            walk_and_evaluate(str(tmp_path), "*.*", 3, logger, timeout_event)

    def test_freshness_evaluation_during_walk(self, tmp_path):
        """Test that directories are correctly evaluated during walk."""
        fresh_dir = tmp_path / "fresh"
        fresh_dir.mkdir()
        (fresh_dir / "recent.csv").write_text("data")

        stale_dir = tmp_path / "stale"
        stale_dir.mkdir()
        stale_file = stale_dir / "old.csv"
        stale_file.write_text("old data")
        old_time = time.time() - (10 * 86400)
        os.utime(str(stale_file), (old_time, old_time))

        logger = MagicMock()
        timeout_event = threading.Event()

        results = walk_and_evaluate(
            str(tmp_path), "*.csv", 3, logger, timeout_event
        )

        result_map = {r.path: r for r in results}
        assert result_map[str(fresh_dir)].is_fresh is True
        assert result_map[str(stale_dir)].is_fresh is False
