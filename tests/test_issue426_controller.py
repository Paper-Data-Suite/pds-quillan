"""Regression tests for the boundary of the disposable #426 runner."""

from pathlib import Path
import subprocess
import sys

import pytest

from scripts import issue426_lab_controller as controller


def test_stage_requires_the_original_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(controller, "RUNTIME", tmp_path)
    stage = tmp_path / "q426-test" / "labrun-0123456789abcdef"
    (stage / "workspace").mkdir(parents=True)
    (stage / "profile").mkdir()
    marker = stage / ".synthetic-only"
    marker.write_text("original", encoding="ascii")
    controller.check_stage(stage, "original")
    marker.write_text("different", encoding="ascii")
    with pytest.raises(RuntimeError, match="marker"):
        controller.check_stage(stage, "original")


def test_audit_rejects_mutations_outside_the_run(tmp_path: Path) -> None:
    # Audit hooks are process-wide and cannot be removed. Use a dedicated child.
    root = tmp_path / "workspace"
    profile = tmp_path / "profile"
    root.mkdir()
    profile.mkdir()
    control = tmp_path / "control"
    control.write_bytes(b"unchanged")
    code = """
from pathlib import Path
import os, runpy, sys
module = runpy.run_path(sys.argv[1])
root, profile, control = map(Path, sys.argv[2:])
module["limit_writes"](root, profile)
file = root / "scratch"
file.write_bytes(b"local")
(profile / "log").write_text("test")
for operation in (
    lambda: control.write_bytes(b"unexpected"),
    lambda: (root / ".." / "control").unlink(),
    lambda: file.replace(control),
    lambda: os.link(control, root / "alias"),
    lambda: os.link(file, control.parent / "alias"),
):
    try:
        operation()
    except RuntimeError as exc:
        if "outside synthetic run" not in str(exc):
            raise
    else:
        raise AssertionError("disallowed operation succeeded")
"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            code,
            controller.__file__,
            str(root),
            str(profile),
            str(control),
        ],
        cwd=profile,
        check=True,
        timeout=30,
    )
    assert control.read_bytes() == b"unchanged"
    assert (root / "scratch").read_bytes() == b"local"


def test_explicit_windows_poppler_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typing import Any

    calls: list[tuple[list[str], str]] = []

    def record(process: object, args: list[str], **options: Any) -> None:
        calls.append((args, options["executable"]))

    popen = subprocess.Popen
    monkeypatch.setattr(popen, "__init__", record)
    info = (tmp_path / "pdfinfo.exe").resolve()
    render = (tmp_path / "pdftoppm.exe").resolve()
    controller._pin_poppler({info, render})
    invoke: Any = popen.__init__
    invoke(None, ["pdfinfo", "sample file.pdf"])
    invoke(None, ["pdftoppm.exe", "-v"])
    invoke(None, [str(info), "-v"])
    for bad in ([], "pdfinfo -v", [None], ["cmd.exe"], [str(tmp_path / "other" / info.name)]):
        with pytest.raises(RuntimeError):
            invoke(None, bad)
    with pytest.raises(RuntimeError):
        invoke(None, ["pdfinfo"], shell=True)
    with pytest.raises(RuntimeError):
        invoke(None, ["pdfinfo"], executable=str(render))
    assert calls == [
        ([str(info), "sample file.pdf"], str(info)),
        ([str(render), "-v"], str(render)),
        ([str(info), "-v"], str(info)),
    ]
