"""Read-only source census for Issue #424; proposed sites are not enabled.

Run from any directory with the repository's Python. Report only repository
paths, source line numbers, function names and static prompt expressions.
Do not read a classroom workspace or import Quillan or Core.
"""

from __future__ import annotations

import ast
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Exact source anchors reviewed at the #423 merged baseline. Other sites
# remain disabled until individually qualified; do not infer safety from text.
PROPOSED: dict[tuple[str, str, str], int] = {
    ("menu.py", "launch_menu", "Select an option: "): 1,
    ("review_menu.py", "launch_review_student_work_menu", "Select an option: "): 1,
    ("review_menu.py", "_launch_assignment_review_actions", "Select an option: "): 1,
    ("review_menu.py", "_launch_selected_student_review", "Select an option: "): 3,
    (
        "scan_recovery_menu.py",
        "launch_scan_recovery_menu",
        "Select a recovery or attention item: ",
    ): 1,
    ("scan_review_menu.py", "_launch_core_review_menu", "Select a review item: "): 1,
    ("scan_review_menu.py", "_launch_combined_review_menu", "Select a problem: "): 1,
}


class PromptCensus(ast.NodeVisitor):
    """Inventory direct input calls and flag dynamic input references for audit."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.functions: list[str] = []
        self.rows: list[dict[str, object]] = []
        self.proposed: Counter[tuple[str, str, str]] = Counter()
        self.input_references: set[int] = set()
        self.direct_callee_lines: set[int] = set()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.functions.append(node.name)
        self.generic_visit(node)
        self.functions.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.functions.append(node.name)
        self.generic_visit(node)
        self.functions.pop()

    def visit_Name(self, node: ast.Name) -> None:
        if node.id == "input":
            self.input_references.add(node.lineno)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr == "input":
            self.input_references.add(node.lineno)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        callee = node.func
        is_input = (
            isinstance(callee, ast.Name) and callee.id == "input"
        ) or (
            isinstance(callee, ast.Attribute) and callee.attr == "input"
            and isinstance(callee.value, ast.Name) and callee.value.id == "builtins"
        )
        if is_input:
            self.direct_callee_lines.add(callee.lineno)
            function = ".".join(self.functions) or "<module>"
            prompt = node.args[0] if node.args else None
            literal = (
                prompt.value
                if isinstance(prompt, ast.Constant) and isinstance(prompt.value, str)
                else None
            )
            key = (self.path, function, literal or "")
            proposed = key in PROPOSED
            if proposed:
                self.proposed[key] += 1
            self.rows.append({
                "file": self.path,
                "function": function,
                "line": node.lineno,
                "prompt": literal if literal is not None else (
                    ast.unparse(prompt) if prompt is not None else "<no positional prompt>"
                ),
                "classification": "proposed_menu_choice" if proposed else "disabled",
            })
        self.generic_visit(node)


def audit() -> dict[str, object]:
    rows: list[dict[str, object]] = []
    unresolved_references: list[dict[str, object]] = []
    found: Counter[tuple[str, str, str]] = Counter()
    for path in sorted((ROOT / "quillan").rglob("*.py")):
        relative = path.relative_to(ROOT / "quillan").as_posix()
        visitor = PromptCensus(relative)
        visitor.visit(ast.parse(path.read_text(encoding="utf-8"), filename=relative))
        rows.extend(visitor.rows)
        found.update(visitor.proposed)
        unresolved_references.extend(
            {"file": relative, "line": line}
            for line in sorted(visitor.input_references - visitor.direct_callee_lines)
        )
    version_references: list[dict[str, object]] = []
    candidates = [ROOT / "pyproject.toml", ROOT / "README.md", ROOT / "CHANGELOG.md"]
    for directory in ("scripts", "tests", "docs", ".github/workflows", "quillan"):
        candidates.extend(
            path for path in (ROOT / directory).rglob("*")
            if path.is_file() and path.suffix in {".py", ".md", ".ps1", ".yaml", ".yml"}
        )
    for path in sorted(set(candidates)):
        if path == Path(__file__).resolve():
            continue
        count = sum("0.6.5" in line for line in path.read_text(encoding="utf-8").splitlines())
        if count:
            version_references.append({
                "file": path.relative_to(ROOT).as_posix(),
                "matching_lines": count,
            })
    expected = Counter(PROPOSED)
    return {
        "audit": "issue424_baseline_v1",
        "direct_input_sites": len(rows),
        "proposed_sites": sum(found.values()),
        "disabled_sites": len(rows) - sum(found.values()),
        "proposed_anchor_counts_match": found == expected,
        "other_input_references": unresolved_references,
        "core_065_reference_files": version_references,
        "prompt_sites": rows,
        "limitations": [
            "Static direct-call census; dynamic aliases and indirect input helpers "
            "require manual inspection.",
            "Proposed does not mean enabled or qualified.",
            "Historical Core-version references are not necessarily obsolete.",
        ],
    }


def main() -> int:
    report = audit()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["proposed_anchor_counts_match"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
