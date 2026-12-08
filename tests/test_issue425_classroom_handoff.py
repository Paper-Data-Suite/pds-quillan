"""Real released Core classroom visits and fail-closed Home context refresh."""

from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import pytest
from pds_core import teacher_experience, teacher_menus
from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
from pds_core.classes import load_class_roster, write_class_roster
from pds_core.rosters import create_roster
from pds_core.school_years import get_active_school_year, open_school_year
from pds_core.standards import (
    StandardsLibrary,
    load_workspace_standards_library,
    write_workspace_standards_library,
)
from pds_core.teacher_context import (
    SharedTeacherMenuRequest,
    SharedTeacherMenuResult,
    TeacherChangeScope,
    TeacherDurability,
    TeacherMenuExit,
)
from pds_core.workspace import ensure_workspace_root, save_workspace_root

from quillan.assignment_workflows import write_assignment_config
from quillan.classroom_handoff import ClassroomVisit, visit_classroom
from quillan.menu_context import MenuSessionContext
from tests.test_assignment_workflows import _assignment, _write_standards_library

CLASS = "english_12_p3"
ASSIGNMENT = "literary_analysis_essay"
YEAR = "2026-2027"
START = datetime(2026, 9, 1, tzinfo=timezone.utc)


def _fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, MenuSessionContext]:
    root = ensure_workspace_root(tmp_path / "workspace")
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(root))
    # Even if a future test exercises preference writes, never use real config.
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    open_school_year(root, YEAR, opened_at=START)
    write_class_metadata_for_class(
        root, create_class_metadata(CLASS, YEAR, created_at=START)
    )
    write_class_roster(root, create_roster(CLASS, [
        {"student_id": "0007", "first_name": "Ari", "last_name": "Synthetic", "period": "3"},
        {"student_id": "0011", "first_name": "Ari", "last_name": "Synthetic", "period": "3"},
    ]))
    _write_standards_library(root)
    write_assignment_config(root, CLASS, _assignment())
    return root, MenuSessionContext(root, CLASS, ASSIGNMENT)


def _visit(context: MenuSessionContext, answers: str) -> tuple[ClassroomVisit, str]:
    out, err = StringIO(), StringIO()
    result = visit_classroom(
        context, interactive=True, read_line=StringIO(answers).readline,
        output=out, error_output=err,
    )
    assert not err.getvalue()
    return result, out.getvalue()


def _snapshot(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


@pytest.mark.parametrize(("answers", "exit_kind"), [
    ("b\n", TeacherMenuExit.BACK),
    ("m\n", TeacherMenuExit.MAIN_MENU),
    ("q\n", TeacherMenuExit.QUIT),
    ("", TeacherMenuExit.CANCELLED),
    ("2\n1\nb\nb\nb\n", TeacherMenuExit.BACK),
    ("2\n1\n2\nR\nb\nb\nb\nb\nb\n", TeacherMenuExit.BACK),
])
def test_real_readonly_and_cancel_preserve_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answers: str,
    exit_kind: TeacherMenuExit,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)
    visit, output = _visit(context, answers)
    assert visit.result is not None
    assert visit.result.exit is exit_kind
    assert visit.result.durability is TeacherDurability.NO_CHANGE
    assert visit.quit_requested is (exit_kind is TeacherMenuExit.QUIT)
    assert "Workspace & Classroom Management" in output
    assert context.class_id == CLASS and context.assignment_id == ASSIGNMENT
    assert _snapshot(root) == before


def test_actual_guarded_removal_invalidates_selection_preserves_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)
    visit, output = _visit(context, "2\n1\n2\nR\nC\n")
    assert visit.result is not None
    assert visit.result.durability is TeacherDurability.COMMITTED
    assert visit.result.change_scopes == frozenset({TeacherChangeScope.ROSTER})
    assert "PREVIEW ONLY" in output
    assert "Classroom changes saved." in visit.message
    assert context.class_id is None and context.assignment_id is None
    assert [row.student_id for row in load_class_roster(root, CLASS).students] == ["0007"]
    after = _snapshot(root)
    assert {k: v for k, v in after.items() if "/modules/quillan/" in k} == {
        k: v for k, v in before.items() if "/modules/quillan/" in k
    }


