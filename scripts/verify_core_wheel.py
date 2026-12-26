"""Authenticate explicitly pinned PDS Core 0.6 release/candidate wheels."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from email.parser import BytesParser
from email.policy import default
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import sys
from typing import Final
import zipfile


AUTHORITATIVE_CORE_DISTRIBUTION: Final = "pds-core"

# Backward-compatible aliases for the established minimum Core contract.
AUTHORITATIVE_CORE_FILENAME: Final = "pds_core-0.6.0-py3-none-any.whl"
AUTHORITATIVE_CORE_SHA256: Final = (
    "be28c061b38463ef59ebc328ed1aa443767fe7f2c626babb769c2d8e5932f308"
)
AUTHORITATIVE_CORE_VERSION: Final = "0.6.0"

CORE_062_FILENAME: Final = "pds_core-0.6.2-py3-none-any.whl"
CORE_062_SHA256: Final = (
    "b9d5de7d467d18716f415da87f359e940603d9c738a3a9ae9309272ebe78a848"
)
CORE_062_VERSION: Final = "0.6.2"

CORE_063_FILENAME: Final = "pds_core-0.6.3-py3-none-any.whl"
CORE_063_SHA256: Final = (
    "98d7596ce0eed26e4d56a17bbbbd644db3014259b56a45783a173fe8237af5e5"
)
CORE_063_VERSION: Final = "0.6.3"

# Exact released Core 0.6.4 wheel used by Quillan v0.10.5 qualification.
CORE_064_FILENAME: Final = "pds_core-0.6.4-py3-none-any.whl"
CORE_064_SHA256: Final = (
    "48cea9317f2967bdc0f2d4c14349a56677c7c3f8211f0f33978ccb1a1c75859b"
)
CORE_064_VERSION: Final = "0.6.4"

# Released Core 0.6.5: manifest-specific producer reader contracts.
CORE_065_FILENAME: Final = "pds_core-0.6.5-py3-none-any.whl"
CORE_065_SHA256: Final = (
    "9ace75f17b23b7f0ed6a709d531af5120db43d0325b4148d26f2d6ba1d4b3c18"
)
CORE_065_VERSION: Final = "0.6.5"

# Official Core #244 release, pinned by the published downstream handoff.
CORE_067_FILENAME: Final = "pds_core-0.6.7-py3-none-any.whl"
CORE_067_SHA256: Final = (
    "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd"
)
CORE_067_VERSION: Final = "0.6.7"


# Core #258 stable release, distinct from the development rehearsal.
CORE_068_FILENAME: Final = "pds_core-0.6.8-py3-none-any.whl"
CORE_068_SHA256: Final = (
    "b4fb914d4feb224a7f3c0a8e9f9f99a5049cd89354a4c0560a7a29a48f78549e"
)
CORE_068_VERSION: Final = "0.6.8"
CORE_069_FILENAME: Final = "pds_core-0.6.9-py3-none-any.whl"
CORE_069_SHA256: Final = (
    "1a0dd68593106c74a7dcb159cc642d424199f52708ea04385df129a430d3a9f4"
)
CORE_069_VERSION: Final = "0.6.9"


class CoreWheelVerificationError(ValueError):
    """Raised when a supplied Core wheel is not the selected official release."""


@dataclass(frozen=True, slots=True)
class CoreWheelContract:
    """Exact authenticated identity expected for one Core wheel."""

    filename: str = AUTHORITATIVE_CORE_FILENAME
    sha256: str = AUTHORITATIVE_CORE_SHA256
    distribution: str = AUTHORITATIVE_CORE_DISTRIBUTION
    version: str = AUTHORITATIVE_CORE_VERSION


CORE_WHEEL_CONTRACTS: Final[dict[str, CoreWheelContract]] = {
    "0.6.0": CoreWheelContract(),
    "0.6.2": CoreWheelContract(
        filename=CORE_062_FILENAME,
        sha256=CORE_062_SHA256,
        distribution=AUTHORITATIVE_CORE_DISTRIBUTION,
        version=CORE_062_VERSION,
    ),
    "0.6.3": CoreWheelContract(
        filename=CORE_063_FILENAME,
        sha256=CORE_063_SHA256,
        distribution=AUTHORITATIVE_CORE_DISTRIBUTION,
        version=CORE_063_VERSION,
    ),
    "0.6.4": CoreWheelContract(
        filename=CORE_064_FILENAME,
        sha256=CORE_064_SHA256,
        distribution=AUTHORITATIVE_CORE_DISTRIBUTION,
        version=CORE_064_VERSION,
    ),
    "0.6.5": CoreWheelContract(
        filename=CORE_065_FILENAME,
        sha256=CORE_065_SHA256,
        distribution=AUTHORITATIVE_CORE_DISTRIBUTION,
        version=CORE_065_VERSION,
    ),
    "0.6.7": CoreWheelContract(
        filename=CORE_067_FILENAME,
        sha256=CORE_067_SHA256,
        distribution=AUTHORITATIVE_CORE_DISTRIBUTION,
        version=CORE_067_VERSION,
    ),
    "0.6.8": CoreWheelContract(
        filename=CORE_068_FILENAME,
        sha256=CORE_068_SHA256,
        distribution=AUTHORITATIVE_CORE_DISTRIBUTION,
        version=CORE_068_VERSION,
    ),
    "0.6.9": CoreWheelContract(
        filename=CORE_069_FILENAME,
        sha256=CORE_069_SHA256,
        distribution=AUTHORITATIVE_CORE_DISTRIBUTION,
        version=CORE_069_VERSION,
    ),
}


@dataclass(frozen=True, slots=True)
class VerifiedCoreWheel:
    """Authenticated wheel identity suitable for validator output."""

    path: Path
    filename: str
    sha256: str
    distribution: str
    version: str
    metadata_path: str


def known_core_wheel_contract(version: str) -> CoreWheelContract:
    """Return one explicitly pinned known Core wheel contract."""
    try:
        return CORE_WHEEL_CONTRACTS[version]
    except KeyError as error:
        raise CoreWheelVerificationError(
            "Core release must be one of: "
            + ", ".join(sorted(CORE_WHEEL_CONTRACTS))
            + "."
        ) from error


def verify_core_wheel(
    path: str | Path, contract: CoreWheelContract = CoreWheelContract()
) -> VerifiedCoreWheel:
    """Authenticate filename, bytes, and embedded distribution metadata."""
    wheel = Path(path).resolve()
    if not wheel.is_file():
        raise CoreWheelVerificationError("Core wheel must be an existing file.")
    if wheel.name != contract.filename:
        raise CoreWheelVerificationError(
            f"Core wheel filename must be exactly {contract.filename}."
        )
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if digest != contract.sha256:
        raise CoreWheelVerificationError(
            f"Core wheel SHA-256 mismatch: expected {contract.sha256}, got {digest}."
        )
    try:
        with zipfile.ZipFile(wheel) as archive:
            metadata_names = sorted(
                name
                for name in archive.namelist()
                if name.count("/") == 1 and name.endswith(".dist-info/METADATA")
            )
            if len(metadata_names) != 1:
                raise CoreWheelVerificationError(
                    "Core wheel must contain exactly one top-level dist-info/METADATA."
                )
            metadata_path = metadata_names[0]
            message = BytesParser(policy=default).parsebytes(
                archive.read(metadata_path)
            )
    except CoreWheelVerificationError:
        raise
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        raise CoreWheelVerificationError(
            f"Core wheel is not a readable wheel archive: {error}"
        ) from error
    distribution = message.get("Name")
    version = message.get("Version")
    if distribution != contract.distribution:
        raise CoreWheelVerificationError(
            f"Core wheel distribution must be exactly {contract.distribution}."
        )
    if version != contract.version:
        raise CoreWheelVerificationError(
            f"Core wheel version must be exactly {contract.version}."
        )
    return VerifiedCoreWheel(
        path=wheel,
        filename=wheel.name,
        sha256=digest,
        distribution=distribution,
        version=version,
        metadata_path=metadata_path,
    )


def installed_core_identity(
    contract: CoreWheelContract = CoreWheelContract(),
) -> dict[str, str]:
    """Verify selected Core metadata and prove its import comes from this environment."""
    version = metadata.version(contract.distribution)
    if version != contract.version:
        raise CoreWheelVerificationError(
            f"Installed pds-core version must be {contract.version}, got {version}."
        )
    import pds_core

    raw_import_path = getattr(pds_core, "__file__", None)
    if not raw_import_path:
        raise CoreWheelVerificationError("Installed pds_core.__file__ is missing.")
    import_path = Path(raw_import_path).resolve()
    if not import_path.is_file():
        raise CoreWheelVerificationError(
            "Installed pds_core.__file__ must resolve to an ordinary file."
        )
    environment = Path(sys.prefix).resolve()
    distribution = metadata.distribution(contract.distribution)
    distribution_location = Path(str(distribution.locate_file(""))).resolve()
    if not import_path.is_relative_to(environment):
        raise CoreWheelVerificationError(
            "Installed pds_core import path is outside the active environment."
        )
    if not distribution_location.is_relative_to(environment):
        raise CoreWheelVerificationError(
            "Installed pds-core distribution location is outside the active environment."
        )
    if not import_path.is_relative_to(distribution_location):
        raise CoreWheelVerificationError(
            "Installed pds_core import is outside the pds-core distribution location."
        )
    repository = Path(__file__).resolve().parents[1]
    checkout_parent = repository.parent
    forbidden_source_packages = (
        repository / "pds_core",
        checkout_parent / "pds-core" / "pds_core",
        checkout_parent / "pds_core" / "pds_core",
    )
    if any(import_path.is_relative_to(root) for root in forbidden_source_packages):
        raise CoreWheelVerificationError(
            "Installed pds_core import is source-shadowed by Quillan or a sibling checkout."
        )

    return {
        "installed_distribution": contract.distribution,
        "installed_version": version,
        "installed_import_path": str(import_path),
        "installed_distribution_location": str(distribution_location),
        "installed_environment": str(environment),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument(
        "--core-version",
        required=True,
        choices=tuple(sorted(CORE_WHEEL_CONTRACTS)),
        help="Exact pinned Core release contract expected for this wheel.",
    )
    parser.add_argument("--verify-installed", action="store_true")
    args = parser.parse_args()
    contract = known_core_wheel_contract(args.core_version)
    try:
        verified = verify_core_wheel(args.wheel, contract)
        result = {
            "path": str(verified.path),
            "filename": verified.filename,
            "sha256": verified.sha256,
            "distribution": verified.distribution,
            "version": verified.version,
            "metadata_path": verified.metadata_path,
        }
        if args.verify_installed:
            result.update(installed_core_identity(contract))
    except CoreWheelVerificationError as error:
        parser.exit(1, f"Core wheel verification failed: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
