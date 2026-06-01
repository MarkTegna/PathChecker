# Requirements Document

## Introduction

Directory Freshness Monitor is a standalone Python program (compiled to .exe via PyInstaller) that runs as a Windows scheduled task with no user interaction. It monitors a configured UNC path and ensures that certain directories are receiving regular file updates. The program operates in two modes: Inventory mode (builds a baseline of active directories) and Check mode (compares current state against the baseline and reports stale directories). Version 0.0.1, authored by Mark Oldham.

## Glossary

- **Monitor**: The Directory Freshness Monitor application
- **UNC_Path**: The configured network share path to monitor (e.g., \\\\eit-pripiifs01\\Traffic)
- **Inventory_File**: The INI file containing the list of active directories discovered during Inventory mode
- **Staleness_Threshold**: The number of days after which a directory is considered stale if no file updates have occurred (default: 3 days)
- **Active_Directory**: A directory that contains at least one file matching the file pattern with a modification date within the Staleness_Threshold
- **Stale_Directory**: A directory listed in the Inventory_File that does not contain any file matching the file pattern with a modification date within the Staleness_Threshold
- **File_Pattern**: A glob pattern used to filter which files are considered when evaluating directory freshness (default: *.*)
- **Configuration_File**: The INI file containing all configurable settings for the Monitor
- **Report**: An XLSX file written to the REPORTS directory containing details of stale directories
- **Run_Log**: A timestamped log file written to the LOGS directory recording the Monitor's execution details

## Requirements

### Requirement 1: Operating Modes

**User Story:** As a system administrator, I want the Monitor to support distinct Inventory and Check modes, so that I can first establish a baseline of active directories and then monitor them for staleness.

#### Acceptance Criteria

1. WHEN the Monitor is invoked with the inventory mode argument, THE Monitor SHALL recursively walk all subdirectories under the configured UNC_Path and generate an Inventory_File listing every Active_Directory.
2. WHEN the Monitor is invoked with the check mode argument, THE Monitor SHALL recursively walk all subdirectories under the configured UNC_Path and compare each directory listed in the Inventory_File against the Staleness_Threshold.
3. IF the Monitor is invoked without a mode argument or with a mode argument value other than "inventory" or "check", THEN THE Monitor SHALL log an error message indicating the accepted values and exit with a non-zero return code.
4. THE Monitor SHALL accept the operating mode via a --mode command-line argument with a value of "inventory" or "check".

### Requirement 2: Inventory Mode

**User Story:** As a system administrator, I want the Monitor to build an inventory of active directories, so that I have a baseline to compare against during check runs.

#### Acceptance Criteria

1. WHEN running in inventory mode, THE Monitor SHALL recursively traverse all subdirectory levels below the configured UNC_Path.
2. WHEN running in inventory mode, THE Monitor SHALL include a directory in the Inventory_File only if that directory contains at least one direct child file matching the File_Pattern with a file-system last-modified timestamp within the Staleness_Threshold.
3. WHEN running in inventory mode, THE Monitor SHALL write the Inventory_File in INI format containing a single section named [ActiveDirectories] where each key is a sequential integer starting at 1 and each value is the full UNC path of an Active_Directory.
4. WHEN running in inventory mode, THE Monitor SHALL overwrite any existing Inventory_File.
5. WHEN running in inventory mode, THE Monitor SHALL log the total number of directories scanned and the number of Active_Directories found.
6. WHEN running in inventory mode and no Active_Directories are found, THE Monitor SHALL write the Inventory_File containing an empty [ActiveDirectories] section and log a warning indicating zero active directories were discovered.
7. IF the Inventory_File path is not writable when running in inventory mode, THEN THE Monitor SHALL log an error message indicating the file could not be written and exit with a non-zero return code.

### Requirement 3: Check Mode

**User Story:** As a system administrator, I want the Monitor to check directory freshness against the inventory, so that I am alerted when directories stop receiving updates.

#### Acceptance Criteria

1. WHEN running in check mode, THE Monitor SHALL recursively traverse all subdirectory levels below the configured UNC_Path.
2. WHEN running in check mode, THE Monitor SHALL evaluate each directory listed in the Inventory_File to determine if it contains at least one file matching the File_Pattern with a modification date within the Staleness_Threshold.
3. WHEN running in check mode, THE Monitor SHALL identify as a Stale_Directory any directory in the Inventory_File that does not meet the freshness criteria.
4. WHEN running in check mode, IF one or more Stale_Directories are identified, THEN THE Monitor SHALL generate a Report listing all Stale_Directories.
5. WHEN running in check mode, IF no Stale_Directories are identified, THEN THE Monitor SHALL log that all monitored directories are fresh and shall not generate a Report.
6. IF the Inventory_File does not exist when check mode is invoked, THEN THE Monitor SHALL log an error message and exit with a non-zero return code.
7. IF a directory listed in the Inventory_File is not accessible or does not exist on the filesystem during check mode, THEN THE Monitor SHALL log a warning for that directory, include it in the Report as a Stale_Directory, and continue processing remaining directories.
8. WHEN running in check mode, THE Monitor SHALL log the total number of directories evaluated, the number of fresh directories, and the number of Stale_Directories identified.

