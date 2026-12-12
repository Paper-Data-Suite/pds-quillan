"""Issue #424 E: Notes at safe scan-review inventory choices."""

from __future__ import annotations

from io import StringIO
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
from pds_core.notes_storage import list_notes
from pds_core.routing_models import ModuleRecordRef, RouteLocator
from pds_core.workspace import ensure_workspace_root

from quillan import menu, notes_handoff, scan_recovery_menu, scan_review_menu
from quillan.menu_navigation import QuitQuillan
from quillan.post_dispatch_review import create_post_dispatch_review_occurrence
from quillan.scan_recovery_completion import recover_scan_review_page
from tests.test_issue424_notes_hubs import _academic_snapshot
from tests.test_scan_recovery_dispatch_issue419 import _registry
from tests.test_scan_recovery_menu_issue419 import _inputs, _ready
from tests.test_scan_recovery_preflight_issue419 import FAILURE_ID


def _prepare(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, RouteLocator, ModuleRecordRef]:
    root, _, locator, target = _ready(tmp_path)
    ensure_workspace_root(root)
    roster = root / "classes" / locator.class_id / "roster.csv"
    roster.write_text(
        "class_id,student_id,last_name,first_name,period\n"
        f"{locator.class_id},00107,Synthetic,Student,3\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(root))
    monkeypatch.setattr(menu, "clear_screen", lambda: None)
    monkeypatch.setattr(notes_handoff, "interactive_notes_session", lambda: True)
    monkeypatch.setattr(scan_recovery_menu, "interactive_notes_session", lambda: True)
    monkeypatch.setattr(scan_review_menu, "interactive_notes_session", lambda: True)
    return root, locator, target


def _launch(screen: str, root: Path, locator: RouteLocator) -> int:
    if screen == "recovery":
        return scan_recovery_menu.launch_scan_recovery_menu(root)
    if screen == "scoped_recovery":
        return scan_recovery_menu.launch_scan_recovery_menu(
            root, locator.class_id, locator.work_id
        )
    if screen == "unscoped":
        return scan_recovery_menu.launch_scan_recovery_menu(root, unscoped_only=True)
    if screen == "core":
        return scan_review_menu._launch_core_review_menu(
            root, locator.class_id, locator.work_id
        )
    if screen == "combined":
        return scan_review_menu._launch_combined_review_menu(
            root, locator.class_id, locator.work_id
        )
    raise AssertionError("Unknown test screen")


@pytest.mark.parametrize("screen", [
    "recovery", "scoped_recovery", "unscoped", "core", "combined",
])
def test_real_notes_capture_and_return_without_academic_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], screen: str,
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, [":notes", "b"])
    monkeypatch.setattr(sys, "stdin", StringIO("1\n2\nSynthetic task.\n:save\nb\n"))
    assert _launch(screen, root, locator) == 0
    output = capsys.readouterr().out
    assert output.count(":notes. Notes & Tasks") == 2
    assert "Notes changes saved." in output
    records = list_notes(root)
    assert len(records) == 1
    assert records[0].category == "task"
    assert records[0].context is None
    assert _academic_snapshot(root) == before


@pytest.mark.parametrize(("screen", "empty_message"), [
    ("recovery", "Pages needing recovery: 0"),
    ("core", "There are no actionable scan review items"),
    ("combined", "There are no active scan problems"),
])
def test_external_recovery_while_notes_open_invalidates_old_numbered_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], screen: str, empty_message: str,
) -> None:
    root, locator, target = _prepare(tmp_path, monkeypatch)
    after_external: list[dict[str, bytes]] = []

    def external_recovery() -> str:
        recover_scan_review_page(
            root, FAILURE_ID, route_locator=locator, target=target, registry=_registry()
        )
        after_external.append(_academic_snapshot(root))
        return "b\n"

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("Previously displayed row must not remain actionable")

    monkeypatch.setattr(sys, "stdin", SimpleNamespace(readline=external_recovery))
    monkeypatch.setattr(scan_recovery_menu, "_attempt_recovery", unexpected)
    monkeypatch.setattr(scan_review_menu, "_handle_core_attention", unexpected)
    # Combined ignores an invalid number without a pause. The cached list
    # menus require their usual acknowledgement.
    choices = [":notes", "1", "b"] if screen == "combined" else [
        ":notes", "1", "", "b"
    ]
    _inputs(monkeypatch, choices)
    assert _launch(screen, root, locator) == 0
    output = capsys.readouterr().out
    assert "Choose registered route" in output
    assert empty_message in output
    assert len(after_external) == 1
    assert _academic_snapshot(root) == after_external[0]
    assert not list_notes(root)


