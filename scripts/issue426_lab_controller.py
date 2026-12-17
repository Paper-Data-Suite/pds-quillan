"""Issue #426 B1b: authenticated lab preparation and bounded journey execution.

Development candidate only; Windows x64, exact previously accepted C1 wheel.
No production workspace, install, network, or release. The audit boundary is
application-level, not an OS sandbox. The preflight action exercises custody and guard canaries; batch runs all
six child processes on five separate marked clones.
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter
from contextlib import contextmanager
import ctypes
import hashlib
import importlib.metadata as metadata
import importlib.util
import json
import ntpath
import os
from pathlib import Path, PureWindowsPath
import re
import runpy
import secrets
import shutil
import stat
import subprocess
import sys
import sysconfig
import tempfile
from typing import Any

ROOT = Path("C:/Dev/PDS-Synthetic-Lab")
REPO = Path("C:/Dev/Python/Paper-Data-Suite/pds-quillan")
LAB_REPO = REPO.parent / "pds-synthetic-lab"
C1_STAGE = "q427-c1-84d7d4778251edc7"
C1_DRIVER = "00372aadc41296a9eae46da84c93eb389f7c6d4b1546d30a6292736ac69e7ca7"
WHEEL = "a99bb482ff55c2498c29075e67df21830b74ae38070c7fd1021840eb8bd43983"
APP_SOURCE = "f90ec4cd68ea0168f577c34b8884bf325ccd5f4c"
APP_TREE = "81a5953b27c6e939c97f8755223b868dfda913f6"
ADAPTER_SOURCE = "016d706f44d2c22bd43361768e2c1cbbff6ca0f2"
ADAPTER_TREE = "79cd262ccf9baeaa214743b9367c7d8b34aced3a"
ACTIONS = ("preflight", "journey", "ambiguous", "historical", "integrity", "restart")
LAB_SOURCE = "eeec1bb58befee39dc1495cc094f55e6524072eb"
LAB_ARCHIVE = "cf07e110191a597b8469dfdd6c5b39acca91546c9c249068f5dfab2779a00d10"
RUNTIME_ID = "starter-5c27866becadceac"
RECIPE = "quillan-recovery-15x45"
MARKER = ".pds-synthetic-lab.json"
PDFINFO = "8ec2033f36247092866c757137d8815ab834d228e8322c45a820a12e14002f20"
OLD = ROOT / "artifacts" / "q427-b2-1737c7091973173c"
RUNTIME = OLD / "candidate-runtime"


def need(condition: object, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def plain(path: Path, directory: bool = True) -> None:
    need(path.is_absolute() and ".." not in path.parts, "Noncanonical path")
    for entry in (*reversed(path.parents), path):
        info = entry.lstat()
        need(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
             "Link or reparse point refused")
        if entry == path and not directory:
            need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Unsafe file")
        else:
            need(stat.S_ISDIR(info.st_mode), "Unsafe directory")
    need(path.resolve(strict=True) == path, "Resolved identity mismatch")


def digest(path: Path) -> str:
    plain(path, False)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def file_inventory(root: Path) -> dict[str, str]:
    """Snapshot only one already authenticated lab archive."""
    plain(root)
    result: dict[str, str] = {}
    for directory, dirs, names in os.walk(root, followlinks=False):
        base = Path(directory)
        for name in dirs:
            plain(base / name)
        for name in names:
            file = base / name
            result[file.relative_to(root).as_posix()] = digest(file)
    return result


def inventory_digest(root: Path) -> str:
    value = json.dumps(file_inventory(root), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    plain(path, False)
    value = json.loads(path.read_text(encoding="utf-8"))
    need(isinstance(value, dict), "Expected receipt object")
    return dict(value)


def authenticated_c1() -> dict[str, Any]:
    path = ROOT / "artifacts" / C1_STAGE / "driver.py"
    need(digest(path) == C1_DRIVER, "C1 driver mismatch")
    receipt = read_json(ROOT / "receipts" / (C1_STAGE + ".json"))
    for key, expected in {
        "status": "QUILLAN_427_C1_PASS", "stage": C1_STAGE, "source": APP_SOURCE,
        "tree": APP_TREE, "wheel_sha256": WHEEL, "driver_sha256": C1_DRIVER,
        "lab_commit": LAB_SOURCE,
    }.items():
        need(receipt.get(key) == expected, "C1 receipt identity mismatch: " + key)
    for key in ("baseline_unchanged", "candidate_runtime_unchanged", "official_runtime_unchanged",
                "prior_receipts_unchanged", "wheels_unchanged", "clones_unchanged",
                "source_archives_unchanged", "dependency_bytes_match"):
        need(receipt.get(key) is True, "C1 custody mismatch: " + key)
    for label, row in receipt["checks"].items():
        need(re.fullmatch(r"[a-z0-9_]+", label) and row["exit"] == 0, "C1 check mismatch")
        need(digest(path.parent / (label + ".log")) == row["log_sha256"], "C1 log mismatch")
    return runpy.run_path(str(path))


def ambiguous_windows_path(raw: str) -> bool:
    """Classify raw names before Win32 abspath can normalize a device alias."""
    path = PureWindowsPath(raw)
    # Check the original spelling, including relative single-component names.
    # is_reserved() alone checks only the final component.
    if (not raw or raw.startswith(("\\\\", "//")) or
            (path.drive and not path.is_absolute()) or
            (path.root and not path.drive)):
        return True
    components = path.parts[1:] if path.anchor else path.parts
    return any(
        part == ".." or PureWindowsPath(part).is_reserved() or
        ":" in part or any(char in part for char in '<>"|?*') or
        part.endswith((" ", ".")) or any(ord(char) < 32 for char in part)
        for part in components
    )


class GuardStop(BaseException):
    """Do not let ordinary application exception handlers swallow a refusal."""


class MutationGuard:
    """Lexical scope plus ordinary-file ancestry checks for audited operations."""

    def __init__(self, workspace: Path, profile: Path, stage: Path, fd_path: Any):
        self.workspace = workspace
        self.profile = profile
        self.read_roots = (workspace, profile, stage, Path(sys.prefix), Path(sys.base_prefix))
        self.write_roots = (workspace, profile)
        self.marker = workspace / MARKER
        self.control_files = (ROOT / MARKER, ROOT / "receipts" / (workspace.name + "-prepared.json"))
        self.fd_path = fd_path
        self.events: Counter[str] = Counter()
        self.refusals: list[str] = []
        self.active = False
        self.spawn: list[str] | None = None
        self.spawn_cwd: Path | None = None
        self.dependency_init: DependencyInitialization | None = None

    def deny(self, event: str) -> None:
        self.refusals.append(event)
        raise GuardStop(event)

    def check_path(self, raw: Any, write: bool = False) -> Path:
        if isinstance(raw, int):
            # Anonymous pipe descriptors are opened by Popen, not arbitrary
            # application code. File descriptors must resolve to a guarded path.
            raw = self.fd_path(raw)
            if raw is None:
                self.deny("unresolved_descriptor")
        try:
            spelling = os.fsdecode(raw if raw is not None else ".")
            if ambiguous_windows_path(spelling):
                self.deny("ambiguous_windows_path")
            path = Path(os.path.abspath(spelling))
            # Defense in depth: normalization must not introduce an alias.
            if ambiguous_windows_path(str(path)):
                self.deny("ambiguous_windows_path")
        except (ValueError, TypeError, OSError):
            self.deny("uninterpretable_path")
            raise AssertionError("unreachable")
        roots = self.write_roots if write else self.read_roots
        if not any(path.is_relative_to(root) for root in roots) and not (not write and path in self.control_files):
            self.deny("outside_write_scope" if write else "outside_read_scope")
        if write and (path == self.marker or path in roots):
            self.deny("protected_root_or_marker")
        # Examine only ancestors of an already allowlisted path. No link,
        # junction, hard-linked file, device, or unexpected object is accepted.
        for entry in (*reversed(path.parents), path):
            try:
                info = entry.lstat()
            except FileNotFoundError:
                continue
            except OSError:
                self.deny("ancestry_unavailable")
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                self.deny("redirected_path")
            if not stat.S_ISDIR(info.st_mode) and not (
                entry == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            ):
                self.deny("unsafe_path_kind")
        return path

    def hook(self, event: str, args: tuple[Any, ...]) -> None:
        if not self.active:
            return
        if event in {"os.putenv", "os.unsetenv", "os.add_dll_directory"}:
            if self.dependency_init is not None and self.dependency_init.permit(event, args):
                self.events["dependency_" + event] += 1
                return
            self.deny(event)
        if event == "subprocess.Popen":
            executable, argv, cwd, env = args
            expected = self.spawn
            if (expected is None or executable != expected[0] or
                argv not in (expected, subprocess.list2cmdline(expected)) or
                cwd != str(self.spawn_cwd) or env != os.environ.copy()):
                self.deny("unapproved_subprocess")
            self.events["native_spawn"] += 1
            return
        if event == "open":
            raw, mode, flags = args
            if isinstance(raw, int) and self.spawn is not None:
                frame = sys._getframe(1)
                while frame:
                    if frame.f_globals.get("__name__") == "subprocess" and frame.f_code.co_name == "__init__":
                        return
                    frame = frame.f_back
            mask = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC | os.O_EXCL
            write = ((isinstance(mode, str) and any(c in mode for c in "wax+")) or
                     (isinstance(flags, int) and bool(flags & mask)))
            self.check_path(raw, write)
            self.events["write_open" if write else "read_open"] += 1
            return
        if event in {"os.listdir", "os.scandir"}:
            self.check_path(args[0])
            return
        if event in {"os.rename", "shutil.move", "shutil.copyfile", "shutil.copymode", "shutil.copystat"}:
            if event == "os.rename" and any(fd not in (None, -1) for fd in args[2:]):
                self.deny("relative_descriptor_rename")
            self.check_path(args[0], event in {"os.rename", "shutil.move"})
            self.check_path(args[1], True)
            self.events[event] += 1
            return
        if event in {"os.mkdir", "os.remove", "os.rmdir", "os.chmod", "os.utime", "os.truncate",
                     "tempfile.mkstemp", "tempfile.mkdtemp", "shutil.rmtree"}:
            if event in {"os.mkdir", "os.remove", "os.rmdir", "os.chmod", "os.utime", "shutil.rmtree"}:
                if args[-1] not in (None, -1):
                    self.deny("relative_descriptor_mutation")
            if event == "os.mkdir":
                spelling = os.fsdecode(args[0])
                if ambiguous_windows_path(spelling):
                    self.deny("ambiguous_windows_path")
                candidate = Path(os.path.abspath(spelling))
                if candidate in self.write_roots:
                    # ensure_workspace_root may call mkdir(exist_ok=True).
                    # Only an already present, ordinary exact root is allowed.
                    plain(candidate)
                    self.events["existing_root_mkdir"] += 1
                    return
            self.check_path(args[0], True)
            self.events[event] += 1
            return
        if event in {"os.link", "os.symlink", "os.chown", "os.chdir", "os.system", "os.startfile",
                     "os.startfile/2", "os.exec", "os.spawn", "os.posix_spawn", "os.fork",
                     "os.putenv", "os.unsetenv", "socket.connect", "socket.bind", "socket.getaddrinfo",
                     "winreg.CreateKey", "winreg.SetValue", "winreg.DeleteKey", "winreg.DeleteValue"}:
            self.deny(event)


def verify_dependency(distribution: str, module: str) -> tuple[Path, dict[str, Any]]:
    """Verify installed native loader payload against the installed RECORD."""
    dist = metadata.distribution(distribution)
    spec = importlib.util.find_spec(module)
    need(spec is not None and spec.origin is not None, "Missing dependency: " + distribution)
    origin = Path(spec.origin)
    need(origin.is_absolute() and origin.is_relative_to(RUNTIME / "Lib" / "site-packages"),
         "Dependency origin outside candidate runtime")
    owned: set[Path] = set()
    checked = 0
    native_dirs: set[Path] = set()
    native_files: dict[str, str] = {}
    for entry in dist.files or ():
        path = Path(os.path.abspath(dist.locate_file(entry)))
        need(path.is_relative_to(RUNTIME), "Dependency RECORD outside candidate runtime")
        plain(path, False)
        owned.add(path)
        if entry.hash is not None:
            need(entry.hash.mode == "sha256", "Unexpected dependency RECORD digest algorithm")
            expected = base64.urlsafe_b64decode(entry.hash.value + "=" * (-len(entry.hash.value) % 4)).hex()
            need(digest(path) == expected, "Dependency RECORD digest mismatch: " + distribution)
            checked += 1
            if path.suffix.lower() in {".dll", ".pyd"}:
                native_dirs.add(path.parent)
                native_files[str(path.relative_to(RUNTIME))] = expected
    need(origin in owned and checked > 0 and native_dirs, "Dependency loader ownership mismatch")
    return origin, {"distribution":distribution,"version":dist.version,
                    "record_hashes_verified":checked,"loader_sha256":digest(origin),
                    "native_directories":sorted(str(path.relative_to(RUNTIME)) for path in native_dirs),
                    "native_files":native_files}


class DependencyInitialization:
    """Narrow, temporary native-loader exception; ordinary audit stays active."""

    BLAS_KEYS = frozenset({"OPENBLAS_MAIN_FREE", "GOTOBLAS_MAIN_FREE"})

    def __init__(
        self, guard: MutationGuard, numpy_loader: Path, cv2_loader: Path,
        numpy_record: dict[str, Any], cv2_record: dict[str, Any],
    ):
        self.guard = guard
        self.numpy_loader = numpy_loader
        self.numpy_root = numpy_loader.parent
        self.numpy_libs = self.numpy_root.parent / "numpy.libs"
        self.numpy_native_dirs = {RUNTIME / rel for rel in numpy_record["native_directories"]}
        self.cv2_native_dirs = {RUNTIME / rel for rel in cv2_record["native_directories"]}
        self.cv2_native_files = {RUNTIME / rel: sha for rel, sha in cv2_record["native_files"].items()}
        need(self.numpy_libs in self.numpy_native_dirs,
             "NumPy delvewheel directory lacks verified native RECORD payload")
        self.numpy_core = self.numpy_root / "_core" / "__init__.py"
        self.cv2_loader = cv2_loader
        self.original = os.environ.copy()
        self.original_import_path = list(sys.path)
        self.live_blas: set[str] = set()
        self.path_updated = False
        self.cv2_expected_path: str | None = None
        self.restoring_path = False
        self.events: list[str] = []
        self.dll_refusals: list[dict[str, object]] = []
        self.cv2_exclusions: Counter[str] = Counter()
        need("PATH" in self.original and not self.BLAS_KEYS.intersection(self.original),
             "Unexpected inherited dependency environment")
        plain(self.numpy_core, False)

    def caller(self, name: str, path: Path, function: str | None = None) -> bool:
        frame = sys._getframe(1)
        while frame:
            if (frame.f_globals.get("__name__") == name and
                    Path(frame.f_code.co_filename) == path and
                    (function is None or frame.f_code.co_name == function)):
                return True
            frame = frame.f_back
        return False

    def dll_path(self, value: str) -> bool:
        # Only ordinary existing directories beneath the authenticated runtime.
        # No newly granted search root, UNC, device, or redirected path.
        if ambiguous_windows_path(value):
            return False
        path = Path(value)
        if not path.is_absolute() or not path.is_relative_to(RUNTIME):
            return False
        try:
            plain(path)
        except (OSError, RuntimeError):
            return False
        return True

    def cv2_directory(self, value: str) -> Path | None:
        """Canonicalize only wheel-owned paths; never probe an excluded path."""
        raw = PureWindowsPath(value)
        runtime = PureWindowsPath(str(RUNTIME))
        if not raw.is_absolute() or not raw.is_relative_to(runtime):
            return None
        parts = raw.relative_to(runtime).parts
        depth = 0
        for part in parts:
            if part == "..":
                depth -= 1
            elif ambiguous_windows_path(part):
                return None
            else:
                depth += 1
            if depth < 0:
                return None
        target = Path(ntpath.normpath(value))
        if target not in self.cv2_native_dirs or not self.dll_path(str(target)):
            return None
        # Only inspect the raw ancestry after establishing exact target ownership.
        # A reparse point on a traversed prefix must not be normalized away.
        current = RUNTIME
        try:
            for part in parts:
                current = current.parent if part == ".." else current / part
                plain(current)
        except (OSError, RuntimeError):
            return None
        return target

    @contextmanager
    def cv2_loader_scope(self):
        """Constrain OpenCV's generated loader configuration in memory only."""
        original_add = os.add_dll_directory
        environ_type = type(os.environ)
        original_set = environ_type.__setitem__

        def add_directory(value):
            if not self.caller("cv2", self.cv2_loader, "bootstrap"):
                return original_add(value)
            target = self.cv2_directory(os.fsdecode(value))
            if target is None:
                self.cv2_exclusions["dll_directory"] += 1
                # OpenCV's loader explicitly catches OSError for unavailable
                # binary directories. Do not call the OS or probe this path.
                raise FileNotFoundError("Unverified OpenCV binary directory excluded")
            return original_add(str(target))

        def set_environment(environ, key, value):
            if (environ is os.environ and key.upper() == "PATH" and
                    self.caller("cv2", self.cv2_loader, "bootstrap")):
                original = self.original["PATH"]
                suffix = ";" + original
                need(isinstance(value, str) and value.endswith(suffix),
                     "Unexpected OpenCV PATH construction")
                approved = []
                for part in value[:-len(suffix)].split(";"):
                    target = self.cv2_directory(part)
                    if target is None:
                        self.cv2_exclusions["path_prefix"] += 1
                    elif str(target) not in approved:
                        approved.append(str(target))
                self.cv2_expected_path = ";".join([*approved, original])
                return original_set(environ, key, self.cv2_expected_path)
            return original_set(environ, key, value)

        os.add_dll_directory = add_directory
        environ_type.__setitem__ = set_environment
        try:
            yield
        finally:
            environ_type.__setitem__ = original_set
            os.add_dll_directory = original_add

    def dll_owner(self, name: str, path: Path, function: str, target: Path) -> str | None:
        """Bind a native search directory to the verified wheel and caller."""
        if (name == "numpy" and path == self.numpy_loader and
                function == "_delvewheel_patch_1_11_2" and
                target == self.numpy_libs and target in self.numpy_native_dirs):
            return "numpy_delvewheel"
        if (name.startswith("numpy.") and path.is_relative_to(self.numpy_root) and
                target in self.numpy_native_dirs):
            return "numpy_submodule"
        if (name == "cv2" and path == self.cv2_loader and function == "bootstrap" and
                target in self.cv2_native_dirs):
            return "opencv_bootstrap"
        return None

    def permit(self, event: str, args: tuple[Any, ...]) -> bool:
        if event == "os.add_dll_directory":
            target = Path(os.fsdecode(args[0]))
            valid = self.dll_path(str(target))
            callers: list[str] = []
            frame = sys._getframe(1)
            while frame:
                name = str(frame.f_globals.get("__name__", ""))
                path = Path(frame.f_code.co_filename)
                function = frame.f_code.co_name
                if name == "numpy" or name.startswith("numpy.") or name == "cv2":
                    callers.append(name + ":" + function)
                owner = self.dll_owner(name, path, function, target) if valid else None
                if owner is not None:
                    self.events.append("runtime_dll_directory:" + owner)
                    return True
                frame = frame.f_back
            # Do not emit an arbitrary external path. Report the exact relative
            # runtime target only if the spelling is ordinary and in scope.
            relative = (str(target.relative_to(RUNTIME)) if valid else None)
            self.dll_refusals.append({"runtime_target":relative,"callers":callers,
                                      "path_valid":valid})
            print("DLL_INITIALIZATION_REFUSED=" + json.dumps(self.dll_refusals[-1]), flush=True)
            return False
        key = os.fsdecode(args[0])
        value = os.fsdecode(args[1]) if event == "os.putenv" else None
        if key in self.BLAS_KEYS and self.caller("numpy._core", self.numpy_core):
            if event == "os.putenv" and value == "1" and key not in self.live_blas:
                self.live_blas.add(key)
            elif event == "os.unsetenv" and key in self.live_blas:
                self.live_blas.remove(key)
            else:
                return False
            self.events.append(event + ":" + key)
            return True
        if key.upper() == "PATH" and event == "os.putenv":
            original = self.original["PATH"]
            if self.restoring_path and self.path_updated and value == original:
                self.events.append("opencv_path_restored")
                return True
            if (not self.path_updated and self.caller("cv2", self.cv2_loader, "bootstrap") and
                    self.cv2_expected_path is not None and value == self.cv2_expected_path):
                self.path_updated = True
                self.events.append("opencv_verified_path_prefix")
                return True
        return False

    def initialize(self) -> dict[str, Any]:
        need(self.guard.dependency_init is None and self.guard.active, "Dependency phase not guarded")
        self.guard.dependency_init = self
        try:
            import numpy
            with self.cv2_loader_scope():
                import cv2
            need(Path(numpy.__file__) == self.numpy_root / "__init__.py" and
                 Path(cv2.__file__) == self.cv2_loader, "Native loader origin mismatch")
            need(not self.live_blas, "NumPy temporary environment not restored")
            if self.path_updated:
                self.restoring_path = True
                try:
                    os.environ["PATH"] = self.original["PATH"]
                finally:
                    self.restoring_path = False
            need(os.environ.copy() == self.original, "Dependency import changed child environment")
            need(sys.path == self.original_import_path, "Dependency import changed module search path")
            native = Path(cv2._native.__file__)
            need(native in self.cv2_native_files and native.suffix.lower() == ".pyd" and
                 digest(native) == self.cv2_native_files[native], "OpenCV native extension identity mismatch")
            # Exercise the loaded native extension after restoring PATH.
            image = numpy.zeros((4, 5, 3), dtype=numpy.uint8)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            need(gray.shape == (4, 5) and not gray.any(), "OpenCV native canary failed")
            return {"numpy":numpy.__version__,"opencv":cv2.__version__,
                    "opencv_native_canary":True,"opencv_excluded_search_entries":dict(self.cv2_exclusions),
                    "module_search_path_restored":True,"opencv_native_sha256":self.cv2_native_files[native],
                    "events":self.events,"environment_restored":True}
        finally:
            self.guard.dependency_init = None


