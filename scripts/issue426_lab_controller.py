"""Isolated installed recovery checks for #426. Never accepts a workspace argument.

Run with -I -B in a dedicated, non-synced candidate venv. The caller verifies
the source checkout and supplies the SHA-256 of the inspected Quillan wheel.
No package installation, external viewers, production defaults or legacy receipts.
"""

from __future__ import annotations

import argparse
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import stat
import subprocess
import sys
import tempfile
from typing import Any
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
RUNTIME = Path(sys.prefix).resolve()
CORE_SHA = "1a0dd68593106c74a7dcb159cc642d424199f52708ea04385df129a430d3a9f4"
CASES = ("ambiguous", "historical", "integrity", "journey", "restart")


def need(ok: object, reason: str) -> None:
    if not ok:
        raise RuntimeError(reason)


def plain(path: Path, *, folder: bool = False) -> None:
    info = path.lstat()
    need(
        not (getattr(info, "st_file_attributes", 0) & 0x441400),
        "Redirected or offline path",
    )
    if folder:
        need(stat.S_ISDIR(info.st_mode), "Expected ordinary directory")
    else:
        need(
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Expected ordinary file"
        )


def sha(path: Path) -> str:
    plain(path)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root: Path) -> dict[str, str]:
    result = {}
    for base, dirs, files in os.walk(root, onerror=fail_walk):
        for name in dirs:
            plain(Path(base) / name, folder=True)
        for name in files:
            path = Path(base) / name
            result[path.relative_to(root).as_posix()] = sha(path)
    return result


def fail_walk(error: OSError) -> None:
    raise error


def verify(wheel: Path, expected: str, name: str, version: str) -> None:
    need(sha(wheel) == expected, f"{name} wheel checksum mismatch")
    dist = metadata.distribution(name)
    need(dist.version == version, f"Unexpected {name} version")
    origin = json.loads(dist.read_text("direct_url.json") or "{}")
    need(
        origin.get("archive_info", {}).get("hashes", {}).get("sha256") == expected,
        f"{name} must be installed from the exact local wheel",
    )
    with ZipFile(wheel) as archive:
        for entry in archive.namelist():
            if entry.endswith(("/", ".dist-info/RECORD")):
                continue
            path = Path(str(dist.locate_file(entry)))
            need(
                path.resolve(strict=True).is_relative_to(RUNTIME),
                "Distribution outside venv",
            )
            plain(path)
            need(
                path.read_bytes() == archive.read(entry),
                f"Installed file drift: {entry}",
            )


def check_stage(stage: Path, token: str) -> None:
    need(
        stage.parent.parent == RUNTIME
        and stage.parent.name.startswith("q426-")
        and re.fullmatch(r"labrun-[0-9a-f]{16}", stage.name),
        "Invalid run location",
    )
    for folder in (stage.parent, stage, stage / "workspace", stage / "profile"):
        plain(folder, folder=True)
    marker = stage / ".synthetic-only"
    plain(marker)
    need(marker.read_text(encoding="ascii") == token, "Invalid synthetic run marker")


def _pin_poppler(allowed: set[Path]) -> None:
    """Give Windows Popen an explicit executable before its audit event.

    Patch the constructor in this disposable child only. pdf2image can
    already hold a reference to the Popen class when the hook is installed.
    """
    original = subprocess.Popen.__init__
    commands = {path.name.lower(): path for path in allowed}

    def explicit(process: Any, args: Any, *extra: Any, **kwargs: Any) -> None:
        need(
            not extra and not kwargs.get("shell") and isinstance(args, (list, tuple))
            and args and isinstance(args[0], (str, bytes, os.PathLike)),
            "Unexpected process invocation",
        )
        name = os.fsdecode(args[0])
        key = Path(name).name.lower()
        path = commands.get(key if key.endswith(".exe") else key + ".exe")
        if path is None or (name != Path(name).name and Path(name).resolve() != path):
            raise RuntimeError("Unverified command")
        need(kwargs.get("executable") in (None, str(path)), "Executable override")
        kwargs["executable"] = str(path)
        original(process, [str(path), *args[1:]], **kwargs)

    setattr(subprocess.Popen, "__init__", explicit)


def limit_writes(root: Path, profile: Path) -> None:
    """Constrain Python-level mutations in trusted test code, including failed runs."""
    import shutil

    allowed = {
        Path(p).resolve()
        for name in ("pdfinfo", "pdftoppm")
        if (p := shutil.which(name))
    }

    def bound(value: Any) -> None:
        if isinstance(value, int) or value == os.devnull:
            return
        path = Path(os.fsdecode(value)).resolve()
        need(
            path.is_relative_to(root) or path.is_relative_to(profile),
            "Mutation outside synthetic run",
        )

    def audit(event: str, args: tuple[Any, ...]) -> None:
        if event == "open":
            if args[2] & (
                os.O_CREAT | os.O_TRUNC | os.O_APPEND | os.O_WRONLY | os.O_RDWR
            ):
                bound(args[0])
        elif event in {
            "os.link",
            "os.rename",
            "os.mkdir",
            "os.remove",
            "os.rmdir",
            "os.chmod",
            "os.utime",
        }:
            bound(args[0])
            if event in {"os.rename", "os.link"}:
                bound(args[1])
        elif event in {"os.symlink", "os.system", "os.startfile", "socket.connect"}:
            raise RuntimeError("Unsupported synthetic operation: " + event)
        elif event == "subprocess.Popen":
            need(args and args[0] is not None, "Missing explicit executable")
            exe = shutil.which(os.fsdecode(args[0]))
            need(exe and Path(exe).resolve() in allowed, "Unexpected subprocess")

    if sys.platform == "win32":
        _pin_poppler(allowed)
    sys.addaudithook(audit)


