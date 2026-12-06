"""Issue #424 C: real Home and review hub Notes menu integration."""

from __future__ import annotations

from io import StringIO
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
from pds_core.notes_storage import list_notes
from pds_core.workspace import ensure_workspace_root

from quillan import menu, notes_handoff, review_menu
from quillan.menu_context import MenuSessionContext
from quillan.menu_navigation import QuitQuillan, ReturnToMainMenu
from tests.test_menu_context_issue382 import (
    ASSIGNMENT_ID,
    CLASS_ID,
    _write_assignment,
    _write_class,
)


def _no_op() -> int:
    return 0


def _set_no_op(path: str) -> int:
    return 0


def _home(context: MenuSessionContext) -> int:
    return menu.launch_menu(_no_op, _set_no_op, _no_op, _no_op, context)


def _fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, MenuSessionContext]:
    root = ensure_workspace_root(tmp_path / "workspace")
    _write_class(root, CLASS_ID)
    _write_assignment(root, CLASS_ID, ASSIGNMENT_ID, "Synthetic assignment")
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(root))
    monkeypatch.setattr(notes_handoff, "interactive_notes_session", lambda: True)
    monkeypatch.setattr(menu, "interactive_notes_session", lambda: True)
    monkeypatch.setattr(review_menu, "interactive_notes_session", lambda: True)
    monkeypatch.setattr(menu, "clear_screen", lambda: None)
    return root, MenuSessionContext(root, CLASS_ID, ASSIGNMENT_ID)


def _academic_snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and not path.is_relative_to(root / ".pds" / "notes")
    }


def _inputs(monkeypatch: pytest.MonkeyPatch, choices: tuple[str, ...], notes: str) -> None:
    responses = iter(choices)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    monkeypatch.setattr(sys, "stdin", StringIO(notes))


@pytest.mark.parametrize(("choice", "category", "category_choice"), [
    ("6", "idea", "1"),
    (" :NoTeS ", "task", "2"),
])
def test_home_real_capture_then_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], choice: str,
    category: str, category_choice: str,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(
        monkeypatch, (choice, "q"),
        f"1\n{category_choice}\nSynthetic note.\n\n:notes\n:save\nb\n",
    )
    assert _home(context) == 0
    records = list_notes(root)
    assert len(records) == 1
    assert records[0].category == category
    assert records[0].context is None
    assert records[0].text == "Synthetic note.\n\n:notes"
    assert context.class_id == CLASS_ID
    assert context.assignment_id == ASSIGNMENT_ID
    assert _academic_snapshot(root) == before
    output = capsys.readouterr().out
    assert "6. Notes & Tasks (:notes)" in output
    assert "Notes changes saved." in output


def test_review_hub_real_capture_and_resume_workflow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    calls: list[tuple[str | None, str | None]] = []

    def select(current: MenuSessionContext) -> int:
        calls.append((current.class_id, current.assignment_id))
        return 0

    monkeypatch.setattr(review_menu, "_run_review_selection_workflow", select)
    _inputs(monkeypatch, (":notes", "1", "", "b"), "1\n3\nSynthetic reflection.\n:save\nb\n")
    assert review_menu.launch_review_student_work_menu(context) == 0
    assert calls == [(CLASS_ID, ASSIGNMENT_ID)]
    assert len(list_notes(root)) == 1
    assert list_notes(root)[0].category == "reflection"
    assert _academic_snapshot(root) == before
    assert "Notes changes saved." in capsys.readouterr().out


@pytest.mark.parametrize(("exit_key", "exception"), [
    ("m", ReturnToMainMenu), ("q", QuitQuillan),
])
def test_review_hub_maps_core_exit_to_existing_unwind(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], exit_key: str,
    exception: type[Exception],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, (":notes",), exit_key + "\n")
    with pytest.raises(exception):
        review_menu.launch_review_student_work_menu(context)
    assert _academic_snapshot(root) == before
    if exit_key == "m":
        assert context.notes_notice is not None
        assert "No Notes changes reported." in context.notes_notice
    else:
        assert "No Notes changes reported." in capsys.readouterr().out


def test_home_main_and_cancel_redraw_without_extra_prompt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, ("6", ":notes", "q"), "m\n")
    assert _home(context) == 0
    output = capsys.readouterr().out
    assert "Return to the calling main menu." in output
    assert "Cancelled. No changes were made." in output
    assert _academic_snapshot(root) == before
    assert not list_notes(root)


@pytest.mark.parametrize("change", ["workspace", "class", "assignment", "invalid_roster"])
def test_hub_revalidates_after_core_return(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], change: str,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    alternate = ensure_workspace_root(tmp_path / "alternate")
    assignment = root / "classes" / CLASS_ID / "modules" / "quillan" / "work" / ASSIGNMENT_ID / "assignment.json"
    roster = root / "classes" / CLASS_ID / "roster.csv"
    choices = iter((":notes", "b"))
    monkeypatch.setattr("builtins.input", lambda prompt="": next(choices))

    stream = StringIO("b\n")

    def changed_readline() -> str:
        if change == "workspace":
            monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(alternate))
        elif change == "class":
            roster.unlink()
        elif change == "invalid_roster":
            roster.write_text("not a roster", encoding="utf-8")
        else:
            assignment.unlink()
        return stream.readline()

    # The production boundary consumes only stdin.readline. Composition
    # preserves its newline/EOF semantics without inheriting _IOBase's
    # conflicting text/binary stub signatures.
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(readline=changed_readline))
    assert review_menu.launch_review_student_work_menu(context) == 0
    assert context.assignment_id is None
    if change == "assignment":
        assert context.class_id == CLASS_ID
    else:
        assert context.class_id is None
    if change == "workspace":
        assert context.workspace_root == alternate
    assert not list_notes(root)
    assert "No Notes changes reported." in capsys.readouterr().out


def test_noninteractive_home_does_not_advertise_or_invoke_notes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(notes_handoff, "interactive_notes_session", lambda: False)
    monkeypatch.setattr(menu, "interactive_notes_session", lambda: False)
    _inputs(monkeypatch, (":notes", "", "6", "", "q"), "")
    assert _home(context) == 0
    output = capsys.readouterr().out
    assert "6. Notes & Tasks" not in output
    assert output.count("Invalid selection.") == 2
    assert not list_notes(root)


def test_workspace_changed_before_invocation_requires_reopening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    alternate = ensure_workspace_root(tmp_path / "alternate")
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(alternate))

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("Changed workspace must not open Notes")

    monkeypatch.setattr(notes_handoff, "visit_notes", unexpected)
    _inputs(monkeypatch, (":notes", "b"), "")
    assert review_menu.launch_review_student_work_menu(context) == 0
    assert context.workspace_root == alternate
    assert context.class_id is None
    assert context.assignment_id is None
    assert not list_notes(root)
    assert not list_notes(alternate)
    assert "resolved workspace changed" in capsys.readouterr().out