def windows_descriptor_resolver() -> Any:
    import msvcrt

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    get_path = kernel.GetFinalPathNameByHandleW
    get_path.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32)
    get_path.restype = ctypes.c_uint32

    def resolve(fd: int) -> str | None:
        try:
            handle = msvcrt.get_osfhandle(fd)
            buffer = ctypes.create_unicode_buffer(32768)
            count = get_path(ctypes.c_void_p(handle), buffer, len(buffer), 0)
            if not 0 < count < len(buffer):
                return None
            value = buffer.value
            if value.startswith("\\\\?\\") and not value.startswith("\\\\?\\UNC\\"):
                value = value[4:]
            return value if Path(value).is_absolute() else None
        except (OSError, ValueError):
            return None
    return resolve


def guard_canaries(guard: MutationGuard, stage: Path) -> None:
    path = guard.profile / "guard-canary.txt"
    moved = guard.profile / "guard-canary-moved.txt"
    with path.open("x", encoding="utf-8") as stream:
        stream.write("fictional")
    need(path.read_text(encoding="utf-8") == "fictional", "Guard positive read")
    path.rename(moved)
    moved.unlink()
    # Real descriptor-backed atomic writer canary.
    fd, temporary = tempfile.mkstemp(dir=guard.profile)
    with os.fdopen(fd, "wb") as stream:
        stream.write(b"fictional atomic write")
    temporary_path = Path(temporary)
    need(temporary_path.read_bytes() == b"fictional atomic write", "Descriptor canary")
    temporary_path.unlink()
    guard.workspace.mkdir(exist_ok=True)
    for action, reason in (
        (lambda: (stage / "forbidden.txt").open("x"), "outside_write_scope"),
        (lambda: guard.marker.open("w"), "protected_root_or_marker"),
        (lambda: (guard.profile / "fake.txt:stream").open("x"), "ambiguous_windows_path"),
        (lambda: (guard.profile / "NUL").open("x"), "ambiguous_windows_path"),
        (lambda: guard.check_path(str(guard.profile / "CON.txt"), True), "ambiguous_windows_path"),
        (lambda: guard.check_path(str(guard.profile / "AUX" / "file.txt"), True), "ambiguous_windows_path"),
        (lambda: guard.check_path("NUL", True), "ambiguous_windows_path"),
        (lambda: guard.check_path(str(guard.profile / "sub" / ".." / "file.txt"), True), "ambiguous_windows_path"),
        (lambda: (stage.parent / "fictional-outside-scope.txt").open("rb"), "outside_read_scope"),
        (lambda: guard.hook("os.symlink", ("a", "b", -1)), "os.symlink"),
        (lambda: guard.hook("subprocess.Popen", ("not-approved", [], None, {})), "unapproved_subprocess"),
        (lambda: guard.hook("os.putenv", ("PDS_WORKSPACE_ROOT", "forbidden")), "os.putenv"),
        (lambda: guard.hook("os.unsetenv", ("PATH",)), "os.unsetenv"),
        (lambda: guard.hook("os.add_dll_directory", (str(guard.profile),)), "os.add_dll_directory"),
    ):
        try:
            action()
        except GuardStop as exc:
            need(str(exc) == reason, f"Unexpected guard refusal: expected {reason}, got {exc}")
        else:
            raise RuntimeError("Guard canary failed to refuse")
    need(len(guard.refusals) == 14, "Guard refusal count")
    print("GUARD_CANARIES_PASS=14", flush=True)
    guard.refusals.clear()
    guard.events.clear()


