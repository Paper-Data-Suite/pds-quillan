"""Issue #425 D2: real Home-to-Core classroom composition."""

from __future__ import annotations

from io import StringIO
from pathlib import Path
import sys

import pytest
from pds_core.classes import load_class_roster
from pds_core.standards import load_workspace_standards_library

from quillan import menu
from quillan.menu_context import MenuSessionContext
from tests.test_issue425_classroom_handoff import CLASS, ASSIGNMENT, _fixture, _snapshot


def _zero() -> int:
    return 0


def _set_zero(_path: str) -> int:
    return 0


def _run_home(
    context: MenuSessionContext,
    monkeypatch: pytest.MonkeyPatch,
    home_choices: tuple[str, ...],
    classroom_choices: str,
    *,
    interactive: bool = True,
) -> None:
    choices = iter(home_choices)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(choices))
    monkeypatch.setattr(sys, "stdin", StringIO(classroom_choices))
    monkeypatch.setattr(menu, "_interactive_terminal", lambda: interactive)
    monkeypatch.setattr(menu, "clear_screen", lambda: None)
    assert menu.launch_menu(_zero, _set_zero, _zero, _zero, context) == 0


@pytest.mark.parametrize("key", ["b", "m", "q", ""])
def test_home_classroom_navigation_and_notice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], key: str,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)
    _run_home(context, monkeypatch, ("3",) if key == "q" else ("3", "q"),
              key + "\n" if key else "")
    out = capsys.readouterr().out
    assert "3. Workspace & Classroom Management" in out
    assert "PDS Core\nWorkspace & Classroom Management" in out
    assert "3. Roster Management" not in out
    assert "4. Workspace Settings" not in out
    assert out.count("No classroom changes reported.") == 1
    assert out.count("Teacher Home") == (1 if key == "q" else 2)
    assert "Goodbye." in out
    assert context.class_id == CLASS and context.assignment_id == ASSIGNMENT
    assert _snapshot(root) == before


def test_home_actual_roster_change_returns_with_fresh_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)
    _run_home(context, monkeypatch, ("3", "q"), "2\n1\n2\nR\nC\n")
    out = capsys.readouterr().out
    assert "PREVIEW ONLY" in out
    assert "Classroom changes saved." in out
    assert "select class and assignment again" in out
    assert context.class_id is None and context.assignment_id is None
    assert [student.student_id for student in load_class_roster(root, CLASS).students] == ["0007"]
    assert {k: v for k, v in _snapshot(root).items() if "/modules/quillan/" in k} == {
        k: v for k, v in before.items() if "/modules/quillan/" in k
    }


def test_home_actual_standards_membership_change_preserves_producer_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    original = load_workspace_standards_library(root)
    profile = original.profiles[0]
    removed = profile.standards[0]
    before = _snapshot(root)
    _run_home(context, monkeypatch, ("3", "q"),
              f"3\n3\n2\n{profile.profile_id}\n{removed}\nC\n")
    out = capsys.readouterr().out
    assert "Profile membership committed." in out
    assert "Classroom changes saved." in out
    assert context.class_id is None and context.assignment_id is None
    saved = load_workspace_standards_library(root)
    assert saved.standards == original.standards
    assert saved.profiles[0].standards == profile.standards[1:]
    assert {k: v for k, v in _snapshot(root).items() if "/modules/quillan/" in k} == {
        k: v for k, v in before.items() if "/modules/quillan/" in k
    }


def test_home_noninteractive_and_retired_shortcut_do_not_open_classroom(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)
    _run_home(context, monkeypatch, ("4", "3", "q"), "", interactive=False)
    out = capsys.readouterr().out
    assert "Workspace Settings moved to option 3" in out
    assert "requires an interactive session" in out
    assert "PDS Core\nWorkspace & Classroom Management" not in out
    assert "Goodbye." in out
    assert _snapshot(root) == before