def test_actual_school_year_close_invalidates_selection_preserves_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)
    visit, _ = _visit(context, "5\n2\n2027-06-30T00:00:00+00:00\nC\n")
    assert visit.result is not None
    assert visit.result.durability is TeacherDurability.COMMITTED
    assert visit.result.change_scopes == frozenset({TeacherChangeScope.SCHOOL_YEAR})
    assert get_active_school_year(root) is None
    assert context.class_id is None and context.assignment_id is None
    assert {k: v for k, v in _snapshot(root).items() if k.startswith("classes/")} == {
        k: v for k, v in before.items() if k.startswith("classes/")
    }


def test_actual_workspace_switch_uses_effective_resolution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    alternate = ensure_workspace_root(tmp_path / "alternate")
    # Same IDs in both roots must not preserve selection across a switch.
    _write_standards_library(alternate)
    write_class_roster(alternate, load_class_roster(root, CLASS))
    write_assignment_config(alternate, CLASS, _assignment())
    monkeypatch.delenv("PDS_WORKSPACE_ROOT")
    save_workspace_root(root)
    before = _snapshot(root)
    visit, _ = _visit(context, f"4\n1\n{alternate}\nC\n")
    assert visit.result is not None
    assert visit.result.durability is TeacherDurability.COMMITTED
    assert visit.result.change_scopes == frozenset({TeacherChangeScope.WORKSPACE})
    assert context.workspace_root == alternate
    assert context.class_id is None and context.assignment_id is None
    assert _snapshot(root) == before


@pytest.mark.parametrize("change", ["assignment", "roster", "standards", "workspace"])
def test_no_change_receipt_cannot_preserve_externally_changed_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    alternate = ensure_workspace_root(tmp_path / "alternate")

    def read() -> str:
        if change == "assignment":
            path = next(root.rglob("assignment.json"))
            path.write_bytes(path.read_bytes() + b"\n")
        elif change == "roster":
            (root / "classes" / CLASS / "roster.csv").unlink()
        elif change == "standards":
            current = load_workspace_standards_library(root)
            assert current.profiles
            replacement = StandardsLibrary(standards=current.standards, profiles=())
            write_workspace_standards_library(root, replacement, overwrite=True)
            assert load_workspace_standards_library(root) == replacement
        else:
            monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(alternate))
        return "b\n"

    visit = visit_classroom(context, interactive=True, read_line=read, output=StringIO())
    assert visit.result is not None
    assert visit.result.durability is TeacherDurability.NO_CHANGE
    assert context.class_id is None and context.assignment_id is None


@pytest.mark.parametrize("fault", ["token", "scope", "exception", "partial", "indeterminate"])
def test_unverified_or_uncertain_return_discards_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)

    def fake(request: SharedTeacherMenuRequest, **kwargs: object) -> SharedTeacherMenuResult:
        assert request.context.workspace_root is None
        assert request.context.class_id is None and request.context.work is None
        if fault == "exception":
            raise RuntimeError("private synthetic payload")
        return SharedTeacherMenuResult(
            "wrong-token" if fault == "token" else request.return_token,
            TeacherMenuExit.QUIT if fault in {"token", "scope"} else TeacherMenuExit.FAILED,
            TeacherDurability.PARTIAL if fault == "partial" else
            TeacherDurability.INDETERMINATE if fault == "indeterminate" else
            TeacherDurability.COMMITTED,
            frozenset({TeacherChangeScope.NOTES if fault == "scope" else TeacherChangeScope.ROSTER}),
            "Synthetic outcome.",
        )

    monkeypatch.setattr(teacher_menus, "run_workspace_classroom_menu", fake)
    visit, _ = _visit(context, "")
    assert not visit.quit_requested
    assert context.class_id is None and context.assignment_id is None
    assert "private synthetic payload" not in visit.message
    assert _snapshot(root) == before
    if fault in {"token", "scope", "exception"}:
        assert visit.result is None
    else:
        assert visit.result is not None
        assert "inspect Core" in visit.message


@pytest.mark.parametrize("interactive", [False, True])
def test_ineligible_classroom_does_not_read_or_change_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, interactive: bool,
) -> None:
    root, context = _fixture(tmp_path, monkeypatch)
    before = _snapshot(root)
    monkeypatch.setattr(teacher_experience, "get_teacher_experience_capabilities", lambda: frozenset())

    def no_read() -> str:
        pytest.fail("Ineligible classroom menu read input")

    out = StringIO()
    visit = visit_classroom(context, interactive=interactive, read_line=no_read, output=out)
    assert visit.result is None and out.getvalue() == ""
    assert context.class_id == CLASS and context.assignment_id == ASSIGNMENT
    assert _snapshot(root) == before
