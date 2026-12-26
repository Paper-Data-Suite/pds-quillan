"""Contract tests for exact known-release PDS Core wheel authentication."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import importlib.metadata as importlib_metadata
from pathlib import Path
import sys
from types import SimpleNamespace
import zipfile

import pytest

from scripts.verify_core_wheel import (
    AUTHORITATIVE_CORE_FILENAME,
    AUTHORITATIVE_CORE_SHA256,
    CORE_062_FILENAME,
    CORE_062_SHA256,
    CORE_063_FILENAME,
    CORE_063_SHA256,
    CORE_064_FILENAME,
    CORE_064_SHA256,
    CORE_065_FILENAME,
    CORE_065_SHA256,
    CORE_067_FILENAME,
    CORE_067_SHA256,
    CORE_WHEEL_CONTRACTS,
    CoreWheelContract,
    CoreWheelVerificationError,
    installed_core_identity,
    known_core_wheel_contract,
    verify_core_wheel,
)
import scripts.verify_core_wheel as verifier


def _wheel(
    root: Path,
    *,
    contract: CoreWheelContract = CoreWheelContract(),
    filename: str | None = None,
    distribution: str | None = None,
    version: str | None = None,
    include_metadata: bool = True,
) -> Path:
    selected_filename = filename or contract.filename
    selected_distribution = distribution or contract.distribution
    selected_version = version or contract.version
    path = root / selected_filename
    dist_info_version = selected_version.replace("-", "_")
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("pds_core/__init__.py", "")
        if include_metadata:
            archive.writestr(
                f"pds_core-{dist_info_version}.dist-info/METADATA",
                (
                    "Metadata-Version: 2.4\n"
                    f"Name: {selected_distribution}\n"
                    f"Version: {selected_version}\n"
                ),
            )
    return path


def _matching_contract(
    path: Path,
    base: CoreWheelContract = CoreWheelContract(),
) -> CoreWheelContract:
    return replace(base, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def test_known_contracts_pin_exact_released_assets() -> None:
    assert tuple(sorted(CORE_WHEEL_CONTRACTS)) == ("0.6.0", "0.6.2", "0.6.3", "0.6.4", "0.6.5", "0.6.7", "0.6.8", "0.6.9")

    historical = known_core_wheel_contract("0.6.0")
    assert historical.filename == AUTHORITATIVE_CORE_FILENAME
    assert historical.sha256 == AUTHORITATIVE_CORE_SHA256
    assert historical.version == "0.6.0"

    minimum = known_core_wheel_contract("0.6.2")
    assert minimum.filename == CORE_062_FILENAME
    assert minimum.sha256 == CORE_062_SHA256
    assert minimum.version == "0.6.2"

    current = known_core_wheel_contract("0.6.3")
    assert current.filename == CORE_063_FILENAME
    assert current.sha256 == CORE_063_SHA256
    assert current.version == "0.6.3"

    candidate = known_core_wheel_contract("0.6.4")
    assert candidate.filename == CORE_064_FILENAME
    assert candidate.sha256 == CORE_064_SHA256 == "48cea9317f2967bdc0f2d4c14349a56677c7c3f8211f0f33978ccb1a1c75859b"
    assert candidate.version == "0.6.4"

    latest = known_core_wheel_contract("0.6.5")
    assert latest.filename == CORE_065_FILENAME
    assert latest.sha256 == CORE_065_SHA256 == "9ace75f17b23b7f0ed6a709d531af5120db43d0325b4148d26f2d6ba1d4b3c18"
    assert latest.version == "0.6.5"

    teacher_experience = known_core_wheel_contract("0.6.7")
    assert teacher_experience.filename == CORE_067_FILENAME
    assert teacher_experience.sha256 == CORE_067_SHA256 == (
        "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd"
    )
    assert teacher_experience.version == "0.6.7"
    stable = known_core_wheel_contract("0.6.9")
    assert stable.filename == "pds_core-0.6.9-py3-none-any.whl"
    assert stable.version == "0.6.9"
    assert stable.sha256 == "1a0dd68593106c74a7dcb159cc642d424199f52708ea04385df129a430d3a9f4"


def test_unknown_release_contract_is_rejected() -> None:
    with pytest.raises(CoreWheelVerificationError, match="must be one of"):
        known_core_wheel_contract("0.6.1")


@pytest.mark.parametrize("version", ("0.6.0", "0.6.2", "0.6.3", "0.6.4", "0.6.5", "0.6.7", "0.6.8", "0.6.9"))
def test_correct_metadata_and_hash_contract_is_accepted(
    tmp_path: Path,
    version: str,
) -> None:
    contract = known_core_wheel_contract(version)
    wheel = _wheel(tmp_path, contract=contract)
    verified = verify_core_wheel(wheel, _matching_contract(wheel, contract))
    assert verified.filename == contract.filename
    assert verified.distribution == "pds-core"
    assert verified.version == version


def test_wrong_filename_is_rejected(tmp_path: Path) -> None:
    wheel = _wheel(tmp_path, filename="wrong.whl")
    with pytest.raises(CoreWheelVerificationError, match="filename"):
        verify_core_wheel(wheel, _matching_contract(wheel))


@pytest.mark.parametrize(
    ("field", "value", "message"),
    (("distribution", "not-core", "distribution"), ("version", "0.6.1", "version")),
)
def test_wrong_embedded_identity_is_rejected(
    tmp_path: Path, field: str, value: str, message: str
) -> None:
    options = {field: value}
    wheel = _wheel(tmp_path, **options)  # type: ignore[arg-type]
    with pytest.raises(CoreWheelVerificationError, match=message):
        verify_core_wheel(wheel, _matching_contract(wheel))


def test_wrong_hash_is_rejected(tmp_path: Path) -> None:
    wheel = _wheel(tmp_path)
    with pytest.raises(CoreWheelVerificationError, match="SHA-256"):
        verify_core_wheel(wheel, CoreWheelContract(sha256="0" * 64))


def test_063_wheel_cannot_authenticate_against_060_contract(tmp_path: Path) -> None:
    current = known_core_wheel_contract("0.6.3")
    wheel = _wheel(tmp_path, contract=current)
    with pytest.raises(CoreWheelVerificationError, match="filename"):
        verify_core_wheel(wheel, known_core_wheel_contract("0.6.0"))


def test_malformed_archive_is_rejected(tmp_path: Path) -> None:
    wheel = tmp_path / AUTHORITATIVE_CORE_FILENAME
    wheel.write_bytes(b"not a wheel")
    with pytest.raises(CoreWheelVerificationError, match="readable wheel archive"):
        verify_core_wheel(wheel, _matching_contract(wheel))


def test_missing_metadata_is_rejected(tmp_path: Path) -> None:
    wheel = _wheel(tmp_path, include_metadata=False)
    with pytest.raises(CoreWheelVerificationError, match="exactly one"):
        verify_core_wheel(wheel, _matching_contract(wheel))


def test_renaming_an_untrusted_wheel_does_not_authenticate_it(tmp_path: Path) -> None:
    wheel = _wheel(tmp_path, distribution="renamed-untrusted")
    with pytest.raises(CoreWheelVerificationError, match="SHA-256"):
        verify_core_wheel(wheel)


def _installed_identity(
    monkeypatch: pytest.MonkeyPatch,
    *,
    environment: Path,
    distribution_location: Path,
    import_path: Path,
    version: str = "0.6.0",
) -> None:
    import_path.parent.mkdir(parents=True, exist_ok=True)
    import_path.touch()
    distribution_location.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(sys, "prefix", str(environment))
    monkeypatch.setattr(importlib_metadata, "version", lambda _: version)
    monkeypatch.setattr(
        importlib_metadata,
        "distribution",
        lambda _: SimpleNamespace(locate_file=lambda _: distribution_location),
    )
    monkeypatch.setitem(
        sys.modules,
        "pds_core",
        SimpleNamespace(__file__=str(import_path)),
    )


@pytest.mark.parametrize("version", ("0.6.0", "0.6.2", "0.6.3", "0.6.4", "0.6.5", "0.6.7", "0.6.8", "0.6.9"))
def test_installed_identity_accepts_explicit_selected_release(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    version: str,
) -> None:
    environment = tmp_path / "env"
    location = environment / "Lib" / "site-packages"
    _installed_identity(
        monkeypatch,
        environment=environment,
        distribution_location=location,
        import_path=location / "pds_core" / "__init__.py",
        version=version,
    )
    result = installed_core_identity(known_core_wheel_contract(version))
    assert result["installed_version"] == version


def test_installed_metadata_version_mismatch_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    environment = tmp_path / "env"
    location = environment / "Lib" / "site-packages"
    _installed_identity(
        monkeypatch,
        environment=environment,
        distribution_location=location,
        import_path=location / "pds_core" / "__init__.py",
        version="0.6.3",
    )
    with pytest.raises(CoreWheelVerificationError, match="version"):
        installed_core_identity(known_core_wheel_contract("0.6.0"))


def test_import_path_outside_active_environment_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    environment = tmp_path / "env"
    _installed_identity(
        monkeypatch,
        environment=environment,
        distribution_location=environment / "Lib" / "site-packages",
        import_path=tmp_path / "shadow" / "pds_core" / "__init__.py",
    )
    with pytest.raises(CoreWheelVerificationError, match="import path.*outside"):
        installed_core_identity()


def test_distribution_location_outside_active_environment_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    environment = tmp_path / "env"
    _installed_identity(
        monkeypatch,
        environment=environment,
        distribution_location=tmp_path / "external-site-packages",
        import_path=environment / "Lib" / "site-packages" / "pds_core" / "__init__.py",
    )
    with pytest.raises(CoreWheelVerificationError, match="distribution location.*outside"):
        installed_core_identity()


def test_source_shadowed_import_origin_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout_parent = tmp_path / "Paper-Data-Suite"
    environment = checkout_parent
    location = checkout_parent / "pds-core"
    monkeypatch.setattr(
        verifier,
        "__file__",
        str(
            checkout_parent
            / "pds-quillan"
            / "scripts"
            / "verify_core_wheel.py"
        ),
    )
    _installed_identity(
        monkeypatch,
        environment=environment,
        distribution_location=location,
        import_path=location / "pds_core" / "__init__.py",
    )
    with pytest.raises(CoreWheelVerificationError, match="source-shadowed"):
        installed_core_identity()
