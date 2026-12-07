"""Check the authenticated Core 0.6.7 Notes boundary before changing Quillan.

Run with a disposable environment containing the pinned released wheel.
No Quillan imports, workspace access, interactive prompts or writes.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import io
import json
from pathlib import Path
import sys
from types import ModuleType

EXPECTED_VERSION = "0.6.7"
REQUIRED_CAPABILITIES = frozenset({
    "terminal.notes_command.v1",
    "notes.records.v1",
    "notes.menu.v1",
    "notes.cli.v1",
})


def _installed_module(name: str, location: Path) -> ModuleType:
    module = importlib.import_module(name)
    raw = module.__file__
    if raw is None:
        raise RuntimeError(f"Missing import origin: {name}")
    origin = Path(raw).resolve(strict=True)
    if not origin.is_relative_to(location):
        raise RuntimeError(f"Source-shadowed Core import: {name}")
    return module


def _unexpected_read() -> str:
    raise AssertionError("Noninteractive Core Notes attempted to read input")


def probe() -> dict[str, object]:
    distribution = importlib.metadata.distribution("pds-core")
    if distribution.version != EXPECTED_VERSION:
        raise RuntimeError("Expected installed Core 0.6.7")
    location = Path(str(distribution.locate_file(""))).resolve(strict=True)
    if not location.is_relative_to(Path(sys.prefix).resolve()):
        raise RuntimeError("Core distribution lies outside the active environment")
    # Dynamic imports deliberately allow this source-only probe to be linted
    # with the current pre-transition development dependency.
    experience = _installed_module("pds_core.teacher_experience", location)
    commands = _installed_module("pds_core.teacher_commands", location)
    context = _installed_module("pds_core.teacher_context", location)
    menus = _installed_module("pds_core.teacher_menus", location)

    capabilities = experience.get_teacher_experience_capabilities()
    checks: dict[str, bool] = {
        "contract_v1": experience.TEACHER_EXPERIENCE_CONTRACT_VERSION == "1",
        "immutable_capabilities": type(capabilities) is frozenset,
        "notes_capabilities_present": REQUIRED_CAPABILITIES.issubset(capabilities),
    }
    parser = commands.parse_shared_teacher_command
    kind = commands.PromptKind
    notes = commands.SharedTeacherCommand.NOTES
    checks["exact_and_casefolded_command"] = all(
        parser(value, prompt_kind=kind.MENU_CHOICE, interactive=True, allow_notes=True)
        is notes for value in (":notes", " :NoTeS ")
    )
    checks["disabled_or_noninteractive_not_intercepted"] = all(
        parser(":notes", prompt_kind=kind.MENU_CHOICE,
               interactive=interactive, allow_notes=allowed) is None
        for interactive, allowed in ((False, True), (True, False), (False, False))
    )
    checks["data_confirm_pause_not_intercepted"] = all(
        parser(":notes", prompt_kind=boundary, interactive=True, allow_notes=True)
        is None for boundary in (kind.DATA_ENTRY, kind.CONFIRMATION, kind.PAUSE)
    )
    checks["local_actions_not_intercepted"] = all(
        parser(value, prompt_kind=kind.MENU_CHOICE, interactive=True, allow_notes=True)
        is None for value in (
            "N", "n", "W", "w", "B", "M", "Q", "H", "A", "C", "O", "E",
            "1", ":note", ":notes anything", "::notes", ":debug", "",
        )
    )
    request = context.SharedTeacherMenuRequest(
        caller_application="Quillan", return_token="issue424-synthetic-probe"
    )
    output, error_output = io.StringIO(), io.StringIO()
    result = menus.run_notes_tasks_menu(
        request, read_line=_unexpected_read, output=output,
        interactive=False, error_output=error_output,
    )
    checks["noninteractive_unavailable"] = result.exit is context.TeacherMenuExit.UNAVAILABLE
    checks["noninteractive_no_changes"] = (
        result.durability is context.TeacherDurability.NO_CHANGE
        and not result.change_scopes
    )
    checks["opaque_return_token_preserved"] = result.return_token == request.return_token
    checks["noninteractive_no_prompt"] = not output.getvalue() and not error_output.getvalue()
    return {
        "probe": "issue424_core067_v1",
        "core_version": distribution.version,
        "checks": checks,
        "passed": all(checks.values()),
    }


def main() -> int:
    try:
        report = probe()
    except (ImportError, OSError, RuntimeError, ValueError, TypeError, AttributeError,
            AssertionError) as error:
        # Report type only; do not print arbitrary nested import exceptions.
        print(json.dumps({"probe": "issue424_core067_v1", "error_type": type(error).__name__}))
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