def child(case: str, token: str) -> None:
    profile = Path.cwd()
    stage = profile.parent
    root = stage / "workspace"

    def guard() -> None:
        check_stage(stage, token)
        need(
            profile == stage / "profile"
            and os.environ.get("PDS_WORKSPACE_ROOT") == str(root),
            "Incorrect workspace",
        )
        for key in (
            "APPDATA",
            "LOCALAPPDATA",
            "USERPROFILE",
            "HOME",
            "XDG_CONFIG_HOME",
            "TMP",
            "TEMP",
            "TMPDIR",
        ):
            need(os.environ.get(key) == str(profile), "Incorrect test profile")

    guard()
    limit_writes(root, profile)
    journey = runpy.run_path(str(HERE / "issue426_recovery_journey.py"))
    checks = runpy.run_path(str(HERE / "issue426_recovery_checks.py"))
    scope = journey["JourneyScope"](
        stage.name, root, profile, RUNTIME, guard, inventory, plain
    )
    scope.check()
    ledger = profile / "positive.json"
    if case == "journey":
        report = journey["run_journey"](scope)
        checks["finish_work"](scope, report)
        report["status"] = "RECOVERY_THROUGH_PUBLICATION_PASS"
        with ledger.open("x", encoding="utf8") as out:
            json.dump(report, out)
        print(case, report["status"], report["counts"])
    elif case == "restart":
        plain(ledger)
        (point,) = metadata.entry_points(
            group="paper_data_suite.module_operations", name="quillan"
        )
        result = checks["restart_readback"](
            scope, json.loads(ledger.read_text(encoding="utf8")), point
        )
        print(case, result["status"], result["attention"])
    else:
        print(
            checks["negative"](
                scope, case, HERE / "verify_installed_issue419_recovery.py"
            )
        )
    guard()


def run() -> None:
    need(
        sys.prefix != sys.base_prefix
        and sys.flags.isolated
        and sys.flags.dont_write_bytecode
        and not sys.flags.optimize,
        "Use a dedicated venv with -I -B, without -O",
    )
    need(
        not RUNTIME.is_relative_to(HERE.parent),
        "Use a dedicated runtime outside the checkout",
    )
    for ancestor in (*reversed(RUNTIME.parents), RUNTIME):
        plain(ancestor, folder=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("core", type=Path)
    parser.add_argument("checksum")
    parser.add_argument("--child", choices=CASES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    wheel, core = args.wheel.absolute(), args.core.absolute()
    verify(wheel, args.checksum, "quillan", "0.11.1")
    verify(core, CORE_SHA, "pds-core", "0.6.9")
    if args.child:
        child(args.child, os.environ["Q426_TOKEN"])
        return
    with tempfile.TemporaryDirectory(prefix="q426-", dir=RUNTIME) as parent:
        stage = Path(parent)
        token = ""
        before: dict[str, str] = {}
        for case in CASES:
            if case != "restart":
                stage = Path(parent) / ("labrun-" + secrets.token_hex(8))
                stage.mkdir()
                (stage / "workspace").mkdir()
                (stage / "profile").mkdir()
                token = secrets.token_hex(32)
                (stage / ".synthetic-only").write_text(token, encoding="ascii")
            check_stage(stage, token)
            profile = stage / "profile"
            env = {
                k: v
                for k, v in os.environ.items()
                if k.upper()
                in {"PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT"}
            }
            for key in (
                "APPDATA",
                "LOCALAPPDATA",
                "USERPROFILE",
                "HOME",
                "XDG_CONFIG_HOME",
                "TMP",
                "TEMP",
                "TMPDIR",
            ):
                env[key] = str(profile)
            env.update(
                PDS_WORKSPACE_ROOT=str(stage / "workspace"),
                Q426_TOKEN=token,
                NO_COLOR="1",
            )
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(Path(__file__).resolve()),
                    str(wheel),
                    str(core),
                    args.checksum,
                    "--child",
                    case,
                ],
                env=env,
                cwd=profile,
                stdin=subprocess.DEVNULL,
                check=True,
                timeout=1200,
            )
            check_stage(stage, token)
            if case == "journey":
                before = inventory(stage / "workspace")
            if case == "restart":
                need(
                    before and inventory(stage / "workspace") == before,
                    "Restart changed workspace",
                )
    print("RECOVERY_CHECKS_PASS", sys.platform, args.checksum)


if __name__ == "__main__":
    run()
