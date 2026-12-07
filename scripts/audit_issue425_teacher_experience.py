"""Read-only source inventory for the #425 teacher-experience adoption.

No imports of producer/Core runtime, no workspace access, no captured answers.
Dynamic aliases, helper-mediated screens and actual transitions require
the recorder-backed baseline and manual review; source counts are not traces.
"""

from __future__ import annotations

import ast
from collections import Counter
import json
from pathlib import Path
from typing import cast

from scripts.verify_issue424_prompt_adoption import verify

ROOT = Path(__file__).resolve().parents[1]
TRACKED_CALLS = frozenset({
    "print_menu_header", "print_teacher_header", "clear_screen", "pause_for_user",
    "parse_navigation_choice", "print_navigation_options", "navigation_hint",
    "handle_session_notes_choice", "handle_scoped_notes_choice",
    "run_workspace_classroom_menu", "run_notes_tasks_menu",
})


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ""


class ScreenInventory(ast.NodeVisitor):
    def __init__(self, path: str) -> None:
        self.path = path
        self.functions: list[str] = []
        self.calls: list[dict[str, object]] = []
        self.ansi: list[dict[str, object]] = []
        self.diagnostics: list[dict[str, object]] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.functions.append(node.name)
        self.generic_visit(node)
        self.functions.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.functions.append(node.name)
        self.generic_visit(node)
        self.functions.pop()

    def _location(self, line: int) -> dict[str, object]:
        return {"file": self.path, "function": ".".join(self.functions) or "<module>",
                "line": line}

    def visit_Call(self, node: ast.Call) -> None:
        name = _call_name(node)
        if name in TRACKED_CALLS or name.startswith(("launch_", "_launch_")):
            self.calls.append({
                **self._location(node.lineno), "call": name,
                "arguments": [ast.unparse(arg) for arg in node.args],
                "flags": {kw.arg or "**": ast.unparse(kw.value) for kw in node.keywords},
            })
        if name == "print":
            expression = ast.unparse(node)
            if any(term in expression.casefold() for term in (
                "technical", "diagnostic", "traceback", "json", "path", "error",
                "warning", "failure_id", "student_id", "route_id",
            )):
                self.diagnostics.append({
                    **self._location(node.lineno), "expression": expression,
                })
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and "\x1b" in node.value:
            self.ansi.append(self._location(node.lineno))


def inventory() -> dict[str, object]:
    prompt_report = verify()
    calls: list[dict[str, object]] = []
    ansi: list[dict[str, object]] = []
    diagnostics: list[dict[str, object]] = []
    for path in sorted((ROOT / "quillan").rglob("*.py")):
        relative = path.relative_to(ROOT / "quillan").as_posix()
        visitor = ScreenInventory(relative)
        visitor.visit(ast.parse(path.read_text(encoding="utf-8"), filename=relative))
        calls.extend(visitor.calls)
        ansi.extend(visitor.ansi)
        diagnostics.extend(visitor.diagnostics)
    counts = Counter(str(row["call"]) for row in calls)
    prompt_sites = cast(list[dict[str, object]], prompt_report["prompt_sites"])
    screen_functions = {
        (str(row["file"]), str(row["function"])) for row in calls
        if row["call"] in {"print_menu_header", "print_teacher_header", "clear_screen"}
    }
    screen_functions.update(
        (str(row["file"]), str(row["function"])) for row in prompt_sites
    )
    return {
        "audit": "issue425_source_inventory_v1",
        "prompt_adoption_matches": prompt_report["actual_handler_counts_match"],
        "direct_input_sites": prompt_report["direct_input_sites"],
        "notes_enabled_sites": prompt_report["enabled_sites"],
        "notes_excluded_sites": prompt_report["disabled_sites"],
        "indirect_input_references": prompt_report["other_input_references"],
        "screen_or_prompt_functions": len(screen_functions),
        "call_counts": dict(sorted(counts.items())),
        "screen_and_transition_calls": calls,
        "prompt_sites": prompt_sites,
        "raw_ansi_sites": ansi,
        "diagnostic_review_candidates": diagnostics,
        "limitations": [
            "Static source candidates, not proof of runtime screen dominance.",
            "Indirect aliases and helper-mediated transitions require manual review.",
            "Diagnostic candidates include intentional CLI and explicit detail output.",
            "No classroom workspace data or runtime responses are collected.",
        ],
    }


def main() -> int:
    report = inventory()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["prompt_adoption_matches"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
