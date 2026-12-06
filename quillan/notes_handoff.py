"""Explicit, prompt-scoped in-process handoff to Core Notes & Tasks.

This adapter does not own a menu loop, a Notes store, or academic authority.
Callers must refresh their selected workspace and producer context after every
handled visit, even a no-change result. Never suspend an unfinished write.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import sys
from typing import TYPE_CHECKING, TextIO
from uuid import uuid4

from quillan.menu_navigation import QuitQuillan, ReturnToMainMenu

if TYPE_CHECKING:
    from pds_core.teacher_context import SharedTeacherMenuResult
    from quillan.menu_context import MenuSessionContext

REQUIRED_NOTES_CAPABILITIES = frozenset({
    "terminal.notes_command.v1", "notes.records.v1", "notes.menu.v1",
})


class NotesReturn(Enum):
    """Caller-owned navigation; not a persistence or authorization receipt."""

    RESUME = "resume"
    RESELECT = "reselect"
    MAIN_MENU = "main_menu"
    QUIT = "quit"


@dataclass(frozen=True, slots=True)
class NotesVisit:
    """Handled visit; callers must display message and honor disposition."""

    disposition: NotesReturn
    message: str
    result: SharedTeacherMenuResult | None = None


def interactive_notes_session() -> bool:
    """Only real interactive streams qualify; tests may inject explicit I/O."""
    try:
        return bool(sys.stdin.isatty() and sys.stdout.isatty())
    except (AttributeError, OSError, ValueError):
        return False


def visit_notes(
    choice: str,
    *,
    workspace_root: Path | None,
    interactive: bool,
    allow_notes: bool,
    read_line: Callable[[], str],
    output: TextIO,
    error_output: TextIO | None = None,
) -> NotesVisit | None:
    """Handle exactly one explicitly enabled choice; never read another prompt.

    Inject a newline-preserving reader (for example sys.stdin.readline), so a
    blank line is distinct from EOF in the Core controller.

    None means the caller owns the input. An interactive home option can pass
    the literal :notes token here. Only the public Core parser authorizes
    recognition. A literal precheck avoids importing optional interfaces for
    unrelated local choices; it never launches a utility on its own.
    """
    if not interactive or not allow_notes or choice.strip().casefold() != ":notes":
        return None
    try:
        from pds_core.teacher_commands import (
            PromptKind,
            SharedTeacherCommand,
            parse_shared_teacher_command,
        )
        from pds_core.teacher_experience import (
            TEACHER_EXPERIENCE_CONTRACT_VERSION,
            get_teacher_experience_capabilities,
        )

        command = parse_shared_teacher_command(
            choice, prompt_kind=PromptKind.MENU_CHOICE,
            interactive=interactive, allow_notes=allow_notes,
        )
        if command is not SharedTeacherCommand.NOTES:
            return None
        capabilities = get_teacher_experience_capabilities()
        if type(capabilities) is not frozenset:
            raise TypeError("Invalid Core capability declaration")
    except (ImportError, AttributeError, TypeError, ValueError, RuntimeError):
        return NotesVisit(
            NotesReturn.RESUME,
            "Core teacher-experience import or contract failed. Verify the Core installation.",
        )
    if (
        TEACHER_EXPERIENCE_CONTRACT_VERSION != "1"
        or not REQUIRED_NOTES_CAPABILITIES.issubset(capabilities)
    ):
        return NotesVisit(
            NotesReturn.RESUME,
            "Notes & Tasks unavailable: required Core v1 capabilities are missing.",
        )
    if workspace_root is None or not workspace_root.is_absolute():
        return NotesVisit(
            NotesReturn.RESELECT,
            "Notes & Tasks requires the selected workspace. Select it again.",
        )
    # Core validates the explicit root and owns all record/permission checks.
    # Never silently resolve the default workspace or pass student metadata.
    try:
        from pds_core.teacher_context import (
            SharedTeacherMenuRequest,
            SharedTeacherMenuResult,
            TeacherChangeScope,
            TeacherContextHint,
            TeacherDurability,
            TeacherMenuExit,
        )
        from pds_core.teacher_menus import run_notes_tasks_menu
    except (ImportError, AttributeError):
        return NotesVisit(
            NotesReturn.RESUME,
            "Core advertised Notes, but its public menu import failed. Verify Core.",
        )
    request = SharedTeacherMenuRequest(
        caller_application="Quillan",
        return_token=uuid4().hex,
        context=TeacherContextHint(workspace_root=workspace_root),
    )
    try:
        result = run_notes_tasks_menu(
            request, read_line=read_line, output=output,
            interactive=interactive, error_output=error_output,
        )
    except (Exception, KeyboardInterrupt):
        # An unexpected failure can occur after a durable save. Never claim
        # rollback or expose an exception that could include private note text.
        return NotesVisit(
            NotesReturn.RESELECT,
            "Notes & Tasks interrupted unexpectedly. Save status is uncertain; "
            "inspect Core Notes before retrying. Select your Quillan context again.",
        )
    if (
        not isinstance(result, SharedTeacherMenuResult)
        or result.return_token != request.return_token
        or not result.change_scopes.issubset({TeacherChangeScope.NOTES})
    ):
        return NotesVisit(
            NotesReturn.RESELECT,
            "Notes return could not be verified. Inspect Core Notes and reselect context.",
        )
    durability_message = {
        TeacherDurability.NO_CHANGE: "No Notes changes reported.",
        TeacherDurability.COMMITTED: "Notes changes saved.",
        TeacherDurability.PARTIAL: "Some Notes changes saved; inspect Core Notes.",
        TeacherDurability.INDETERMINATE: "Notes save status uncertain; inspect Core Notes.",
    }[result.durability]
    disposition = {
        TeacherMenuExit.BACK: NotesReturn.RESUME,
        TeacherMenuExit.CANCELLED: NotesReturn.RESUME,
        TeacherMenuExit.UNAVAILABLE: NotesReturn.RESUME,
        TeacherMenuExit.FAILED: NotesReturn.RESUME,
        TeacherMenuExit.MAIN_MENU: NotesReturn.MAIN_MENU,
        TeacherMenuExit.QUIT: NotesReturn.QUIT,
    }[result.exit]
    # Core's public result message is a sanitized outcome, never note content.
    # Retain it for a precise failure reason; the explicit durability text
    # prevents a Back or cancellation from being mistaken for a rollback.
    return NotesVisit(
        disposition, f"{result.message} {durability_message}", result
    )


def _refresh_session_context(context: MenuSessionContext) -> str | None:
    """Reload the selected workspace and its remembered class/work, without writes."""
    from pds_core.classes import load_class_roster
    from pds_core.rosters import RosterError
    from pds_core.workspace import WorkspaceRootError, resolve_workspace_root
    from quillan.menu_context import revalidate_menu_context

    try:
        root = resolve_workspace_root()
        if not root.is_dir():
            raise WorkspaceRootError("Workspace directory unavailable")
        validation = revalidate_menu_context(context, root)
        if context.class_id is not None:
            load_class_roster(root, context.class_id)
        return validation.message
    except (WorkspaceRootError, RosterError, OSError, ValueError):
        context.clear_selection()
        context.workspace_root = None
        return "Workspace or class context could not be verified. Select it again."


def print_session_notes_notice(context: MenuSessionContext) -> None:
    """Display the one-shot result on the destination screen, after clearing."""
    if context.notes_notice is not None:
        print(context.notes_notice)
        print()
        context.notes_notice = None


def handle_session_notes_choice(
    choice: str,
    context: MenuSessionContext,
    *,
    at_home: bool = False,
) -> bool:
    """Handle only a safe hub choice and refresh context on every return.

    Only the home menu owns numeric option 6. Other screens must not call
    this helper unless they have explicitly adopted the Notes boundary.
    """
    token = ":notes" if at_home and choice == "6" else choice
    if token.strip().casefold() != ":notes" or not interactive_notes_session():
        return False

    previous_root = context.workspace_root
    before_message = _refresh_session_context(context)
    if context.workspace_root is None or (
        previous_root is not None and previous_root != context.workspace_root
    ):
        context.notes_notice = (
            before_message or "The selected workspace changed. Reopen Notes."
        )
        return True

    visit = visit_notes(
        token, workspace_root=context.workspace_root,
        interactive=True, allow_notes=True,
        read_line=sys.stdin.readline, output=sys.stdout, error_output=sys.stderr,
    )
    if visit is None:
        return False

    after_message = _refresh_session_context(context)
    if visit.disposition is NotesReturn.RESELECT:
        context.clear_selection()
    context.notes_notice = " ".join(
        message for message in (before_message, visit.message, after_message)
        if message
    )
    if visit.disposition is NotesReturn.QUIT:
        print_session_notes_notice(context)
        raise QuitQuillan
    if visit.disposition is NotesReturn.MAIN_MENU and not at_home:
        raise ReturnToMainMenu
    return True


class ScopedNotesMainMenu(ReturnToMainMenu):
    """Unwind stale scoped screens, preserving the Notes result at Home."""

    def __init__(self, notice: str, *, clear_selection: bool) -> None:
        super().__init__(notice)
        self.notice = notice
        self.clear_selection = clear_selection


def _check_notes_scope(
    workspace_root: Path, class_id: str | None, assignment_id: str | None,
    student_id: str | None,
) -> bool:
    """Validate current workspace and exact scope; return roster membership.

    A missing selected student can return to a refreshed parent in the same
    assignment. An invalid workspace/class/assignment cannot.
    """
    from pds_core.classes import load_class_roster
    from pds_core.rosters import RosterError
    from pds_core.workspace import WorkspaceRootError, resolve_workspace_root
    from quillan.record_context import (
        QuillanRecordContextError,
        load_quillan_assignment_context,
    )
    from quillan.work_paths import quillan_work_ref

    try:
        selected = resolve_workspace_root()
        if selected != workspace_root or not selected.is_dir():
            raise WorkspaceRootError("Selected workspace changed or is unavailable")
        if assignment_id is not None and class_id is None:
            raise ValueError("Assignment scope requires class")
        if student_id is not None and assignment_id is None:
            raise ValueError("Student scope requires assignment")
        if class_id is None:
            return True
        roster = load_class_roster(workspace_root, class_id)
        if assignment_id is not None:
            load_quillan_assignment_context(
                workspace_root, quillan_work_ref(class_id, assignment_id)
            )
        return student_id is None or any(
            student.student_id == student_id for student in roster.students
        )
    except (WorkspaceRootError, RosterError, QuillanRecordContextError,
            OSError, ValueError) as error:
        raise ScopedNotesMainMenu(
            "The selected workspace, class or assignment could not be verified. "
            "Select the review context again.",
            clear_selection=True,
        ) from error


def handle_scoped_notes_choice(
    choice: str,
    workspace_root: Path,
    class_id: str | None = None,
    assignment_id: str | None = None,
    student_id: str | None = None,
) -> NotesVisit | None:
    """Handle an explicitly enabled scoped choice; never retain academic reads.

    The caller discards its existing dashboard or student read context after
    a visit and redraws from current records. RESELECT returned here means
    only that the student no longer belongs to the otherwise valid roster.
    Other unsafe or uncertain returns unwind the entire scoped workflow.
    """
    if choice.strip().casefold() != ":notes" or not interactive_notes_session():
        return None
    if not _check_notes_scope(workspace_root, class_id, assignment_id, student_id):
        return NotesVisit(
            NotesReturn.RESELECT,
            "The selected student is no longer in the active roster. "
            "Select a student again; Notes was not opened.",
        )
    visit = visit_notes(
        choice, workspace_root=workspace_root, interactive=True, allow_notes=True,
        read_line=sys.stdin.readline, output=sys.stdout, error_output=sys.stderr,
    )
    if visit is None:
        return None
    if visit.disposition is NotesReturn.QUIT:
        print(visit.message)
        raise QuitQuillan
    try:
        student_current = _check_notes_scope(
            workspace_root, class_id, assignment_id, student_id
        )
    except ScopedNotesMainMenu as error:
        raise ScopedNotesMainMenu(
            f"{visit.message} {error.notice}", clear_selection=True,
        ) from error
    if visit.disposition is NotesReturn.MAIN_MENU:
        raise ScopedNotesMainMenu(visit.message, clear_selection=False)
    if visit.disposition is NotesReturn.RESELECT:
        raise ScopedNotesMainMenu(visit.message, clear_selection=True)
    if not student_current:
        return NotesVisit(
            NotesReturn.RESELECT,
            f"{visit.message} The selected student is no longer in the active "
            "roster. Select a student again.",
            visit.result,
        )
    return visit