@contextmanager
def pdf_scope(guard: MutationGuard, pdfinfo: Path, pdftoppm: Path):
    """Permit only pdf2image's two reviewed tools, one-page stdout rasterization."""
    import pdf2image
    import pdf2image.pdf2image as impl

    scratch = guard.profile / ("pdf-scratch-" + secrets.token_hex(8))
    scratch.mkdir()
    prior_temp = tempfile.tempdir
    original = impl.Popen
    original_info = impl.pdfinfo_from_bytes
    original_convert = impl.convert_from_bytes
    active = False
    active_digest: str | None = None
    active_page: int | None = None

    def checked_spawn(argv: list[str], **kwargs: Any) -> Any:
        need(active and type(argv) is list and argv, "Unscoped PDF spawn")
        tool = Path(argv[0])
        need(tool in (pdfinfo, pdftoppm), "Unexpected PDF executable")
        rest = argv[1:]
        if tool == pdfinfo:
            need(len(rest) == 1, "Unexpected pdfinfo options")
            path = guard.check_path(rest[0])
            need(path.parent == scratch and path.is_file() and digest(path) == active_digest,
                 "pdfinfo input identity mismatch")
        elif rest != ["-v"]:
            # pdf2image 1.17.1 default single-page PPM to stdout: no output path.
            need(len(rest) == 7 and rest[0:2] == ["-r", "200"] and
                 rest[3] == "-f" and rest[5] == "-l" and rest[4] == rest[6] and
                 re.fullmatch(r"[1-9][0-9]*", rest[4]) and int(rest[4]) == active_page,
                 "Unexpected raster arguments")
            path = guard.check_path(rest[2])
            need(path.parent == scratch and path.is_file() and digest(path) == active_digest,
                 "Raster input identity mismatch")
        need(set(kwargs) <= {"env", "stdout", "stderr", "startupinfo"} and
             kwargs.get("stdout") == subprocess.PIPE and kwargs.get("stderr") == subprocess.PIPE,
             "Unexpected PDF subprocess options")
        need(guard.spawn is None, "Nested PDF spawn")
        guard.spawn, guard.spawn_cwd = argv, scratch
        try:
            return original(argv, executable=str(tool), cwd=str(scratch),
                            env=os.environ.copy(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            startupinfo=kwargs.get("startupinfo"))
        finally:
            guard.spawn, guard.spawn_cwd = None, None

    def invoke(fn: Any, data: bytes, **kwargs: Any) -> Any:
        nonlocal active, active_digest, active_page
        need(not active and type(data) is bytes and not any(scratch.iterdir()), "PDF scratch not fresh")
        active = True
        active_digest = hashlib.sha256(data).hexdigest()
        active_page = kwargs.get("first_page")
        tempfile.tempdir = str(scratch)
        try:
            return fn(data, poppler_path=str(pdfinfo.parent), timeout=120, **kwargs)
        finally:
            tempfile.tempdir = prior_temp
            active = False
            active_digest = None
            active_page = None
            if not guard.refusals:
                need(not any(scratch.iterdir()), "PDF scratch residue")

    def info(data: bytes) -> Any:
        return invoke(original_info, data)

    def convert(data: bytes, *, first_page: int, last_page: int) -> Any:
        need(type(first_page) is int and first_page == last_page and first_page > 0,
             "Only one explicit physical page permitted")
        return invoke(original_convert, data, first_page=first_page, last_page=last_page)

    impl.Popen = checked_spawn
    impl.pdfinfo_from_bytes = pdf2image.pdfinfo_from_bytes = info
    impl.convert_from_bytes = pdf2image.convert_from_bytes = convert
    try:
        yield info, convert, scratch
    finally:
        impl.Popen = original
        impl.pdfinfo_from_bytes = pdf2image.pdfinfo_from_bytes = original_info
        impl.convert_from_bytes = pdf2image.convert_from_bytes = original_convert
        tempfile.tempdir = prior_temp


def child(stage: Path, run: str, action: str) -> None:
    plain(stage)
    need(stage.parent == ROOT / "artifacts" and re.fullmatch(r"q426-b1b-[0-9a-f]{16}", stage.name),
         "Unexpected stage")
    need(re.fullmatch(r"labrun-[0-9a-f]{16}", run), "Invalid run identity")
    # Bind archives and action before running any archived Python.
    need(action in ACTIONS, "Invalid child action")
    binding = read_json(stage / (action + "-binding.json"))
    receipt_path = ROOT / "receipts" / (run + "-prepared.json")
    need(binding == {
        "stage": stage.name, "run": run, "action": action,
        "restart_snapshot_sha256": (digest(stage / "restart-inventory.json") if action == "restart" else None),
        "positive_receipt_sha256": (digest(stage / "journey-child.json") if action == "restart" else None),
        "controller_sha256": digest(Path(__file__).resolve()),
        "prepared_receipt_sha256": digest(receipt_path),
        "lab_inventory_digest": inventory_digest(stage / "lab"),
        "adapter_inventory_digest": inventory_digest(stage / "adapter"),
    }, "Controller binding changed")
    c = authenticated_c1()
    lab = runpy.run_path(str(stage / "lab" / "scripts" / "lab_fixture.py"))
    plan = read_json(receipt_path)
    workspace, profile = ROOT / "workspaces" / run, ROOT / "profiles" / run
    def check() -> None:
        need(re.fullmatch(r"labrun-[0-9a-f]{16}", run) and
             plan["run"] == run and plan["recipe"] == RECIPE and
             plan["runtime_id"] == RUNTIME_ID and plan["fixture_id"] is None and
             plan["initial_inventory"] == {} and plan["status"] == "PREPARED_NOT_EXECUTED",
             "Not a prepared empty recipe target")
        lab["guard"](ROOT, workspace, run, "clone")
        need(plan["workspace"] == str(workspace) and plan["profile"] == str(profile) and
             Path.cwd() == profile and os.environ.get("PDS_WORKSPACE_ROOT") == str(workspace),
             "Workspace/profile mismatch")
        for key in lab["PROFILE_KEYS"]:
            expected = profile / key.lower()
            plain(expected)
            need(os.environ.get(key) == str(expected), "Profile variable mismatch")
        need(Path(sys.prefix).resolve() == RUNTIME and sys.prefix != sys.base_prefix and
             sys.flags.isolated and sys.flags.dont_write_bytecode and
             sysconfig.get_platform() == "win-amd64" and sys.version_info[:3] == (3, 11, 9) and
             not any(key in os.environ for key in ("PYTHONHOME", "PYTHONPATH")),
             "Unexpected interpreter or import authority")
    check()
    expected_inventory = read_json(stage / "restart-inventory.json") if action == "restart" else {}
    need(lab["inventory"](workspace) == expected_inventory, "Prepared clone state mismatch")
    # Exact installed module ownership and RECORD verification; no source overlay.
    packages, point = c["verify_measure_packages"](lab, RUNTIME, "candidate")
    numpy_loader, numpy_record = verify_dependency("numpy", "numpy")
    cv2_loader, cv2_record = verify_dependency("opencv-python", "cv2")
    need(numpy_record["version"] == "2.4.6" and cv2_record["version"] == "5.1.0.95",
         "Native dependency versions differ from B2")
    need(not any(name == "quillan" or name.startswith("quillan.") or
                 name == "pds_core" or name.startswith("pds_core.") for name in sys.modules),
         "Application imported before guard")
    adapter_path = stage / "adapter" / "scripts" / "issue426_recovery_journey.py"
    plain(adapter_path, False)
    for name in ("issue426_recovery_journey.py","issue426_recovery_checks.py",
                 "verify_installed_issue419_recovery.py"):
        file = adapter_path.with_name(name)
        plain(file, False)
        compile(file.read_bytes(), str(file), "exec")
    adapter = runpy.run_path(str(adapter_path))
    checks = runpy.run_path(str(adapter_path.with_name("issue426_recovery_checks.py")))
    positive = read_json(stage / "journey-child.json") if action == "restart" else None
    tool = shutil.which("pdfinfo.exe")
    raster = shutil.which("pdftoppm.exe")
    need(tool and raster, "Missing Poppler tools")
    info_path, raster_path = Path(str(tool)).absolute(), Path(str(raster)).absolute()
    need(info_path.parent == raster_path.parent and
         not any(part.lower().startswith(("onedrive", "dropbox")) for part in info_path.parts) and
         not info_path.is_relative_to(ROOT) and digest(info_path) == PDFINFO,
         "Unexpected pdfinfo identity or raster tool family")
    raster_sha = digest(raster_path)
    need(metadata.version("pdf2image") == "1.17.1", "PDF wrapper version mismatch")
    import platform
    platform.system()  # prewarm OS version lookup before process restrictions
    # Import reviewed optional wrapper before activating guard, but no PDS module.
    import pdf2image  # noqa: F401
    guard = MutationGuard(workspace, profile, stage, windows_descriptor_resolver())
    sys.addaudithook(guard.hook)
    guard.active = True
    result: dict[str, Any] = {"run":run, "action":action, "status":"BLOCKED", "packages":packages}
    try:
        guard_canaries(guard, stage)
        # Authenticate and exercise native dependencies in every child, including
        # J0, before allowing application imports or workspace mutations.
        guard.write_roots = (profile,)
        result["native_dependency_records"] = [numpy_record, cv2_record]
        initializer = DependencyInitialization(guard, numpy_loader, cv2_loader, numpy_record, cv2_record)
        print("NATIVE_DEPENDENCY_INITIALIZATION_START", flush=True)
        try:
            result["dependency_initialization"] = initializer.initialize()
        finally:
            result["dependency_initialization_events"] = list(initializer.events)
            result["dependency_dll_refusals"] = list(initializer.dll_refusals)
            result["opencv_excluded_search_entries"] = dict(initializer.cv2_exclusions)
            print("OPENCV_EXCLUDED_SEARCH_ENTRIES=" + json.dumps(dict(initializer.cv2_exclusions)), flush=True)
        need(not guard.refusals and guard.dependency_init is None, "Dependency initialization guard failure")
        need(lab["inventory"](workspace) == expected_inventory, "Dependency initialization changed clone")
        print("NATIVE_DEPENDENCY_INITIALIZATION_PASS", flush=True)
        if action not in {"preflight","restart"}:
            guard.write_roots = (workspace, profile)
        with pdf_scope(guard, info_path, raster_path) as (info, convert, scratch):
            data = c["fictional_pdf"]()
            need(info(data)["Pages"] == 1, "PDF count canary")
            images = convert(data, first_page=1, last_page=1)
            need(len(images) == 1 and images[0].width > 0 and images[0].height > 0, "Raster canary")
            need(not any(scratch.iterdir()) and not guard.refusals, "PDF canary custody")
            from pds_core.workspace import resolve_workspace_root
            need(resolve_workspace_root() == workspace, "Core effective root mismatch")
            result["pdf_canary"] = {"pages":1,"images":1,"pdftoppm_sha256":raster_sha}
            scope = adapter["JourneyScope"](run, workspace, profile, RUNTIME, check,
                lab["inventory"], lambda p: plain(p, False))
            if action == "journey":
                result["journey"] = adapter["run_journey"](scope)
            elif action in {"ambiguous","historical","integrity"}:
                result["negative"] = checks["negative"](scope, action,
                    adapter_path.with_name("verify_installed_issue419_recovery.py"))
            elif action == "restart":
                need(positive is not None and positive["status"] == "CHILD_PASS" and
                     positive["run"] == run, "Positive receipt mismatch")
                result["restart"] = checks["restart_readback"](scope, positive["journey"], point)
                need(lab["inventory"](workspace) == expected_inventory, "Restart changed clone")
            else:
                need(lab["inventory"](workspace) == {}, "Preflight changed clone")
        need(not guard.refusals, "Audited refusal")
        result["status"] = "CHILD_PASS"
    finally:
        guard.active = False
        result["audit_events"] = dict(guard.events)
        result["audit_refusals"] = guard.refusals
        result["pdf_tool_unchanged"] = digest(info_path) == PDFINFO and digest(raster_path) == raster_sha
        result["marker_unchanged"] = read_json(workspace / MARKER) == lab["marker"]("clone", run)
        lab["write_new"](stage / (action + "-child.json"), result)


def controller(batch: bool) -> None:
    need(os.name == "nt" and sysconfig.get_platform() == "win-amd64" and
         sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3] == (3, 11, 9),
         "Use native standalone Windows x64 Python 3.11.9 -I -B")
    plain(ROOT)
    need(read_json(ROOT / MARKER) == {"family":"pds-synthetic-lab-v1","schema":1,"role":"lab"},
         "Lab marker mismatch")
    c = authenticated_c1()
    git = shutil.which("git")
    need(git, "Git unavailable")
    stage = ROOT / "artifacts" / ("q426-b1b-" + secrets.token_hex(8))
    plain(stage.parent)
    stage.mkdir()
    need(c["git_archive"](git, LAB_REPO, LAB_SOURCE, stage / "lab", ["scripts","manifests"]) == LAB_ARCHIVE,
         "Lab archive mismatch")
    lab = runpy.run_path(str(stage / "lab" / "scripts" / "lab_fixture.py"))
    prior, wheel, prior_sha = c["prior_receipt"](lab, OLD)
    _, r1_sha = c["prior_r1_receipt"](lab, prior, prior_sha)
    full_sha = c["prior_full_receipt"](lab, prior, r1_sha)
    split_sha = c["split_receipt"](lab, prior_sha, r1_sha, full_sha)
    need(digest(wheel) == WHEEL, "Candidate wheel mismatch")
    print("PRIOR_C1_B2_EVIDENCE_PASS", flush=True)
    c["git_archive"](git, REPO, APP_SOURCE, stage / "application", ["quillan"])
    need(c["wheel_source_comparison"](wheel, stage / "application")["exact_packaged_byte_parity"],
         "Wheel source mismatch")
    c["git_archive"](git, REPO, ADAPTER_SOURCE, stage / "adapter", ["scripts"])
    # The archive helper verifies the application tree; explicitly verify this
    # separate qualification source tree as well, using only the Git object DB.
    git_env = {k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT","WINDIR","PATH","PATHEXT","COMSPEC"}}
    git_env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_OPTIONAL_LOCKS="0",GIT_TERMINAL_PROMPT="0")
    actual = subprocess.run([git,"-C",str(REPO),"rev-parse",ADAPTER_SOURCE+"^{tree}"],
                            env=git_env, check=True, capture_output=True, text=True, timeout=120)
    need(actual.stdout.strip() == ADAPTER_TREE, "Adapter tree mismatch")
    script = stage / "controller.py"
    shutil.copyfile(Path(__file__).resolve(), script)
    baseline, _, starter = lab["R"]["registered_source"]()
    lab["R"]["check_baseline"](baseline, starter["baseline_inventory"])
    prior_baseline_runtime = ROOT / "artifacts" / C1_STAGE / "baseline-runtime"
    deps = c["non_quillan"](lab, RUNTIME / "Lib" / "site-packages")
    need(c["non_quillan"](lab, prior_baseline_runtime / "Lib" / "site-packages") == deps,
         "Candidate dependency bytes differ from C1 comparator")
    protected = (RUNTIME, prior_baseline_runtime, ROOT / "runtime" / RUNTIME_ID, stage / "lab",
                 stage / "application", stage / "adapter")
    before = [lab["inventory"](p) for p in protected]
    fixture_id = c["FIXTURE"]
    fixture = ROOT / "baseline" / fixture_id
    fixture_receipt = read_json(ROOT / "receipts" / (fixture_id + ".json"))
    need(lab["inventory"](fixture) == fixture_receipt["baseline_inventory"] and
         read_json(fixture / MARKER) == lab["marker"]("baseline", fixture_id),
         "Prior named fixture custody")
    prior_files = {ROOT / "receipts" / (ident + ".json"):digest(ROOT / "receipts" / (ident + ".json"))
                   for ident in (c["OLD_STAGE"],c["R1_STAGE"],c["FULL_STAGE"],c["SPLIT_STAGE"],C1_STAGE)}
    python = RUNTIME / "Scripts" / "python.exe"
    plain(python, False)
    report: dict[str, Any] = {"status":"BLOCKED","stage":stage.name,
        "wheel_sha256":WHEEL,"prior_split_receipt_sha256":split_sha,"children":{}}
    bindings: dict[str, dict[str, Any]] = {}
    snapshots: dict[str, dict[str, str]] = {}
    plans: dict[str, tuple[Any, Any]] = {}
    def prepare() -> tuple[Any, Any]:
        plan, env = lab["prepare_run"](RECIPE, RUNTIME_ID)
        env.update(PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                   PIP_CONFIG_FILE=os.devnull, PYTHONDONTWRITEBYTECODE="1")
        plans[plan["run"]] = (plan, env)
        return plan, env

    def execute(action: str, plan: Any, env: Any) -> dict[str, Any]:
        run = plan["run"]
        prepared = ROOT / "receipts" / (run + "-prepared.json")
        binding = {"stage":stage.name,"run":run,"action":action,
                   "restart_snapshot_sha256":digest(stage / "restart-inventory.json") if action == "restart" else None,
                   "positive_receipt_sha256":digest(stage / "journey-child.json") if action == "restart" else None,
                   "controller_sha256":digest(script),"prepared_receipt_sha256":digest(prepared),
                   "lab_inventory_digest":inventory_digest(stage / "lab"),
                   "adapter_inventory_digest":inventory_digest(stage / "adapter")}
        lab["write_new"](stage / (action + "-binding.json"), binding)
        bindings[action] = binding
        print("=== " + action + " ===", flush=True)
        proc = subprocess.run([str(python), "-I", "-B", str(script), "_child", str(stage), run, action],
                              cwd=plan["profile"], env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=3600)
        log = stage / (action + ".log")
        with log.open("xb") as stream:
            stream.write(proc.stdout)
        entry: dict[str, Any] = {"run":run,"exit":proc.returncode,"log_sha256":digest(log)}
        report["children"][action] = entry
        if proc.returncode != 0:
            print("CHILD_BLOCKED_LOG=" + str(log), flush=True)
            print(proc.stdout.decode("utf-8",errors="replace")[-6000:], flush=True)
        need(proc.returncode == 0, action + " blocked; retain log")
        result = read_json(stage / (action + "-child.json"))
        entry["receipt_sha256"] = digest(stage / (action + "-child.json"))
        entry["receipt"] = result
        need(result["status"] == "CHILD_PASS" and result["action"] == action and result["run"] == run and
             not result["audit_refusals"] and result["pdf_tool_unchanged"] and result["marker_unchanged"] and
             result["dependency_initialization"]["environment_restored"],
             "Child receipt mismatch")
        workspace = Path(plan["workspace"])
        snapshots[run] = lab["inventory"](workspace)
        print("CHILD_PASS=" + action, flush=True)
        return result

    try:
        plan, env = prepare()
        execute("preflight", plan, env)
        need(snapshots[plan["run"]] == {}, "Preflight clone changed")
        print("J0_GUARD_AND_INSTALLED_PROVENANCE_PASS", flush=True)
        if batch:
            plan, env = prepare()
            positive = execute("journey", plan, env)
            need(positive["journey"]["status"] == "J1_J2_J4_ADAPTER_PASS", "Journey incomplete")
            snapshot = dict(snapshots[plan["run"]])
            lab["write_new"](stage / "restart-inventory.json", snapshot)
            restart = execute("restart", plan, env)
            need(restart["restart"]["status"] == "RESTART_READBACK_PASS" and
                 snapshots[plan["run"]] == snapshot, "Restart did not preserve positive clone")
            for case in ("ambiguous","historical","integrity"):
                neg, nenv = prepare()
                result = execute(case, neg, nenv)
                need(result["negative"]["case"] == case, "Negative-case identity mismatch")
            need(len(plans) == 5 and len(report["children"]) == 6, "Batch coverage mismatch")
            report["status"] = "QUILLAN_426_B1_BATCH_PASS"
        else:
            report["status"] = "QUILLAN_426_B1B_J0_PASS"
    finally:
        try:
            lab["R"]["check_baseline"](baseline, starter["baseline_inventory"])
            report["protected_inventories_unchanged"] = all(
                lab["inventory"](p) == snapshot for p, snapshot in zip(protected, before, strict=True))
            report["named_fixture_unchanged"] = (lab["inventory"](fixture) == fixture_receipt["baseline_inventory"]
                    and read_json(fixture / MARKER) == lab["marker"]("baseline", fixture_id))
            report["wheel_unchanged"] = digest(wheel) == WHEEL
            report["prior_receipts_unchanged"] = all(digest(p)==v for p,v in prior_files.items())
            report["bindings_unchanged"] = all(
                read_json(stage / (action+"-binding.json")) == binding and
                digest(ROOT / "receipts" / (binding["run"]+"-prepared.json")) == binding["prepared_receipt_sha256"] and
                digest(script) == binding["controller_sha256"] and
                (action != "restart" or (digest(stage / "restart-inventory.json") == binding["restart_snapshot_sha256"]
                    and digest(stage / "journey-child.json") == binding["positive_receipt_sha256"]))
                for action,binding in bindings.items())
            report["completed_clones_preserved"] = all(
                lab["inventory"](ROOT / "workspaces" / run) == snapshot and
                read_json(ROOT / "workspaces" / run / MARKER) == lab["marker"]("clone", run)
                for run,snapshot in snapshots.items())
            need(all(report[k] for k in ("protected_inventories_unchanged","named_fixture_unchanged",
                 "wheel_unchanged","prior_receipts_unchanged","bindings_unchanged",
                 "completed_clones_preserved")), "Custody mismatch")
        except BaseException:
            report["status"] = "BLOCKED"
            raise
        finally:
            lab["write_new"](ROOT / "receipts" / (stage.name + ".json"), report)
            print("RECEIPT=" + str(ROOT / "receipts" / (stage.name + ".json")), flush=True)
            print("FINAL_STATUS=" + report["status"], flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preflight", "batch", "_child"))
    parser.add_argument("child_args", nargs="*")
    args = parser.parse_args()
    if args.action == "_child":
        need(len(args.child_args) == 3 and args.child_args[2] in ACTIONS,
             "Invalid child invocation")
        child(Path(args.child_args[0]), args.child_args[1], args.child_args[2])
    else:
        need(not args.child_args, "Unexpected arguments")
        controller(args.action == "batch")


if __name__ == "__main__":
    main()
