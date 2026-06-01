"""Build script for PathChecker (Directory Freshness Monitor).

Handles version management, PyInstaller compilation, and distribution packaging.

Usage:
    python build.py

Build process:
    1. Parse current version from src/version.py
    2. Apply user-build version increment (remove letter suffix, increment PATCH)
    3. Update __compile_date__ to today's date
    4. Run PyInstaller with --onefile targeting src/main.py
    5. Create dist/PathChecker_v{version}.zip containing PathChecker.exe
    6. Print success/failure message with version info
"""

import os
import re
import subprocess
import sys
import zipfile
from datetime import date


VERSION_FILE = os.path.join("src", "version.py")
SPEC_FILE = "PathChecker.spec"
DIST_DIR = "dist"
EXE_NAME = "PathChecker.exe"


def read_version_file() -> str:
    """Read the contents of src/version.py."""
    with open(VERSION_FILE, "r", encoding="utf-8") as f:
        return f.read()


def parse_version(content: str) -> str:
    """Extract the __version__ value from version.py content."""
    match = re.search(r'__version__\s*=\s*"([^"]+)"', content)
    if not match:
        raise ValueError(f"Could not parse __version__ from {VERSION_FILE}")
    return match.group(1)


def increment_version(version: str) -> str:
    """Apply user-build version increment rules.

    Rules (per steering):
    - Remove letter suffix if present
    - Increment PATCH

    Examples:
        0.0.1a -> 0.0.2
        0.0.1  -> 0.0.2
        1.2.3b -> 1.2.4
    """
    # Match version pattern: MAJOR.MINOR.PATCH[LETTER]
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)([a-z])?$", version)
    if not match:
        raise ValueError(f"Invalid version format: {version}")

    major = int(match.group(1))
    minor = int(match.group(2))
    patch = int(match.group(3))
    # Letter suffix is removed and PATCH is incremented
    patch += 1

    return f"{major}.{minor}.{patch}"


def update_version_file(content: str, new_version: str, compile_date: str) -> str:
    """Update __version__ and __compile_date__ in version.py content."""
    # Update version
    content = re.sub(
        r'__version__\s*=\s*"[^"]+"',
        f'__version__ = "{new_version}"',
        content,
    )
    # Update compile date
    content = re.sub(
        r'__compile_date__\s*=\s*"[^"]+"',
        f'__compile_date__ = "{compile_date}"',
        content,
    )
    return content


def write_version_file(content: str) -> None:
    """Write updated content to src/version.py."""
    with open(VERSION_FILE, "w", encoding="utf-8") as f:
        f.write(content)


def run_pyinstaller() -> bool:
    """Run PyInstaller using the spec file. Returns True on success."""
    cmd = [sys.executable, "-m", "PyInstaller", SPEC_FILE, "--noconfirm"]
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False, check=False)
    return result.returncode == 0


def create_zip(version: str) -> str:
    """Create distribution zip file containing PathChecker.exe.

    Returns the path to the created zip file.
    """
    os.makedirs(DIST_DIR, exist_ok=True)

    zip_filename = f"PathChecker_v{version}.zip"
    zip_path = os.path.join(DIST_DIR, zip_filename)
    exe_path = os.path.join(DIST_DIR, EXE_NAME)

    if not os.path.exists(exe_path):
        raise FileNotFoundError(f"Executable not found: {exe_path}")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        # Add the executable
        zf.write(exe_path, EXE_NAME)

        # Add config.ini if it exists in the project root
        config_path = "config.ini"
        if os.path.exists(config_path):
            zf.write(config_path, "config.ini")

    return zip_path


def main() -> int:
    """Execute the build process. Returns 0 on success, 1 on failure."""
    print("=" * 60)
    print("PathChecker Build Script")
    print("=" * 60)

    # Step 1: Read current version
    try:
        content = read_version_file()
        current_version = parse_version(content)
        print(f"\nCurrent version: {current_version}")
    except (FileNotFoundError, ValueError) as e:
        print(f"\nERROR: {e}")
        return 1

    # Step 2: Increment version (user build rules)
    try:
        new_version = increment_version(current_version)
        print(f"New version:     {new_version}")
    except ValueError as e:
        print(f"\nERROR: {e}")
        return 1

    # Step 3: Update version file with new version and compile date
    today = date.today().isoformat()  # YYYY-MM-DD format
    print(f"Compile date:    {today}")

    updated_content = update_version_file(content, new_version, today)
    write_version_file(updated_content)
    print(f"\nUpdated {VERSION_FILE}")

    # Step 4: Run PyInstaller
    print("\nBuilding executable...")
    if not run_pyinstaller():
        print("\nERROR: PyInstaller build failed!")
        print("Version file has been updated but executable was not created.")
        return 1

    # Step 5: Verify executable exists
    exe_path = os.path.join(DIST_DIR, EXE_NAME)
    if not os.path.exists(exe_path):
        print(f"\nERROR: Expected executable not found at {exe_path}")
        return 1

    exe_size = os.path.getsize(exe_path) / (1024 * 1024)  # MB
    print(f"\nExecutable created: {exe_path} ({exe_size:.1f} MB)")

    # Step 6: Create distribution zip
    try:
        zip_path = create_zip(new_version)
        zip_size = os.path.getsize(zip_path) / (1024 * 1024)  # MB
        print(f"Distribution zip: {zip_path} ({zip_size:.1f} MB)")
    except (FileNotFoundError, OSError) as e:
        print(f"\nERROR: Failed to create zip: {e}")
        return 1

    # Success summary
    print("\n" + "=" * 60)
    print("BUILD SUCCESSFUL")
    print("=" * 60)
    print(f"  Version:      {new_version}")
    print(f"  Compile Date: {today}")
    print(f"  Executable:   {exe_path}")
    print(f"  Distribution: {zip_path}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
