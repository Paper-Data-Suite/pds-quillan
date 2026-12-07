"""Issue #424 D: Notes at assignment and selected-student summary boundaries."""

from __future__ import annotations

from io import StringIO
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
from pds_core.notes_storage import list_notes
from pds_core.workspace import ensure_workspace_root

from quillan import menu, notes_handoff, review_menu
from quillan.menu_navigation import QuitQuillan
from quillan.review_record_paths import review_record_path
from quillan.scan_recovery_assembly import assemble_persisted_scan_recovery
from quillan.submission_manifest_paths import submission_manifest_path
from tests.test_issue424_notes_hubs import _academic_snapshot, _inputs
from tests.test_menu_review_student_work import (
    ASSIGNMENT_ID,
    CLASS_ID,
    SECOND_STUDENT_ID,
    STUDENT_ID,
    _write_workspace,
)
from tests.test_scan_recovery_assembly_issue419 import _setup
from tests.test_scan_recovery_dispatch_issue419 import _registry


def _enable(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(root))
    monkeypatch.setattr(notes_handoff, "interactive_notes_session", lambda: True)
    monkeypatch.setattr(review_menu, "interactive_notes_session", lambda: True)
    monkeypatch.setattr(menu, "clear_screen", lambda: None)


def _ready_workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = ensure_workspace_root(tmp_path / "workspace")
    _write_workspace(root)
    _enable(root, monkeypatch)
    return root


@pytest.mark.parametrize(("student", "expected"), [
    (STUDENT_ID, "O. Open Evidence"),
    (SECOND_STUDENT_ID, "No digital submission evidence has been found"),
])
def test_selected_summary_real_notes_preserves_student_and_academic_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], student: str, expected: str,
) -> None:
    root = _ready_workspace(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, (":notes", "b"), "1\n2\nSynthetic task.\n:save\nb\n")
    assert review_menu._launch_selected_student_review(
        root, CLASS_ID, ASSIGNMENT_ID, student
    ) == 0
    output = capsys.readouterr().out
    assert output.count(expected) == 2
    assert output.count(":notes. Notes & Tasks") == 2
    assert "Notes changes saved." in output
    assert len(list_notes(root)) == 1
    assert list_notes(root)[0].context is None
    assert _academic_snapshot(root) == before


@pytest.mark.parametrize("shortcut", ["n", "w"])
def test_navigation_after_notes_uses_fresh_selected_student(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], shortcut: str,
) -> None:
    root = _ready_workspace(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, (":notes", shortcut, "b"), "b\n")
    assert review_menu._launch_selected_student_review(
        root, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID
    ) == 0
    output = capsys.readouterr().out
    assert output.count("Position: 1 of 2") == 2
    assert "Position: 2 of 2" in output
    assert _academic_snapshot(root) == before


def test_assignment_dashboard_returns_and_redraws_without_academic_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _ready_workspace(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, (":notes", "b"), "1\n1\nSynthetic idea.\n:save\nb\n")
    assert review_menu._launch_assignment_review_actions(
        root, CLASS_ID, ASSIGNMENT_ID
    ) == 0
    output = capsys.readouterr().out
    assert output.count("1. Select student/submission") == 2
    assert "Notes changes saved." in output
    assert len(list_notes(root)) == 1
    assert _academic_snapshot(root) == before


