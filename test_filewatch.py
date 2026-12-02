import json
from pathlib import Path

from filewatch import check_folder, compare_snapshots, save_baseline, scan_folder


def test_scan_folder_is_recursive(tmp_path):
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "one.txt").write_text("hello", encoding="utf-8")

    files = scan_folder(tmp_path)

    assert set(files) == {"nested/one.txt"}
    assert files["nested/one.txt"]["size"] == 5
    assert len(files["nested/one.txt"]["hash"]) == 64


def test_save_and_load_baseline(tmp_path):
    (tmp_path / "alpha.txt").write_text("alpha", encoding="utf-8")
    baseline_file = tmp_path / "baseline.json"

    saved = save_baseline(tmp_path, baseline_file)

    assert baseline_file.exists()
    assert "baseline.json" not in saved["files"]
    loaded = json.loads(baseline_file.read_text(encoding="utf-8"))
    assert loaded == saved


def test_added_files_are_reported(tmp_path):
    baseline = {"files": {}}
    current = {
        "new.txt": {"hash": "abc", "size": 3, "mtime_ns": 1, "last_modified": "now"}
    }

    report = compare_snapshots(baseline, current)

    assert set(report["added"]) == {"new.txt"}
    assert report["modified"] == {}
    assert report["deleted"] == {}


def test_modified_files_include_before_and_after_details(tmp_path):
    old = {
        "hash": "old", "size": 3, "mtime_ns": 10,
        "last_modified": "2026-01-01T00:00:00+00:00",
    }
    new = {
        "hash": "new", "size": 7, "mtime_ns": 20,
        "last_modified": "2026-01-02T00:00:00+00:00",
    }

    report = compare_snapshots({"files": {"file.txt": old}}, {"file.txt": new})

    assert report["modified"]["file.txt"] == {"before": old, "after": new}


def test_deleted_files_are_reported(tmp_path):
    deleted = {
        "hash": "old", "size": 4, "mtime_ns": 10,
        "last_modified": "2026-01-01T00:00:00+00:00",
    }

    report = compare_snapshots({"files": {"gone.txt": deleted}}, {})

    assert report["deleted"] == {"gone.txt": deleted}


def test_check_detects_add_modify_and_delete(tmp_path):
    (tmp_path / "kept.txt").write_text("before", encoding="utf-8")
    (tmp_path / "deleted.txt").write_text("gone", encoding="utf-8")
    baseline_file = tmp_path / "baseline.json"
    save_baseline(tmp_path, baseline_file)

    (tmp_path / "kept.txt").write_text("after", encoding="utf-8")
    (tmp_path / "deleted.txt").unlink()
    (tmp_path / "added.txt").write_text("new", encoding="utf-8")

    report = check_folder(tmp_path, baseline_file)

    assert set(report["added"]) == {"added.txt"}
    assert set(report["modified"]) == {"kept.txt"}
    assert set(report["deleted"]) == {"deleted.txt"}
