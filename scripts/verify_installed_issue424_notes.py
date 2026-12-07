"""Isolated installed Quillan/Core Notes interoperability; synthetic data only."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import importlib
import importlib.metadata as metadata
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any
from unittest.mock import patch

from pds_core.classes import write_class_roster
from pds_core.rosters import create_roster
from pds_core.workspace import ensure_workspace_root

from quillan import menu, notes_handoff, review_menu, scan_recovery_menu
from quillan.menu_context import MenuSessionContext
from quillan.submission_manifest_paths import submission_manifest_path, write_submission_manifest

CLASS_ID = "issue424_synthetic_class"
ASSIGNMENT_ID = "issue424_synthetic_assignment"
STUDENT_IDS = ("00001", "00002")
TIMESTAMP = "2026-09-23T12:00:00+00:00"


def _assignment() -> dict[str, Any]:
    return {
        "schema_version": "2",
        "module": "quillan",
        "record_type": "assignment",
        "assignment_id": ASSIGNMENT_ID,
        "title": "Issue 424 Installed Review",
        "class_ids": [CLASS_ID],
        "writing_type": "argument",
        "student_prompt": "Synthetic installed acceptance.",
        "standards_profile_id": "synthetic_profile",
        "focus_standard_ids": ["synthetic:W.1"],
        "review_unit": {
            "type": "paragraph",
            "singular_label": "paragraph",
            "plural_label": "paragraphs",
        },
        "rating_scale": {
            "scale_id": "synthetic_scale",
            "levels": [
                {
                    "value": 1,
                    "label": "Developing",
                    "description": "Synthetic level.",
                }
            ],
        },
        "basic_requirements": {"paragraphs_min": 1},
        "minimum_requirement_policy": {
            "allow_return_without_full_review": True,
        },
        "created_at": TIMESTAMP,
        "updated_at": TIMESTAMP,
        "module_details": {},
    }


def _manifest(student_id: str) -> dict[str, Any]:
    return {
        "schema_version": "1",
        "module": "quillan",
        "record_type": "submission_manifest",
        "class_id": CLASS_ID,
        "assignment_id": ASSIGNMENT_ID,
        "student_id": student_id,
        "expected_pages": 1,
        "submission_state": "unreviewed",
        "pages": [],
        "created_at": TIMESTAMP,
        "updated_at": TIMESTAMP,
        "module_details": {},
    }


def prepare(workspace: Path) -> None:
    if workspace.exists() and any(workspace.iterdir()):
        raise AssertionError("Synthetic workspace must be empty")
    ensure_workspace_root(workspace)
    students = tuple(
        {"student_id": student, "last_name": "Synthetic", "first_name": student, "period": "3"}
        for student in STUDENT_IDS
    )
    write_class_roster(workspace, create_roster(CLASS_ID, students))
    assignment = workspace / "classes" / CLASS_ID / "modules" / "quillan" / "work" / ASSIGNMENT_ID / "assignment.json"
    assignment.parent.mkdir(parents=True, exist_ok=True)
    assignment.write_text(json.dumps(_assignment()), encoding="utf-8")
    write_submission_manifest(
        submission_manifest_path(workspace, CLASS_ID, ASSIGNMENT_ID, STUDENT_IDS[0]),
        _manifest(STUDENT_IDS[0]),
    )


def snapshot(root: Path, *, include_notes: bool = False) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*") if p.is_file()
        and (include_notes or not p.is_relative_to(root / ".pds" / "notes" / "v1"))
    }


def _zero() -> int:
    return 0


def _set_zero(path: str) -> int:
    return 0


def run_menu(root: Path, screen: str, choices: tuple[str, ...], notes: str) -> str:
    """Exercise actual installed menu loops with explicit synthetic terminal I/O."""
    output = StringIO()
    context = MenuSessionContext(root, CLASS_ID, ASSIGNMENT_ID)
    with (
        patch.dict(os.environ, {"PDS_WORKSPACE_ROOT": str(root)}),
        patch("builtins.input", side_effect=choices),
        patch("sys.stdin", StringIO(notes)),
        patch.object(menu, "clear_screen", return_value=None),
        patch.object(notes_handoff, "interactive_notes_session", return_value=True),
        patch.object(menu, "interactive_notes_session", return_value=True),
        patch.object(review_menu, "interactive_notes_session", return_value=True),
        patch.object(scan_recovery_menu, "interactive_notes_session", return_value=True),
        redirect_stdout(output),
    ):
        if screen == "home":
            result = menu.launch_menu(_zero, _set_zero, _zero, _zero, context)
        elif screen == "assignment":
            result = review_menu._launch_assignment_review_actions(root, CLASS_ID, ASSIGNMENT_ID)
        elif screen == "student":
            result = review_menu._launch_selected_student_review(
                root, CLASS_ID, ASSIGNMENT_ID, STUDENT_IDS[0]
            )
        elif screen == "recovery":
            result = scan_recovery_menu.launch_scan_recovery_menu(root)
        else:
            raise AssertionError("Unknown synthetic screen")
    if result != 0:
        raise AssertionError("Installed menu did not return normally")
    return output.getvalue()


def core_cli(root: Path, *args: str, expected: int = 0) -> dict[str, Any]:
    run = subprocess.run(
        [sys.executable, "-I", "-m", "pds_core.cli", "--workspace", str(root),
         "notes", *args, "--format", "json"],
        cwd=root.parent, input="", capture_output=True, encoding="utf-8",
        timeout=90, check=False,
    )
    if run.returncode != expected:
        raise AssertionError(f"Core CLI exit mismatch: expected {expected}, got {run.returncode}")
    if expected:
        assert "Traceback" not in run.stderr
        assert "Synthetic private" not in run.stderr
        assert "Synthetic private" not in run.stdout
        return {}
    result = json.loads(run.stdout)
    assert isinstance(result, dict)
    return dict(result)


def qualify(root: Path, alternate: Path) -> dict[str, bool]:
    prepare(root)
    ensure_workspace_root(alternate)
    before = snapshot(root)
    alternate_before = snapshot(alternate, include_notes=True)
    checks: dict[str, bool] = {}
    for screen, category, key, choices in (
        ("home", "idea", "1", ("6", "q")),
        ("assignment", "reflection", "3", (":notes", "6", "b")),
        ("student", "task", "2", (":notes", "n", "b")),
        ("recovery", "idea", "1", (":notes", "r", "b")),
    ):
        output = run_menu(root, screen, choices, f"1\n{key}\nSynthetic private {screen}\n:save\nb\n")
        assert "Notes changes saved." in output
        assert ":notes. Notes & Tasks" in output or screen == "home"
        row = core_cli(root, "search", f"Synthetic private {screen}")
        assert row["count"] == 1
        assert row["notes"][0]["category"] == category
        assert row["notes"][0]["context"] is None
        if screen == "student":
            assert "Position: 2 of 2" in output
        checks[f"{screen}_capture_return_cli_visibility"] = True
        assert snapshot(root) == before

    task = core_cli(root, "search", "Synthetic private student")["notes"][0]
    note_id = str(task["note_id"])
    assert task["revision"] == 1
    # Menu search, edit, task completion and archive. Only one matching task.
    output = run_menu(
        root, "home", (":notes", "q"),
        "4\nSynthetic private student\n1\n1\nSynthetic private edited\n:save\n2\n3\ny\nb\nb\nb\n",
    )
    assert "Notes changes saved." in output
    current = core_cli(root, "show", note_id)
    assert current["text"] == "Synthetic private edited"
    assert current["completed"] is True and current["archived"] is True
    assert current["revision"] == 4
    checks["menu_search_edit_complete_archive"] = True

    assert core_cli(root, "unarchive", note_id, "--expected-revision", "4")["revision"] == 5
    current = core_cli(root, "reopen", note_id, "--expected-revision", "5")
    assert current["revision"] == 6 and current["completed"] is False
    output = run_menu(root, "home", (":notes", "q"), "2\n1\nb\nb\nb\n")
    assert "Synthetic private edited" in output and "No Notes changes reported." in output
    checks["cli_reopen_unarchive_visible_in_menu"] = True

    source = root.parent / "synthetic-cli-reflection.txt"
    source.write_text("Synthetic private CLI reflection", encoding="utf-8")
    created = core_cli(root, "create", "--category", "reflection", "--text-file", str(source))
    output = run_menu(root, "home", (":notes", "q"), "4\nSynthetic private CLI reflection\n1\nb\nb\nb\n")
    assert "Synthetic private CLI reflection" in output
    assert core_cli(root, "list", "--include-archived")["count"] == 5
    checks["cli_capture_visible_in_quillan"] = True

    saved = snapshot(root, include_notes=True)
    core_cli(root, "edit", note_id, "--expected-revision", "1", "--text-file", str(source), expected=4)
    assert snapshot(root, include_notes=True) == saved
    checks["stale_revision_refused"] = True

    output = run_menu(root, "home", (":notes", "q"), "1\n1\nSynthetic private abandoned\n:cancel\nb\n")
    assert "No Notes changes reported." in output
    assert snapshot(root, include_notes=True) == saved
    checks["cancel_preserves_all_bytes"] = True

    notebook = root / ".pds" / "notes" / "v1"
    conflict = notebook / f"{note_id} (conflicted copy).json"
    conflict.write_bytes((notebook / f"{note_id}.json").read_bytes())
    conflicted = snapshot(root, include_notes=True)
    core_cli(root, "list", expected=5)
    output = run_menu(root, "home", (":notes", "q"), "")
    assert "Notes unavailable" in output and "Notes changes saved." not in output
    assert snapshot(root, include_notes=True) == conflicted
    conflict.unlink()
    checks["conflict_refused_and_preserved"] = True

    assert snapshot(root, include_notes=True) == saved
    assert snapshot(root) == before
    assert snapshot(alternate, include_notes=True) == alternate_before
    assert core_cli(alternate, "list")["count"] == 0
    assert len(tuple(notebook.glob("*.json"))) == 5
    assert created["note_id"] != note_id
    checks["canonical_storage_and_alternate_workspace_isolation"] = True
    checks["academic_bytes_unchanged"] = True
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--repository", required=True, type=Path)
    args = parser.parse_args()
    assert metadata.version("quillan") == "0.10.6"
    assert metadata.version("pds-core") == "0.6.7"
    for name in ("quillan", "quillan.notes_handoff", "quillan.review_menu",
                 "quillan.scan_recovery_menu", "pds_core", "pds_core.teacher_menus"):
        origin = Path(str(importlib.import_module(name).__file__)).resolve(strict=True)
        assert origin.is_relative_to(Path(sys.prefix).resolve())
        assert not origin.is_relative_to(args.repository.resolve())
    work = args.work.resolve()
    if work.exists() and any(work.iterdir()):
        raise AssertionError("Installed acceptance requires an empty dedicated directory")
    work.mkdir(parents=True, exist_ok=True)
    checks = qualify(work / "synthetic-workspace", work / "alternate-workspace")
    print(json.dumps({"status": "PASS", "core": "0.6.7", "quillan": "0.10.6",
                      "checks": checks}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