def test_recovery_can_continue_after_notes_with_fresh_explicit_confirmation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)
    _inputs(monkeypatch, [":notes", "1", "1", "y", "y", "", "b"])
    monkeypatch.setattr(sys, "stdin", StringIO("1\n1\nSynthetic idea.\n:save\nb\n"))
    assert _launch("scoped_recovery", root, locator) == 0
    output = capsys.readouterr().out
    assert "Notes changes saved." in output
    assert "Verified page state: Recovered; ready for review" in output
    assert "Pages needing recovery: 0" in output
    assert len(list_notes(root)) == 1
    assert len(tuple(root.rglob("submission.json"))) == 1
    assert not (root / "scans" / "review" / "resolutions").exists()


@pytest.mark.parametrize(("screen", "change"), [
    ("recovery", "workspace"),
    ("core", "assignment"),
    ("combined", "roster"),
])
def test_scope_invalidation_unwinds_without_old_inventory_redraw(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, screen: str, change: str,
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)
    alternate = ensure_workspace_root(tmp_path / "alternate")
    _inputs(monkeypatch, [":notes"])

    def changed_readline() -> str:
        if change == "workspace":
            monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(alternate))
        elif change == "assignment":
            work = root / "classes" / locator.class_id / "modules" / "quillan" / "work"
            (work / locator.work_id / "assignment.json").unlink()
        else:
            (root / "classes" / locator.class_id / "roster.csv").unlink()
        return "b\n"

    monkeypatch.setattr(sys, "stdin", SimpleNamespace(readline=changed_readline))
    with pytest.raises(notes_handoff.ScopedNotesMainMenu) as result:
        _launch(screen, root, locator)
    assert result.value.clear_selection
    assert "No Notes changes reported." in result.value.notice
    assert not list_notes(root)
    assert not list_notes(alternate)


@pytest.mark.parametrize("screen", ["recovery", "core", "combined"])
def test_notes_main_and_quit_keep_global_navigation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], screen: str,
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, [":notes"])
    monkeypatch.setattr(sys, "stdin", StringIO("m\n"))
    with pytest.raises(notes_handoff.ScopedNotesMainMenu) as result:
        _launch(screen, root, locator)
    assert not result.value.clear_selection
    assert "No Notes changes reported." in result.value.notice
    _inputs(monkeypatch, [":notes"])
    monkeypatch.setattr(sys, "stdin", StringIO("q\n"))
    with pytest.raises(QuitQuillan):
        _launch(screen, root, locator)
    assert "No Notes changes reported." in capsys.readouterr().out
    assert _academic_snapshot(root) == before


@pytest.mark.parametrize("choices", [
    ["1", ":notes", "b"],
    ["1", "1", ":notes", "b"],
    ["1", "1", "y", ":notes", "b"],
    ["v", ":notes", "b"],
])
def test_route_selection_confirmation_and_history_pause_do_not_intercept_notes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, choices: list[str],
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)
    before = _academic_snapshot(root)

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("Excluded prompt must not launch Notes")

    monkeypatch.setattr(notes_handoff, "visit_notes", unexpected)
    _inputs(monkeypatch, choices)
    assert _launch("scoped_recovery", root, locator) == 0
    assert _academic_snapshot(root) == before
    assert not list_notes(root)


def test_combined_list_reloads_new_post_dispatch_occurrence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)

    def external_occurrence() -> str:
        create_post_dispatch_review_occurrence(
            root, locator.work, category="submission_assembly",
            stage="submission_assembly", failure_message="Synthetic failure.",
            student_id="00107",
        )
        return "b\n"

    monkeypatch.setattr(sys, "stdin", SimpleNamespace(readline=external_occurrence))
    _inputs(monkeypatch, [":notes", "b"])
    assert _launch("combined", root, locator) == 0
    output = capsys.readouterr().out
    assert output.count("Post-dispatch: Submission assembly failed; Student Synthetic (00107)") == 1
    assert "No Notes changes reported." in output
    assert not list_notes(root)


@pytest.mark.parametrize("choices", [
    ["1", ":notes", ":notes", "b"],
    ["1", "", "3", ":notes", ":notes", "b"],
    ["1", "", "5", ":notes", ":notes", ":notes", "b"],
])
def test_core_action_message_path_and_confirmation_are_excluded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, choices: list[str],
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)
    before = _academic_snapshot(root)

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("Prepared Core decision must not launch Notes")

    monkeypatch.setattr(notes_handoff, "visit_notes", unexpected)
    _inputs(monkeypatch, choices)
    assert _launch("core", root, locator) == 0
    assert _academic_snapshot(root) == before
    assert not list_notes(root)


def test_noninteractive_recovery_choice_does_not_open_notes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, locator, _ = _prepare(tmp_path, monkeypatch)
    monkeypatch.setattr(notes_handoff, "interactive_notes_session", lambda: False)
    monkeypatch.setattr(scan_recovery_menu, "interactive_notes_session", lambda: False)
    before = _academic_snapshot(root)
    _inputs(monkeypatch, [":notes", "", "b"])
    assert _launch("recovery", root, locator) == 0
    output = capsys.readouterr().out
    assert ":notes. Notes & Tasks" not in output
    assert "Invalid selection." in output
    assert _academic_snapshot(root) == before
    assert not list_notes(root)
