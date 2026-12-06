"""Verify the implemented Issue #424 prompt allowlist against actual source."""

from __future__ import annotations

import ast
from collections import Counter
import json
from typing import cast

from scripts.audit_issue424_prompt_boundaries import PROPOSED, ROOT, audit

HANDLERS = {"handle_session_notes_choice", "handle_scoped_notes_choice"}


def _handler_calls(node: ast.AST) -> list[ast.Call]:
    return [
        child for child in ast.walk(node)
        if isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
        and child.func.id in HANDLERS
    ]


def _choice_prompt(statement: ast.stmt) -> str | None:
    if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
        return None
    target = statement.targets[0]
    value = statement.value
    if not isinstance(target, ast.Name) or target.id != "choice":
        return None
    if not isinstance(value, ast.Call) or not isinstance(value.func, ast.Attribute):
        return None
    if value.func.attr != "strip":
        return None
    read = value.func.value
    if (
        not isinstance(read, ast.Call) or not isinstance(read.func, ast.Name)
        or read.func.id != "input" or len(read.args) != 1
        or not isinstance(read.args[0], ast.Constant)
        or not isinstance(read.args[0].value, str)
    ):
        return None
    return read.args[0].value


def verify() -> dict[str, object]:
    report = audit()
    observed: Counter[tuple[str, str, str]] = Counter()
    total_handlers = 0
    for path in sorted((ROOT / "quillan").rglob("*.py")):
        relative = path.relative_to(ROOT / "quillan").as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        total_handlers += len(_handler_calls(tree))
        for function in ast.walk(tree):
            if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for parent in ast.walk(function):
                for _, field in ast.iter_fields(parent):
                    if not isinstance(field, list):
                        continue
                    for first, second in zip(field, field[1:]):
                        if not isinstance(first, ast.stmt) or not isinstance(second, ast.stmt):
                            continue
                        prompt = _choice_prompt(first)
                        if prompt is None:
                            continue
                        # Accept only a direct handler assignment or direct
                        # if-test, not a handler somewhere inside a child body.
                        following = (
                            second.value if isinstance(second, ast.Assign)
                            else second.test if isinstance(second, ast.If)
                            else None
                        )
                        if following is not None and len(_handler_calls(following)) == 1:
                            observed[(relative, function.name, prompt)] += 1
    match = (
        observed == Counter(PROPOSED)
        and total_handlers == sum(observed.values())
        and report["proposed_anchor_counts_match"] is True
    )
    rows = cast(list[dict[str, object]], report["prompt_sites"])
    for row in rows:
        key = (str(row["file"]), str(row["function"]), str(row["prompt"]))
        row["classification"] = (
            "enabled_menu_choice" if match and key in observed else "excluded"
        )
    report["audit"] = "issue424_implemented_v1"
    report["actual_handler_calls"] = total_handlers
    report["actual_handler_counts_match"] = match
    report["enabled_sites"] = sum(observed.values()) if match else 0
    report["disabled_sites"] = len(rows) - int(str(report["enabled_sites"]))
    return report


def main() -> int:
    report = verify()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["actual_handler_counts_match"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