### Requirement 4: Staleness Threshold Configuration

**User Story:** As a system administrator, I want to configure the staleness threshold, so that I can adjust sensitivity based on expected update frequency.

#### Acceptance Criteria

1. THE Monitor SHALL use a single global Staleness_Threshold value, expressed in whole days, for all directory evaluations.
2. IF no Staleness_Threshold key is present in the Configuration_File or the key is present with an empty value, THEN THE Monitor SHALL use a default Staleness_Threshold of 3 days.
3. IF a Staleness_Threshold value is specified in the Configuration_File, THEN THE Monitor SHALL use that value, interpreted as whole days, for all directory evaluations.
4. IF the Staleness_Threshold value in the Configuration_File is not a positive integer between 1 and 365 inclusive, THEN THE Monitor SHALL log an error message indicating the invalid threshold value and exit with a non-zero return code.

### Requirement 5: File Pattern Filtering

**User Story:** As a system administrator, I want to configure which file patterns are considered, so that I can focus monitoring on relevant file types.

#### Acceptance Criteria

1. IF no File_Pattern value is specified in the Configuration_File, THEN THE Monitor SHALL default the File_Pattern to *.* (all files).
2. WHEN a File_Pattern is specified in the Configuration_File, THE Monitor SHALL use that pattern to filter which files are considered during directory evaluation.
3. THE Monitor SHALL support standard glob pattern syntax for File_Pattern values, including wildcard (*), single-character (?), and character-range ([]) matching, applied case-insensitively consistent with Windows filesystem behavior.
4. THE Monitor SHALL evaluate only files matching the File_Pattern when determining directory freshness.
5. IF the File_Pattern value in the Configuration_File is not a valid glob pattern, THEN THE Monitor SHALL log an error message and exit with a non-zero return code.

### Requirement 6: Report Generation

**User Story:** As a system administrator, I want stale directory reports in XLSX format, so that I can review and share findings easily.

#### Acceptance Criteria

1. WHEN stale directories are detected in check mode, THE Monitor SHALL generate an XLSX Report file.
2. THE Monitor SHALL write the Report to the .\REPORTS directory relative to the Monitor executable location.
3. THE Monitor SHALL name the Report file using the format YYYYMMDD-HH-MM.xlsx where the timestamp reflects the Monitor's execution start time in 24-hour format.
4. THE Monitor SHALL structure the Report with a header row containing column labels followed by one data row per Stale_Directory, where each row includes the directory path and the modification date of the most recent file matching the File_Pattern displayed in YYYY-MM-DD HH:MM format.
5. IF the REPORTS directory does not exist, THEN THE Monitor SHALL create the REPORTS directory before writing the Report.
6. IF a Stale_Directory contains no files matching the File_Pattern, THEN THE Monitor SHALL display the most recent file date as empty in the Report for that directory.
7. IF the Monitor fails to write the Report file due to a file system error, THEN THE Monitor SHALL log an error message indicating the failure reason and exit with a non-zero return code.

### Requirement 7: Logging

**User Story:** As a system administrator, I want execution logs for each run, so that I can troubleshoot issues and verify the Monitor is running correctly.

#### Acceptance Criteria

1. THE Monitor SHALL generate a Run_Log file with a .log extension for every execution regardless of mode.
2. THE Monitor SHALL write the Run_Log to the .\LOGS directory relative to the Monitor executable location.
3. THE Monitor SHALL name the Run_Log file using the YYYYMMDD-HH-MM timestamp format in 24-hour notation (e.g., 20250115-14-30.log).
4. THE Monitor SHALL log the start time, end time, mode, all Configuration_File setting values, and completion status in the Run_Log, where completion status is one of "SUCCESS" or "FAILURE".
5. THE Monitor SHALL log any errors encountered during execution to the Run_Log, including the operation that failed and the associated system error message.
6. IF the LOGS directory does not exist, THEN THE Monitor SHALL create the LOGS directory before writing the Run_Log.
7. IF a Run_Log file with the same timestamp name already exists, THEN THE Monitor SHALL append a numeric suffix (e.g., 20250115-14-30_2.log) to avoid overwriting the existing log.

