# Code Explanation and Presentation Guide

## Project Overview

This project demonstrates file integrity checking using cryptographic hash functions. The script in `hash_files.py` scans a folder, calculates a hash for every file, saves the results, and compares a later run with the saved snapshot.

A hash is a fixed-length representation of a file's contents. If the contents change, the hash should change. SHA-256 normally produces a 64-character hexadecimal value. It is useful for checking whether a file has been modified because the same file always gives the same hash.

## Project Files

- `hash_files.py`: Main Python program.
- `logo.py`: Stores the ASCII banner and project presentation text.
- `test_folder/`: Contains text files used as test data.
- `.hash_snapshot.json`: Stores hashes from the previous run.
- `README.md`: Setup, usage, legal, and algorithm information.
- `filewatch.py`: Creates recursive file baselines and compares folders with saved baselines.
- `baseline.json`: Stores the recursive baseline created by `filewatch.py`.
- `test_filewatch.py`: Unit tests for recursive scanning, baselines, additions, modifications, and deletions.

## How the Program Works

The program follows this process:

1. Print the ASCII banner.
2. Read command-line arguments.
3. Check that the requested folder exists and is a directory.
4. Load hashes from the previous run, if available.
5. List the files in the folder.
6. Calculate and print the hash of each file.
7. Compare each current hash with the saved hash.
8. Save the current hashes for the next run.

## Important Imports

### `argparse`

`argparse` creates the command-line interface. It allows the user to provide a folder and choose a hashing algorithm.

Example:

```text
python hash_files.py test_folder --algorithm sha1
```

### `hashlib`

`hashlib` provides Python's cryptographic hash functions, including SHA-256 and SHA-1.

### `json`

`json` reads and writes the `.hash_snapshot.json` file in a human-readable format.

### `pathlib.Path`

`Path` provides safer, more readable handling of file and folder paths. It also works across Windows and other platforms.

## Constant Values

```python
CHUNK_SIZE = 4096
```

This means that files are read in pieces of 4096 bytes. Chunking prevents the program from loading a very large file completely into memory.

```python
SNAPSHOT_FILE = Path(__file__).with_name(".hash_snapshot.json")
```

This creates the snapshot path beside `hash_files.py`, regardless of the terminal's current location.

## Banner

```python
from logo import BANNER
print(BANNER)
```

The `logo.py` file contains a constant named `BANNER`. Importing it separates presentation text from the main hashing logic. `print(BANNER)` displays the project title and author information when the script starts.

## `hash_file(path, algorithm="sha256")`

```python
def hash_file(path, algorithm="sha256"):
```

This function accepts a file path and an optional algorithm name. SHA-256 is the default.

```python
hasher = hashlib.new(algorithm)
```

This creates a hash object for the requested algorithm.

```python
with open(path, "rb") as file:
```

The file is opened in binary read mode. Binary mode works for both text files and images, executables, archives, and other file types.

```python
while chunk := file.read(CHUNK_SIZE):
    hasher.update(chunk)
```

This loop reads up to 4096 bytes at a time. `while` repeats until `read()` returns an empty result at the end of the file. Every chunk is added to the hash calculation.

```python
return hasher.hexdigest()
```

This converts the binary hash into a lowercase hexadecimal string that is suitable for display and comparison.

## `load_snapshot()`

This function attempts to open `.hash_snapshot.json` and load its JSON data.

It handles these situations:

- `FileNotFoundError`: No snapshot exists yet, which is normal on the first run.
- `OSError`: The snapshot cannot be opened or read.
- `JSONDecodeError`: The snapshot exists but contains invalid JSON.

It returns `None` when it cannot provide usable snapshot data.

## `save_snapshot(snapshot)`

This function writes the latest algorithm name and file hashes to `.hash_snapshot.json`.

The `indent=2` option makes the JSON file easier to read. If saving fails, a warning is printed instead of stopping the whole program.

## `main()`

`main()` controls the entire application.

### Command-line arguments

```python
parser = argparse.ArgumentParser(description="Hash files in a folder.")
```

This creates an argument parser.

```python
parser.add_argument("folder", nargs="?", default="test_folder")
```

This defines an optional positional folder argument. If no folder is supplied, it uses `test_folder`.

```python
parser.add_argument("-a", "--algorithm", choices=("sha256", "sha1"), default="sha256")
```

This defines `-a` and `--algorithm`. Only `sha256` and `sha1` are accepted. SHA-256 is the default.

### Folder validation

The program checks whether the supplied folder exists and is actually a directory:

- If it does not exist, the program prints an error.
- If the path is a file, the program prints an error.
- Valid folders continue to be scanned.

### Loading the previous state

The script loads the previous snapshot and extracts the saved hashes only when the snapshot used the same algorithm. This prevents SHA-256 hashes from being incorrectly compared with SHA-1 hashes.

### Collecting files

```python
files = sorted(path for path in folder.iterdir() if path.is_file())
```

This gets only the files directly inside the selected folder, sorts them by path, and excludes subfolders.

### Hashing and error handling

For every file, the program calls `hash_file()` inside a `try` block.

- `FileNotFoundError` displays `MISSING`.
- `PermissionError` displays `UNREADABLE`.
- General `OSError` also displays `UNREADABLE` with the error details.

The loop then continues without crashing, allowing the remaining files to be processed.

### Change status

After hashing a file, the program uses the snapshot to assign a status:

- `NEW`: No earlier hash exists for the file.
- `UNCHANGED`: The previous hash equals the current hash.
- `CHANGED`: The previous hash differs from the current hash.

The result is displayed in a fixed-width format:

```text
  UNCHANGED bravo.txt: 98ebec86...
```

## Snapshot behavior

