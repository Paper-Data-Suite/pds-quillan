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

if TYPE_CHECKING:
    from pds_core.teacher_context import SharedTeacherMenuResult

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