### Requirement 8: Configuration File

**User Story:** As a system administrator, I want all settings in a single INI file, so that I can manage the Monitor's behavior without modifying code.

#### Acceptance Criteria

1. THE Monitor SHALL read all configurable settings from the Configuration_File in INI format located in the same directory as the Monitor executable.
2. THE Monitor SHALL support the following settings in the Configuration_File: UNC_Path (default: \\\\eit-pripiifs01\\Traffic), Staleness_Threshold (default: 3), File_Pattern (default: *.*), Inventory_File path (default: .\\inventory.ini), Report output directory (default: .\\REPORTS), and Log output directory (default: .\\LOGS).
3. WHEN the Configuration_File does not exist in the same directory as the Monitor executable, THE Monitor SHALL generate a default Configuration_File with all settings populated with their default values.
4. THE Monitor SHALL include commented-out alternative values for File_Pattern (e.g., *.csv, *.xml, *.txt) and Staleness_Threshold (e.g., 1, 5, 7) in the generated default Configuration_File.
5. THE Monitor SHALL include a placeholder section named [email] in the Configuration_File containing commented-out keys for future email notification settings.
6. IF the Configuration_File contains invalid INI syntax that prevents parsing, THEN THE Monitor SHALL log an error message indicating the Configuration_File cannot be parsed and exit with a non-zero return code.
7. IF the Configuration_File exists but is missing one or more required settings, THEN THE Monitor SHALL use the default value for each missing setting and log a warning for each defaulted setting.
8. IF the Staleness_Threshold value in the Configuration_File is not a positive integer between 1 and 365, THEN THE Monitor SHALL log an error message and exit with a non-zero return code.

### Requirement 9: Silent Execution

**User Story:** As a system administrator, I want the Monitor to run without user interaction, so that it can execute reliably as a Windows scheduled task.

#### Acceptance Criteria

1. THE Monitor SHALL execute without requiring any user input or interaction, including no stdin reads, no modal dialogs, and no confirmation prompts.
2. THE Monitor SHALL not display any graphical user interface elements.
3. THE Monitor SHALL not write output to the console except when invoked with the --verbose or --help command-line argument.
4. WHEN the Monitor completes execution without encountering a terminating error, THE Monitor SHALL return exit code 0.
5. IF the Monitor encounters a terminating error (invalid configuration, missing Inventory_File in check mode, or inaccessible UNC_Path), THEN THE Monitor SHALL return exit code 1.
6. THE Monitor SHALL enforce a maximum execution timeout of 300 seconds, after which it SHALL log a timeout error to the Run_Log and exit with a non-zero return code.

### Requirement 10: UNC Path Access

**User Story:** As a system administrator, I want the Monitor to access network shares via UNC paths, so that I can monitor directories on file servers.

#### Acceptance Criteria

1. THE Monitor SHALL access the configured UNC_Path using standard Windows network file system operations.
2. IF the configured UNC_Path does not begin with \\\\ followed by a server name and share name, THEN THE Monitor SHALL log an error message indicating the path is not a valid UNC path and exit with a non-zero return code.
3. IF the configured UNC_Path is not accessible within 30 seconds of the access attempt, THEN THE Monitor SHALL log an error message indicating the path is unreachable and exit with a non-zero return code.
4. IF a subdirectory under the UNC_Path is not accessible due to permissions, THEN THE Monitor SHALL log a warning that includes the full path of the inaccessible directory and continue processing remaining directories.
5. IF a subdirectory under the UNC_Path becomes inaccessible due to a network error during traversal, THEN THE Monitor SHALL log a warning that includes the full path and the nature of the error and continue processing remaining directories.

### Requirement 11: Version and Metadata

**User Story:** As a system administrator, I want the Monitor to report its version, so that I can verify which build is deployed.

#### Acceptance Criteria

1. WHEN the Monitor is invoked with the `--version` flag, THE Monitor SHALL print the version number, author name, and compile date to stdout, each on a separate labeled line in the format `Label: Value` (e.g., "Version: 0.0.1", "Author: Mark Oldham", "Compile Date: 2025-01-15").
2. THE Monitor SHALL embed the version string following MAJOR.MINOR.PATCH format with an optional letter suffix (e.g., "0.0.1", "0.0.1a"), author "Mark Oldham", and compile date in ISO 8601 date format (YYYY-MM-DD) within the executable.
3. WHEN the Monitor is invoked with the `--version` flag, THE Monitor SHALL display the version information and exit with return code 0 without performing any monitoring operations.
