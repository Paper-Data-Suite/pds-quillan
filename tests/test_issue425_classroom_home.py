"""Issue #425 D2: real Home-to-Core classroom composition."""

from __future__ import annotations

from io import StringIO
from pathlib import Path
import sys

import pytest
from pds_core.classes import load_class_roster
from pds_core.classroom_discovery import inspect_classroom_overview
from pds_core.standards import load_workspace_standards_library

from quillan import menu
from quillan.menu_context import MenuSessionContext
from tests.test_issue425_classroom_handoff import CLASS, ASSIGNMENT, YEAR, _fixture, _snapshot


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


def _producer_bytes(root: Path) -> dict[str, bytes]:
    return {path: data for path, data in _snapshot(root).items()
            if "/modules/quillan/" in path}


def test_home_create_class_and_import_first_roster(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    work_before = _producer_bytes(root)
    original_roster = load_class_roster(root, CLASS)
    new_class = "zz_synthetic_class"
    _run_home(
        context, monkeypatch, ("3", "q"),
        f"6\n{new_class}\n2026-09-08T08:00:00-04:00\nC\n",
    )
    output = capsys.readouterr().out
    assert "Class creation committed." in output
    assert "Classroom changes saved." in output
    assert context.class_id is None and context.assignment_id is None
    created = next(row for row in inspect_classroom_overview(root).classes
                   if row.class_id == new_class)
    assert created.metadata_present and not created.roster_present
    assert created.school_year == YEAR
    assert _producer_bytes(root) == work_before
    candidate = tmp_path / "candidate.csv"
    candidate.write_text(
        "class_id,student_id,last_name,first_name,period,preferred_name\n"
        f"{new_class},0025,Stone,Robin,2,Rob\n", encoding="utf-8",
    )
    source_before = candidate.read_bytes()
    _run_home(context, monkeypatch, ("3", "q"), f"2\n2\nI\n{candidate}\nC\n")
    output = capsys.readouterr().out
    assert "Roster import committed." in output
    assert "Classroom changes saved." in output
    assert "PREVIEW ONLY" in output
    saved = load_class_roster(root, new_class)
    assert len(saved.students) == 1
    assert saved.students[0].student_id == "0025"
    assert saved.students[0].extra_fields["preferred_name"] == "Rob"
    assert candidate.read_bytes() == source_before
    assert load_class_roster(root, CLASS) == original_roster
    assert _producer_bytes(root) == work_before


@pytest.mark.parametrize("confirm", [True, False])
def test_home_reviewed_roster_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], confirm: bool,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    work_before = _producer_bytes(root)
    before = _snapshot(root)
    original = load_class_roster(root, CLASS)
    candidate = tmp_path / "replacement.csv"
    candidate.write_text(
        "class_id,student_id,last_name,first_name,period\n"
        f"{CLASS},0007,Synthetic,Ari,3\n"
        f"{CLASS},0011,Synthetic,Ari,4\n", encoding="utf-8",
    )
    source_before = candidate.read_bytes()
    # Seven overview/order lines and two change lines => two preview pages.
    # M on the final review page returns without committing.
    last = "C" if confirm else "M"
    _run_home(context, monkeypatch, ("3", "q"), f"2\n1\nI\n{candidate}\nN\n{last}\n")
    output = capsys.readouterr().out
    assert "PREVIEW ONLY" in output and "page 2/2" in output
    assert candidate.read_bytes() == source_before
    if confirm:
        assert "Roster import committed." in output
        assert "Classroom changes saved." in output
        saved = load_class_roster(root, CLASS)
        assert saved.students[0] == original.students[0]
        assert saved.students[1].student_id == "0011"
        assert saved.students[1].period == "4"
        assert context.class_id is None and context.assignment_id is None
    else:
        assert "No classroom changes reported." in output
        assert context.class_id == CLASS and context.assignment_id == ASSIGNMENT
        assert _snapshot(root) == before
    assert _producer_bytes(root) == work_before


def test_home_add_enrollment_preserves_existing_rows_and_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    work_before = _producer_bytes(root)
    original = load_class_roster(root, CLASS)
    _run_home(
        context, monkeypatch, ("3", "q"),
        "2\n1\nA\n0025\nRobin\nStone\n3\nDONE\nC\n",
    )
    output = capsys.readouterr().out
    assert "Enrollment change committed." in output
    assert "Classroom changes saved." in output
    assert "PREVIEW ONLY" in output
    saved = load_class_roster(root, CLASS)
    assert saved.columns == original.columns
    assert saved.students[:2] == original.students
    assert saved.students[2].student_id == "0025"
    assert context.class_id is None and context.assignment_id is None
    assert _producer_bytes(root) == work_before


def test_home_edit_enrollment_targets_exact_duplicate_name_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    work_before = _producer_bytes(root)
    original = load_class_roster(root, CLASS)
    _run_home(
        context, monkeypatch, ("3", "q"),
        "2\n1\n2\nE\nperiod\n4\nDONE\nC\n",
    )
    output = capsys.readouterr().out
    assert "Enrollment change committed." in output
    assert "Classroom changes saved." in output
    assert "Ari Synthetic (ID: 0007)" in output
    assert "Ari Synthetic (ID: 0011)" in output
    saved = load_class_roster(root, CLASS)
    assert saved.students[0] == original.students[0]
    assert saved.students[1].student_id == "0011"
    assert saved.students[1].period == "4"
    assert context.class_id is None and context.assignment_id is None
    assert _producer_bytes(root) == work_before
