"""Issue #425 B1: actual Core header delegation and screen-clear policy."""

from __future__ import annotations

from io import StringIO
import os
import sys

import pytest
from pds_core import teacher_ui

from quillan import menu


class Terminal(StringIO):
    def isatty(self) -> bool:
        return True


class BrokenTerminal(StringIO):
    def isatty(self) -> bool:
        raise ValueError("closed terminal")


@pytest.mark.parametrize(
    ("interactive_input", "interactive_output", "ansi_capable", "expected_ansi"),
    [
        (True, True, True, True),
        (True, True, False, False),
        (False, True, True, False),
        (True, False, True, False),
        (False, False, False, False),
    ],
)
def test_header_uses_core_color_policy(
    monkeypatch: pytest.MonkeyPatch, interactive_input: bool,
    interactive_output: bool, ansi_capable: bool, expected_ansi: bool,
) -> None:
    source = Terminal() if interactive_input else StringIO()
    output = Terminal() if interactive_output else StringIO()
    monkeypatch.setattr(sys, "stdin", source)
    monkeypatch.setattr(sys, "stdout", output)
    # Substitute only Core's capability probe, never the renderer. This
    # represents both supported and unsupported Windows VT modes.
    monkeypatch.setattr(teacher_ui, "supports_teacher_ansi", lambda stream: ansi_capable)
    menu.print_menu_header("Review Student Work", context_line="Synthetic class")
    identity = "\x1b[32mQuillan\x1b[0m" if expected_ansi else "Quillan"
    assert output.getvalue() == f"{identity}\nReview Student Work\nSynthetic class\n\n"


@pytest.mark.parametrize(("variable", "value"), [("NO_COLOR", "1"), ("TERM", "dumb")])
def test_actual_core_environment_fallback(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str,
) -> None:
    output = Terminal()
    monkeypatch.setattr(sys, "stdin", Terminal())
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setenv(variable, value)
    menu.print_menu_header()
    assert output.getvalue() == "Quillan\nTeacher Home\n\n"


@pytest.mark.parametrize("bad", ["bad\x1b[31m", "bad\nlabel", "bad\x00", "bad\u202e"])
def test_core_rejects_terminal_controls_before_output(
    monkeypatch: pytest.MonkeyPatch, bad: str,
) -> None:
    output = StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    with pytest.raises(ValueError):
        menu.print_menu_header("Review", context_line=bad)
    with pytest.raises(ValueError):
        menu.print_menu_header(bad)
    assert output.getvalue() == ""


@pytest.mark.parametrize(("source", "target", "expected"), [
    (Terminal, Terminal, True),
    (StringIO, Terminal, False),
    (Terminal, StringIO, False),
    (BrokenTerminal, Terminal, False),
    (Terminal, BrokenTerminal, False),
])
def test_clear_policy(
    monkeypatch: pytest.MonkeyPatch, source: type[StringIO],
    target: type[StringIO], expected: bool,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(sys, "stdin", source())
    monkeypatch.setattr(sys, "stdout", target())
    def fake_system(command: str) -> int:
        calls.append(command)
        return 0

    monkeypatch.setattr(os, "system", fake_system)
    menu.clear_screen()
    assert calls == (["cls" if os.name == "nt" else "clear"] if expected else [])


def test_broken_stream_probe_uses_plain_header(monkeypatch: pytest.MonkeyPatch) -> None:
    output = BrokenTerminal()
    monkeypatch.setattr(sys, "stdin", Terminal())
    monkeypatch.setattr(sys, "stdout", output)
    menu.print_menu_header("Help")
    assert output.getvalue() == "Quillan\nHelp\n\n"
