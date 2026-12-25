"""Inspect Quillan wheel and sdist release contracts without extracting them."""

from __future__ import annotations

import argparse
import configparser
from email.parser import Parser
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import zipfile

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

EXPECTED_VERSION = "0.11.0"
REQUIRED_PACKAGE_FILES = {
    "quillan/pds_module.py",
    "quillan/roster_review.py",
    "quillan/pds_publication.py",
    "quillan/pds_operations.py",
    "quillan/attention_provider.py",
    "quillan/readiness_provider.py",
    "quillan/academic_work_registration.py",
    "quillan/academic_result_manifest.py",
    "quillan/academic_result_manifest_generation.py",
    "quillan/academic_result_publication.py",
    "quillan/academic_result_reader.py",
    "quillan/academic_result_artifacts.py",
    "quillan/batch_feedback_assembly.py",
    "quillan/review_read_context.py",
    "quillan/resubmission_inbox.py",
    "quillan/assignment_reporting_snapshot.py",
    "quillan/assignment_reporting_packet.py",
    "quillan/assignment_review_report_export.py",
    "quillan/assignment_results_manifest_export.py",
    "quillan/report_csv.py",
    "quillan/retained_scan_pages.py",
    "quillan/retained_source_provenance.py",
    "quillan/routed_evidence.py",
    "quillan/response_page_observation_persistence.py",
    "quillan/work_paths.py",
    "quillan/submission_evidence_resolution.py",
    "quillan/submission_evidence_validation.py",
    "quillan/cli_app/handlers/resubmission_inbox.py",
}
REMOVED = {
    "quillan/submissions.py",
    "quillan/evidence_filing.py",
    "quillan/routing_review.py",
    "quillan/storage.py",
}
FORBIDDEN_PARTS = {
    ".git", ".venv", ".pytest-tmp", "build", "dist", "__pycache__",
    ".mypy_cache", ".ruff_cache",
}
FORBIDDEN_BUNDLED_PACKAGE_ROOTS = {
    "pds_core",
    "meridian", "pds_meridian",
    "vitrine", "pds_vitrine",
    "scoreform", "pds_scoreform",
    "concord", "pds_concord",
    "portia", "pds_portia",
}
EXPECTED_ENTRY_POINTS = {
    "paper_data_suite.modules": {
        "quillan": "quillan.pds_module:get_module_profile",
    },
    "paper_data_suite.publication_producers": {
        "quillan": "quillan.pds_publication:get_publication_producer_profile",
    },
    "paper_data_suite.module_operations": {
        "quillan": "quillan.pds_operations:get_module_operations_profile",
    },
}


class _EntryPointParser(configparser.ConfigParser):
    def optionxform(self, optionstr: str) -> str:
        return optionstr


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _validate_names(names: set[str]) -> None:
    normalized_names: set[str] = set()
    for name in names:
        normalized = PurePosixPath(name)
        assert not (set(normalized.parts) & FORBIDDEN_PARTS), name
        assert not re.match(r"^[A-Za-z]:[/\\]", name), name
        parts = normalized.parts
        if parts and parts[0] == f"quillan-{EXPECTED_VERSION}":
            parts = parts[1:]
        assert not (
            parts and parts[0] in FORBIDDEN_BUNDLED_PACKAGE_ROOTS
        ), name
        normalized_names.add(PurePosixPath(*parts).as_posix())
    assert not (REMOVED & normalized_names), names


def _metadata_contract(raw: str) -> dict[str, object]:
    metadata = Parser().parsestr(raw)
    requirements = metadata.get_all("Requires-Dist", [])
    assert metadata["Name"] == "quillan", metadata["Name"]
    assert metadata["Version"] == EXPECTED_VERSION, metadata["Version"]
    assert metadata["Requires-Python"] == ">=3.11", metadata["Requires-Python"]
    assert metadata["License-Expression"] == "MIT", metadata.items()
    assert "License-File" in metadata and "LICENSE" in metadata["License-File"]
    parsed_requirements = [Requirement(value) for value in requirements]
    core_requirements = [
        requirement
        for requirement in parsed_requirements
        if canonicalize_name(requirement.name) == "pds-core"
    ]
    assert len(core_requirements) == 1, core_requirements
    core_requirement = core_requirements[0]
    assert core_requirement.url is None, core_requirement
    assert core_requirement.marker is None, core_requirement
    assert not core_requirement.extras, core_requirement
    assert {str(value) for value in core_requirement.specifier} == {
        ">=0.6.8",
        "<0.7",
    }, core_requirement
    pdf_requirements = [
        requirement
        for requirement in parsed_requirements
        if canonicalize_name(requirement.name) == "pypdf"
    ]
    assert len(pdf_requirements) == 1, pdf_requirements
    pdf_requirement = pdf_requirements[0]
    assert pdf_requirement.url is None and pdf_requirement.marker is None
    assert {str(value) for value in pdf_requirement.specifier} == {
        ">=5",
        "<7",
    }, pdf_requirement
    return {
        "version": metadata["Version"],
        "requires_python": metadata["Requires-Python"],
        "core_requirement": str(core_requirement),
        "pdf_requirement": str(pdf_requirement),
        "license": metadata["License-Expression"],
    }


def validate_entry_points_text(raw: str) -> None:
    """Require exact independent routing, publication, and operations providers."""
    parser = _EntryPointParser(interpolation=None, strict=True)
    try:
        parser.read_string(raw)
    except configparser.Error as error:
        raise AssertionError(str(error)) from error
    for group, expected in EXPECTED_ENTRY_POINTS.items():
        assert parser.has_section(group), group
        assert dict(parser.items(group)) == expected, dict(parser.items(group))


def inspect_wheel(path: Path) -> dict[str, object]:
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        _validate_names(names)
        metadata_name = next(name for name in names if name.endswith(".dist-info/METADATA"))
        entry_name = next(name for name in names if name.endswith(".dist-info/entry_points.txt"))
        metadata = _metadata_contract(archive.read(metadata_name).decode("utf-8"))
        entries = archive.read(entry_name).decode("utf-8")
        assert "quillan = quillan.cli:main" in entries
        validate_entry_points_text(entries)
        assert REQUIRED_PACKAGE_FILES <= names
        assert "quillan/_version.py" in names
        assert any(name.endswith(".dist-info/licenses/LICENSE") for name in names)
    return {"filename": path.name, "sha256": _sha256(path), **metadata}


def inspect_sdist(path: Path) -> dict[str, object]:
    with tarfile.open(path, "r:gz") as archive:
        names = {member.name for member in archive.getmembers()}
        _validate_names(names)
        pkg_info = next(member for member in archive.getmembers() if member.name.endswith("/PKG-INFO"))
        source = archive.extractfile(pkg_info)
        assert source is not None
        metadata = _metadata_contract(source.read().decode("utf-8"))
        assert any(name.endswith("/LICENSE") for name in names)
        assert any(name.endswith("/README.md") for name in names)
        assert any(name.endswith("/quillan/_version.py") for name in names)
        required_names = {
            f"quillan-{EXPECTED_VERSION}/{relative}"
            for relative in REQUIRED_PACKAGE_FILES
        }
        assert required_names <= names
    return {"filename": path.name, "sha256": _sha256(path), **metadata}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("sdist", type=Path)
    args = parser.parse_args()
    assert args.wheel.name == f"quillan-{EXPECTED_VERSION}-py3-none-any.whl"
    assert args.sdist.name == f"quillan-{EXPECTED_VERSION}.tar.gz"
    print(json.dumps({"wheel": inspect_wheel(args.wheel), "sdist": inspect_sdist(args.sdist)}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