The snapshot serves as a baseline. On the first run, all files appear as `NEW`. A second run with unchanged files shows `UNCHANGED`. After one character changes in a file, that file appears as `CHANGED`.

The `.hash_snapshot.json` file is outside `test_folder`, so it is not accidentally included in the files being scanned or in the baseline itself.

## Demonstrating the Avalanche Effect

1. Run:

   ```powershell
   python hash_files.py
   ```

2. Change one character in `test_folder/bravo.txt`.

3. Run the script again.

4. Notice that `bravo.txt` is marked `CHANGED` and that its new hash is completely different.

Cryptographic hash functions are designed so that even a small input change affects many bits of the result. This produces a completely different displayed hash rather than a small, predictable difference.

## Running Twice on Unchanged Files

Running the script twice without editing files gives the same SHA-256 values. This demonstrates determinism:

```text
same input + same algorithm = same hash
```

Hashing does not depend on the file's name or creation date. It depends on the file's bytes.

## SHA-256 and SHA-1

The stretch feature allows users to choose SHA-1:

```powershell
python hash_files.py --algorithm sha1
```

SHA-256 is preferred because:

- It produces a 256-bit hash.
- SHA-1 produces only a 160-bit hash.
- SHA-1 has known practical collision weaknesses.
- SHA-256 is stronger and is better suited to modern integrity and security applications.

SHA-1 is useful for the demonstration and compatibility comparisons but should not be used for security-sensitive verification.

## Independent Verification

The hash can be checked separately on Windows using:

```powershell
certutil -hashfile test_folder\bravo.txt SHA256
```

On Linux or macOS:

```bash
sha256sum test_folder/bravo.txt
```

Matching output confirms that the Python implementation calculates the same hash as the operating system utility.

## Main Features

- Chunk-based binary file reading.
- SHA-256 hashing with SHA-1 demonstration support.
- Scans multiple files in one folder.
- Detects new, unchanged, and changed files.
- Saves a previous hash snapshot.
- Handles missing, unreadable, and invalid folders.
- Supports custom folder paths.
- Includes a reusable `hash_file()` function.
- Separates the banner presentation from the main logic.
- Verifies file integrity locally without network access.

## Submission Presentation Summary

Use this short explanation during a presentation:

> My project uses Python and the `hashlib` library to calculate cryptographic hashes for files in a test folder. It opens every file in binary mode and processes it in 4096-byte chunks so even large files can be handled efficiently. SHA-256 is used by default, and I included SHA-1 as an optional comparison feature. The script saves the previous hashes in a JSON snapshot and reports whether each file is new, unchanged, or changed. For demonstration, changing one character in a text file produces a completely different SHA-256 hash. The program also validates the folder and handles missing or unreadable files without crashing.

## Suggested Presentation Questions and Answers

**Why use binary mode?**  
Because binary mode reads every file consistently and supports both text files and any other file type.

**Why read in chunks?**  
Chunking uses less memory than loading an entire file at once.

**Why is a hash useful for integrity?**  
It provides a small, repeatable representation of file contents that can reveal whether data changed.

**Can a hash prove who changed a file?**  
No. It detects that the bytes changed or differ from a baseline, but it does not identify the person or source of the change.

**Is hashing encryption?**  
No. Encryption is reversible when a key is available. A standard cryptographic hash is not designed to recover the original file contents.

**Why use SHA-256 instead of SHA-1?**  
SHA-256 has a stronger security margin and a longer digest, while SHA-1 has known collision weaknesses.

## Recursive File Baseline Feature

`filewatch.py` provides a second mode of integrity checking. It does not run continuously; instead, the user creates a baseline and later checks the same folder against it.

### Creating a baseline

```powershell
python filewatch.py baseline test_folder --baseline baseline.json
```

The `baseline` command calls `save_baseline()`. `save_baseline()` scans the folder recursively, records each relative path, and writes the folder location, hashing algorithm, and file metadata to `baseline.json`.

Each tracked file includes:

- `hash`: The SHA-256 or SHA-1 hexadecimal digest.
- `size`: The file size in bytes.
- `mtime_ns`: The nanosecond modification timestamp.
- `last_modified`: A UTC ISO-format timestamp for presentation and reporting.

The baseline file itself is excluded from the scan. This prevents it from being recorded or from appearing as an added file during later checks.

### Recursive scanning

`scan_folder()` converts the folder to an absolute path and uses `os.walk()` to visit every subfolder. It sorts directory and file names for deterministic output. Each file is hashed with `hash_file()`, then its path is converted to a platform-independent relative path such as `nested/one.txt`.

Unreadable or removed files are skipped while scanning rather than stopping the complete baseline operation.

### Checking a folder

```powershell
python filewatch.py check test_folder --baseline baseline.json
```

The `check` command loads the baseline and scans the current folder using the algorithm recorded in that baseline. `compare_snapshots()` separates the results into three sets:

- **Added files:** Paths present now but absent from the baseline.
- **Modified files:** Paths present in both snapshots whose hash differs.
- **Deleted files:** Paths present in the baseline but absent now.

`print_report()` displays the category, relative path, size, and last-modified time. Modified files show both the baseline and current metadata.

The comparison is content-based: a file is modified only when its hash differs. Size and timestamp values are recorded and reported, but they do not by themselves determine modification status.

### Running the Tests

Run the automated baseline tests from the project folder:

```powershell
pytest test_filewatch.py
```

The tests use temporary directories, so they do not modify or delete files from `test_folder`.

### Automated tests

`test_filewatch.py` verifies the recursive baseline implementation with temporary folders. It tests recursive discovery, baseline saving and loading, added files, modified files with before/after metadata, deleted files, and a combined add/modify/delete scenario.