@pytest.mark.parametrize("assemble_during_notes", [False, True])
def test_unassembled_state_and_fresh_assembly_after_notes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], assemble_during_notes: bool,
) -> None:
    root, _, locator, _, persisted = _setup(tmp_path)
    ensure_workspace_root(root)
    class_id, assignment_id, student_id = locator.class_id, locator.work_id, "00107"
    roster = root / "classes" / class_id / "roster.csv"
    roster.write_text(
        "class_id,student_id,last_name,first_name,period\n"
        f"{class_id},{student_id},Synthetic,Student,3\n", encoding="utf-8",
    )
    _enable(root, monkeypatch)
    before = _academic_snapshot(root)
    choices = iter((":notes", "b"))
    monkeypatch.setattr("builtins.input", lambda prompt="": next(choices))
    stream = StringIO("b\n")

    def read_line() -> str:
        if assemble_during_notes:
            assemble_persisted_scan_recovery(root, persisted, registry=_registry())
        return stream.readline()

    monkeypatch.setattr(sys, "stdin", SimpleNamespace(readline=read_line))
    assert review_menu._launch_selected_student_review(
        root, class_id, assignment_id, student_id
    ) == 0
    output = capsys.readouterr().out
    expected = "submission record has not been assembled yet."
    if assemble_during_notes:
        assert output.count(expected) == 1
        assert "O. Open Evidence" in output
        assert submission_manifest_path(root, class_id, assignment_id, student_id).is_file()
    else:
        assert output.count(expected) == 2
        assert _academic_snapshot(root) == before
    assert "No Notes changes reported." in output


def test_removed_student_does_not_resume_old_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _ready_workspace(tmp_path, monkeypatch)
    roster = root / "classes" / CLASS_ID / "roster.csv"
    choices = iter((":notes", ""))
    monkeypatch.setattr("builtins.input", lambda prompt="": next(choices))

    def read_line() -> str:
        rows = roster.read_text(encoding="utf-8").splitlines()
        roster.write_text(
            "\n".join(row for row in rows if STUDENT_ID not in row) + "\n",
            encoding="utf-8",
        )
        return "b\n"

    monkeypatch.setattr(sys, "stdin", SimpleNamespace(readline=read_line))
    assert review_menu._launch_selected_student_review(
        root, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID
    ) == 0
    output = capsys.readouterr().out
    assert "selected student is no longer in the active roster" in output
    assert output.count("O. Open Evidence") == 1
    assert not list_notes(root)


@pytest.mark.parametrize("change", ["workspace", "assignment", "class"])
def test_invalid_scope_unwinds_before_redrawing_old_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str,
) -> None:
    root = _ready_workspace(tmp_path, monkeypatch)
    alternate = ensure_workspace_root(tmp_path / "alternate")
    choices = iter((":notes",))
    monkeypatch.setattr("builtins.input", lambda prompt="": next(choices))

    def read_line() -> str:
        if change == "workspace":
            monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(alternate))
        elif change == "assignment":
            path = root / "classes" / CLASS_ID / "modules" / "quillan" / "work"
            (path / ASSIGNMENT_ID / "assignment.json").unlink()
        else:
            (root / "classes" / CLASS_ID / "roster.csv").unlink()
        return "b\n"

    monkeypatch.setattr(sys, "stdin", SimpleNamespace(readline=read_line))
    with pytest.raises(notes_handoff.ScopedNotesMainMenu) as error:
        review_menu._launch_selected_student_review(
            root, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID
        )
    assert error.value.clear_selection
    assert "No Notes changes reported." in error.value.notice
    assert "Select the review context again." in error.value.notice
    assert not list_notes(root)
    assert not list_notes(alternate)


def test_scoped_main_and_quit_preserve_navigation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _ready_workspace(tmp_path, monkeypatch)
    _inputs(monkeypatch, (":notes",), "m\n")
    with pytest.raises(notes_handoff.ScopedNotesMainMenu) as error:
        review_menu._launch_assignment_review_actions(root, CLASS_ID, ASSIGNMENT_ID)
    assert not error.value.clear_selection
    assert "No Notes changes reported." in error.value.notice
    _inputs(monkeypatch, (":notes",), "q\n")
    with pytest.raises(QuitQuillan):
        review_menu._launch_selected_student_review(
            root, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID
        )
    assert "No Notes changes reported." in capsys.readouterr().out


def test_private_review_note_keeps_literal_notes_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _ready_workspace(tmp_path, monkeypatch)
    _inputs(monkeypatch, ("a", "7", ":notes", "", "b"), "")
    assert review_menu._launch_selected_student_review(
        root, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID
    ) == 0
    path = review_record_path(root, CLASS_ID, ASSIGNMENT_ID, STUDENT_ID)
    assert ":notes" in path.read_text(encoding="utf-8")
    assert not list_notes(root)
