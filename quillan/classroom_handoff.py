"""Issue #425: bounded caller-owned Core classroom administration handoff.

Only a safe Home boundary may invoke this adapter. No producer draft,
student selection, private record or authorization is passed to Core.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import TextIO
from uuid import uuid4

import pds_core
from pds_core import teacher_experience, teacher_menus
from pds_core.classes import load_class_roster
from pds_core.classroom_discovery import inspect_classroom_overview
from pds_core.standards_selection import (
    load_standards_for_selection,
    resolve_profile_standard_selection,
)
from pds_core.teacher_context import (
    SharedTeacherMenuRequest,
    SharedTeacherMenuResult,
    TeacherChangeScope,
    TeacherDurability,
    TeacherMenuExit,
)

from quillan.menu_context import MenuSessionContext
from quillan.record_context import load_quillan_assignment_context
from quillan.work_paths import quillan_work_ref

REQUIRED_CLASSROOM_CAPABILITIES = frozenset({
    "classroom.menu.v1", "classroom.roster_edits.v1",
})
CLASSROOM_SCOPES = frozenset({
    TeacherChangeScope.WORKSPACE, TeacherChangeScope.SCHOOL_YEAR,
    TeacherChangeScope.CLASS, TeacherChangeScope.ROSTER,
    TeacherChangeScope.STANDARDS,
})


@dataclass(frozen=True, slots=True)
class ClassroomVisit:
    """Verified navigation and durability are separate; None is unverified."""

    message: str
    result: SharedTeacherMenuResult | None = None

    @property
    def quit_requested(self) -> bool:
        return self.result is not None and self.result.exit is TeacherMenuExit.QUIT


@dataclass(frozen=True, slots=True)
class _Selection:
    root: Path
    active_year: str | None
    class_state: object = None
    roster_state: object = None
    assignment_revision: bytes | None = None
    standards_state: object = None


def _read_selection(context: MenuSessionContext) -> _Selection:
    """Reload authoritative state and exact producer revision, with no writes."""
    overview = inspect_classroom_overview()
    root = overview.workspace.root
    if context.workspace_root != root or context.class_id is None:
        return _Selection(root, overview.active_school_year)
    class_state = next(
        (row for row in overview.classes if row.class_id == context.class_id),
        None,
    )
    if class_state is None or not class_state.roster_present:
        raise ValueError("Selected class or roster unavailable")
    if (overview.active_school_year is not None
            and class_state.school_year is not None
            and class_state.school_year != overview.active_school_year):
        raise ValueError("Selected class is not in the active school year")
    roster = load_class_roster(root, context.class_id)
    if context.assignment_id is None:
        return _Selection(root, overview.active_school_year, class_state, roster)
    assignment = load_quillan_assignment_context(
        root, quillan_work_ref(context.class_id, context.assignment_id)
    )
    profile = assignment.assignment["standards_profile_id"]
    focus = assignment.assignment["focus_standard_ids"]
    if not isinstance(profile, str) or not isinstance(focus, tuple):
        raise ValueError("Invalid assignment standards")
    focus_ids: list[str] = []
    for standard_id in focus:
        if not isinstance(standard_id, str):
            raise ValueError("Invalid Focus Standard")
        focus_ids.append(standard_id)
    library = load_standards_for_selection(root)
    resolve_profile_standard_selection(
        library, profile_id=profile, selected_standard_ids=focus_ids
    )
    return _Selection(
        root, overview.active_school_year, class_state, roster,
        assignment.assignment_record.original_bytes, library,
    )


def _refresh(
    context: MenuSessionContext,
    before: _Selection | None,
    *,
    force_reselect: bool,
) -> str:
    """No change receipt is not proof of unchanged external state."""
    try:
        after = _read_selection(context)
    except Exception:
        # Do not leak paths, roster contents or nested exception payloads.
        context.clear_selection()
        context.workspace_root = None
        return "Classroom context could not be verified. Select it again."
    context.bind_workspace(after.root)
    if force_reselect or before is None or before != after:
        context.clear_selection()
        return "Classroom context refreshed; select class and assignment again."
    return "Classroom context refreshed."


def visit_classroom(
    context: MenuSessionContext,
    *,
    interactive: bool,
    read_line: Callable[[], str],
    output: TextIO,
    error_output: TextIO | None = None,
) -> ClassroomVisit:
    """Call only Core's released public controller, then reload caller state.

    Omit workspace hint so Core uses the same effective saved/environment
    resolution as Quillan, including during workspace preference changes.
    No selected student exists at the supported Home boundary.
    """
    if not interactive:
        return ClassroomVisit(
            "Workspace & Classroom Management requires an interactive session."
        )
    try:
        # Older Core builds advertise the same capabilities but lack #263.
        version = getattr(pds_core, "__version__", None)
        if (not isinstance(version, str)
                or not re.fullmatch(r"0\.6\.(?:9|[1-9][0-9]+)", version)
                or metadata.version("pds-core") != version):
            return ClassroomVisit(
                "Workspace & Classroom Management requires a matching stable "
                "Core installation (>=0.6.9,<0.7)."
            )
        capabilities = teacher_experience.get_teacher_experience_capabilities()
        if type(capabilities) is not frozenset:
            raise TypeError("Invalid Core capabilities")
        if (teacher_experience.TEACHER_EXPERIENCE_CONTRACT_VERSION != "1"
                or not REQUIRED_CLASSROOM_CAPABILITIES.issubset(capabilities)):
            return ClassroomVisit(
                "Workspace & Classroom Management is unavailable in this Core build."
            )
    except (ImportError, AttributeError, TypeError, ValueError, RuntimeError):
        return ClassroomVisit("Core classroom capability check failed. Verify Core.")
    try:
        before = _read_selection(context)
    except Exception:
        before = None
        context.clear_selection()
        context.workspace_root = None
    if before is not None:
        context.bind_workspace(before.root)

    request = SharedTeacherMenuRequest("Quillan", uuid4().hex)
    try:
        result = teacher_menus.run_workspace_classroom_menu(
            request, read_line=read_line, output=output,
            interactive=True, error_output=error_output,
        )
    except (Exception, KeyboardInterrupt):
        return ClassroomVisit(
            "Classroom administration interrupted; save status uncertain. "
            "Inspect Core before retrying. "
            + _refresh(context, before, force_reselect=True)
        )
    if (not isinstance(result, SharedTeacherMenuResult)
            or result.return_token != request.return_token
            or not result.change_scopes.issubset(CLASSROOM_SCOPES)):
        return ClassroomVisit(
            "Classroom return could not be verified. Inspect Core before retrying. "
            + _refresh(context, before, force_reselect=True)
        )
    durability = {
        TeacherDurability.NO_CHANGE: "No classroom changes reported.",
        TeacherDurability.COMMITTED: "Classroom changes saved.",
        TeacherDurability.PARTIAL: "Some classroom changes saved; inspect Core.",
        TeacherDurability.INDETERMINATE: "Classroom save status uncertain; inspect Core.",
    }[result.durability]
    refresh = _refresh(
        context, before,
        force_reselect=result.durability is not TeacherDurability.NO_CHANGE,
    )
    return ClassroomVisit(f"{result.message} {durability} {refresh}", result)
