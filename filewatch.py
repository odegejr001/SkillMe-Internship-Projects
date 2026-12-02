import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

CHUNK_SIZE = 4096


def hash_file(path, algorithm="sha256"):
    """Return a hexadecimal hash for a file."""
    hasher = hashlib.new(algorithm)
    with open(path, "rb") as file:
        while chunk := file.read(CHUNK_SIZE):
            hasher.update(chunk)
    return hasher.hexdigest()


def scan_folder(folder, algorithm="sha256", exclude=None):
    """Scan a folder recursively and return file metadata keyed by relative path."""
    root = Path(folder).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Folder not found: {folder}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    excluded = Path(exclude).resolve() if exclude else None
    files = {}

    for directory, directory_names, file_names in os.walk(root):
        directory_names.sort()
        file_names.sort()
        directory_path = Path(directory)

        for file_name in file_names:
            path = directory_path / file_name
            if excluded and path.resolve() == excluded:
                continue

            try:
                digest = hash_file(path, algorithm)
                stat = path.stat()
            except (FileNotFoundError, PermissionError, OSError):
                continue

            relative_path = path.relative_to(root).as_posix()
            mtime_ns = stat.st_mtime_ns
            files[relative_path] = {
                "hash": digest,
                "size": stat.st_size,
                "mtime_ns": mtime_ns,
                "last_modified": datetime.fromtimestamp(
                    mtime_ns / 1_000_000_000, tz=timezone.utc
                ).isoformat(),
            }

    return files


def save_baseline(folder, baseline_file="baseline.json", algorithm="sha256"):
    baseline_path = Path(baseline_file).resolve()
    snapshot = {
        "folder": str(Path(folder).resolve()),
        "algorithm": algorithm,
        "files": scan_folder(folder, algorithm, exclude=baseline_path),
    }

    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    with baseline_path.open("w", encoding="utf-8") as file:
        json.dump(snapshot, file, indent=2, sort_keys=True)
        file.write("\n")

    return snapshot


def load_baseline(baseline_file="baseline.json"):
    with Path(baseline_file).open("r", encoding="utf-8") as file:
        return json.load(file)


def compare_snapshots(baseline, current):
    """Compare baseline and current file dictionaries."""
    before_files = baseline.get("files", {})
    after_files = current

    before_paths = set(before_files)
    after_paths = set(after_files)

    added = {path: after_files[path] for path in sorted(after_paths - before_paths)}
    deleted = {path: before_files[path] for path in sorted(before_paths - after_paths)}
    modified = {}

    for path in sorted(before_paths & after_paths):
        before = before_files[path]
        after = after_files[path]
        if before.get("hash") != after.get("hash"):
            modified[path] = {"before": before, "after": after}

    return {"added": added, "modified": modified, "deleted": deleted}


def check_folder(folder, baseline_file="baseline.json", algorithm="sha256"):
    baseline = load_baseline(baseline_file)
    baseline_algorithm = baseline.get("algorithm", "sha256")
    current = scan_folder(folder, baseline_algorithm, exclude=Path(baseline_file).resolve())
    return compare_snapshots(baseline, current)


def print_report(report):
    for title, key in (
        ("Added files", "added"),
        ("Modified files", "modified"),
        ("Deleted files", "deleted"),
    ):
        print(f"{title}:")
        items = report[key]
        if not items:
            print("  (none)")
            continue

        for path, details in items.items():
            if key == "modified":
                before = details["before"]
                after = details["after"]
                print(f"  {path}")
                print(
                    f"    Before: size={before['size']}, "
                    f"last_modified={before['last_modified']}"
                )
                print(
                    f"    After:  size={after['size']}, "
                    f"last_modified={after['last_modified']}"
                )
            else:
                print(
                    f"  {path}: size={details['size']}, "
                    f"last_modified={details['last_modified']}"
                )


def main():
    parser = argparse.ArgumentParser(
        description="Create and check recursive file baselines."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    baseline_parser = subparsers.add_parser("baseline", help="Create a baseline snapshot")
    baseline_parser.add_argument("folder", nargs="?", default="test_folder")
    baseline_parser.add_argument("-b", "--baseline", default="baseline.json")
    baseline_parser.add_argument("-a", "--algorithm", choices=("sha256", "sha1"), default="sha256")

    check_parser = subparsers.add_parser("check", help="Check files against a baseline")
    check_parser.add_argument("folder", nargs="?", default="test_folder")
    check_parser.add_argument("-b", "--baseline", default="baseline.json")

    args = parser.parse_args()

    try:
        if args.command == "baseline":
            snapshot = save_baseline(args.folder, args.baseline, args.algorithm)
            print(f"Baseline saved to {Path(args.baseline).resolve()}")
            print(f"Tracked {len(snapshot['files'])} file(s) in {Path(args.folder).resolve()}")
        else:
            report = check_folder(args.folder, args.baseline)
            print_report(report)
    except (FileNotFoundError, NotADirectoryError, json.JSONDecodeError, OSError) as error:
        print(f"Error: {error}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
