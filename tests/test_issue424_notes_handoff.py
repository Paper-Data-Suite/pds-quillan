"""Issue #424 B2 adapter boundary tests against released Core public APIs."""

from __future__ import annotations

from collections.abc import Callable
from io import StringIO
from pathlib import Path
from typing import TextIO

import pytest
from pds_core import teacher_experience, teacher_menus
from pds_core.workspace import ensure_workspace_root
from pds_core.teacher_context import (
    SharedTeacherMenuRequest,
    SharedTeacherMenuResult,
    TeacherChangeScope,
    TeacherDurability,
    TeacherMenuExit,
)

from quillan.notes_handoff import NotesReturn, NotesVisit, visit_notes


def _unexpected_read() -> str:
    pytest.fail("Unexpected Notes input")


def _visit(
    root: Path | None, choice: str = ":notes", *,
    interactive: bool = True, allow_notes: bool = True,
) -> NotesVisit | None:
    return visit_notes(
        choice, workspace_root=root, interactive=interactive,
        allow_notes=allow_notes, read_line=_unexpected_read, output=StringIO(),
    )


@pytest.mark.parametrize("choice", [
    "N", "W", "B", "M", "Q", "H", "1", "C", "A", "O", "E",
    "", ":note", ":notes anything", "::notes", ":debug",
])
def test_local_choices_pass_through(tmp_path: Path, choice: str) -> None:
    assert _visit(tmp_path, choice) is None


@pytest.mark.parametrize(("interactive", "allow_notes"), [
    (False, True), (True, False), (False, False),
])
def test_disabled_boundaries_pass_through(
    tmp_path: Path, interactive: bool, allow_notes: bool,
) -> None:
    assert _visit(tmp_path, interactive=interactive, allow_notes=allow_notes) is None


@pytest.mark.parametrize(("exit", "durability", "disposition"), [
    (TeacherMenuExit.BACK, TeacherDurability.NO_CHANGE, NotesReturn.RESUME),
    (TeacherMenuExit.BACK, TeacherDurability.COMMITTED, NotesReturn.RESUME),
    (TeacherMenuExit.CANCELLED, TeacherDurability.COMMITTED, NotesReturn.RESUME),
    (TeacherMenuExit.FAILED, TeacherDurability.PARTIAL, NotesReturn.RESUME),
    (TeacherMenuExit.FAILED, TeacherDurability.INDETERMINATE, NotesReturn.RESUME),
    (TeacherMenuExit.UNAVAILABLE, TeacherDurability.NO_CHANGE, NotesReturn.RESUME),
    (TeacherMenuExit.MAIN_MENU, TeacherDurability.COMMITTED, NotesReturn.MAIN_MENU),
    (TeacherMenuExit.QUIT, TeacherDurability.NO_CHANGE, NotesReturn.QUIT),
])
def test_navigation_and_durability_are_independent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exit: TeacherMenuExit,
    durability: TeacherDurability, disposition: NotesReturn,
) -> None:
    requests: list[SharedTeacherMenuRequest] = []

    def fake(
        request: SharedTeacherMenuRequest, *, read_line: Callable[[], str],
        output: TextIO, interactive: bool, error_output: TextIO | None = None,
    ) -> SharedTeacherMenuResult:
        requests.append(request)
        assert interactive
        assert request.caller_application == "Quillan"
        assert request.context.workspace_root == tmp_path
        assert request.context.class_id is None
        assert request.context.work is None
        assert request.context.display_label is None
        return SharedTeacherMenuResult(
            request.return_token, exit, durability,
            frozenset() if durability is TeacherDurability.NO_CHANGE
            else frozenset({TeacherChangeScope.NOTES}), "Synthetic result.",
        )

    monkeypatch.setattr(teacher_menus, "run_notes_tasks_menu", fake)
    for choice in (":notes", " :NoTeS "):
        visit = _visit(tmp_path, choice)
        assert visit is not None
        assert visit.disposition is disposition
        assert visit.result is not None
        assert visit.result.durability is durability
        if durability is TeacherDurability.COMMITTED:
            assert "saved" in visit.message
    assert requests[0].return_token != requests[1].return_token
    assert list(tmp_path.iterdir()) == []


def test_missing_capability_is_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        teacher_experience, "get_teacher_experience_capabilities",
        lambda: frozenset({"terminal.notes_command.v1"}),
    )
    visit = _visit(tmp_path)
    assert visit is not None
    assert visit.disposition is NotesReturn.RESUME
    assert "capabilities are missing" in visit.message
    assert visit.result is None


def test_unselected_workspace_does_not_fall_back() -> None:
    visit = _visit(None)
    assert visit is not None
    assert visit.disposition is NotesReturn.RESELECT


def test_unexpected_failure_is_uncertain_and_sanitized(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failed(*args: object, **kwargs: object) -> SharedTeacherMenuResult:
        raise RuntimeError("SYNTHETIC PRIVATE NOTE BODY")

    monkeypatch.setattr(teacher_menus, "run_notes_tasks_menu", failed)
    visit = _visit(tmp_path)
    assert visit is not None
    assert visit.disposition is NotesReturn.RESELECT
    assert "uncertain" in visit.message
    assert "PRIVATE NOTE" not in visit.message


@pytest.mark.parametrize("wrong_token", [True, False])
def test_invalid_receipt_requires_reselection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wrong_token: bool,
) -> None:
    def fake(
        request: SharedTeacherMenuRequest, **kwargs: object,
    ) -> SharedTeacherMenuResult:
        return SharedTeacherMenuResult(
            "incorrect" if wrong_token else request.return_token,
            TeacherMenuExit.BACK, TeacherDurability.COMMITTED,
            frozenset({TeacherChangeScope.NOTES if wrong_token
                       else TeacherChangeScope.ROSTER}), "Synthetic result.",
        )

    monkeypatch.setattr(teacher_menus, "run_notes_tasks_menu", fake)
    visit = _visit(tmp_path)
    assert visit is not None
    assert visit.disposition is NotesReturn.RESELECT
    assert visit.result is None


def test_broken_capability_import_is_distinct_and_sanitized(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken() -> frozenset[str]:
        raise ImportError("SYNTHETIC PRIVATE DETAIL")

    monkeypatch.setattr(
        teacher_experience, "get_teacher_experience_capabilities", broken
    )
    visit = _visit(tmp_path)
    assert visit is not None
    assert visit.disposition is NotesReturn.RESUME
    assert "import or contract failed" in visit.message
    assert "PRIVATE DETAIL" not in visit.message


def test_real_core_back_is_read_only_in_explicit_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    selected = ensure_workspace_root(tmp_path / "selected")
    alternate = ensure_workspace_root(tmp_path / "alternate")
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(alternate))

    def snapshot() -> dict[Path, bytes]:
        return {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    before = snapshot()
    output = StringIO()
    choices = iter(["b\n"])
    visit = visit_notes(
        ":notes", workspace_root=selected, interactive=True, allow_notes=True,
        read_line=lambda: next(choices), output=output,
    )
    assert visit is not None
    assert visit.disposition is NotesReturn.RESUME
    assert visit.result is not None
    assert visit.result.exit is TeacherMenuExit.BACK
    assert visit.result.durability is TeacherDurability.NO_CHANGE
    assert "Notes & Tasks" in output.getvalue()
    assert snapshot() == before
