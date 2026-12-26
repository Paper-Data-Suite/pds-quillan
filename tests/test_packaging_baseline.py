"""Regression tests for Quillan's installed-package baseline."""

from __future__ import annotations

import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

REPOSITORY = Path(__file__).resolve().parents[1]


def _configuration() -> dict[str, object]:
    with (REPOSITORY / "pyproject.toml").open("rb") as project_file:
        return tomllib.load(project_file)


def test_runtime_declares_one_ordinary_core_requirement() -> None:
    project = _configuration()["project"]
    assert isinstance(project, dict)
    dependencies = project["dependencies"]
    assert isinstance(dependencies, list)

    core_values = [
        value
        for value in dependencies
        if canonicalize_name(Requirement(value).name) == "pds-core"
    ]
    assert core_values == ["pds-core>=0.6.9,<0.7"]

    requirement = Requirement(core_values[0])
    assert canonicalize_name(requirement.name) == "pds-core"
    assert requirement.url is None
    assert {str(value) for value in requirement.specifier} == {">=0.6.9", "<0.7"}
    assert Version("0.6.8") not in requirement.specifier
    assert Version("0.6.6") not in requirement.specifier
    assert Version("0.6.5") not in requirement.specifier
    assert Version("0.6.4") not in requirement.specifier
    assert Version("0.6.9") in requirement.specifier
    assert Version("0.6.1") not in requirement.specifier
    assert Version("0.5.9") not in requirement.specifier
    assert Version("0.7.0") not in requirement.specifier
    assert Version("0.6.0a1") not in requirement.specifier
    assert "@" not in core_values[0]
    assert not any(
        marker in core_values[0].lower()
        for marker in ("file:", "git+", "hg+", "svn+", "bzr+", "../", "..\\")
    )


def test_core_requirement_identity_uses_standard_name_normalization() -> None:
    requirements = [
        Requirement("pds-core>=0.6,<0.7"),
        Requirement("pds_core>=0.6,<0.7"),
        Requirement("PDS.Core>=0.6,<0.7"),
        Requirement("unrelated>=1"),
    ]
    core = [
        requirement
        for requirement in requirements
        if canonicalize_name(requirement.name) == "pds-core"
    ]
    assert [requirement.name for requirement in core] == [
        "pds-core",
        "pds_core",
        "PDS.Core",
    ]


def test_pdf_composition_dependency_is_runtime_bounded() -> None:
    project = _configuration()["project"]
    assert isinstance(project, dict)
    dependencies = project["dependencies"]
    assert isinstance(dependencies, list)
    values = [
        Requirement(value)
        for value in dependencies
        if canonicalize_name(Requirement(value).name) == "pypdf"
    ]
    assert len(values) == 1
    assert {str(value) for value in values[0].specifier} == {">=5", "<7"}


def test_development_extras_declare_packaging_directly() -> None:
    project = _configuration()["project"]
    assert isinstance(project, dict)
    optional_dependencies = project["optional-dependencies"]
    assert isinstance(optional_dependencies, dict)
    dev_dependencies = optional_dependencies["dev"]
    assert isinstance(dev_dependencies, list)

    names = {Requirement(value).name for value in dev_dependencies}
    assert {"build", "packaging", "twine"} <= names


def test_setuptools_build_and_complete_namespace_discovery_are_explicit() -> None:
    configuration = _configuration()
    assert configuration["build-system"] == {
        "requires": ["setuptools>=77.0.3"],
        "build-backend": "setuptools.build_meta",
    }

    tool = configuration["tool"]
    assert isinstance(tool, dict)
    discovery = tool["setuptools"]["packages"]["find"]
    assert discovery == {
        "where": ["."],
        "include": ["quillan*"],
        "namespaces": True,
    }


def test_mypy_does_not_use_core_source_paths_or_global_import_suppression() -> None:
    tool = _configuration()["tool"]
    assert isinstance(tool, dict)
    mypy = tool["mypy"]
    assert "mypy_path" not in mypy
    assert mypy.get("ignore_missing_imports") is not True


def test_requirements_dev_installs_only_local_quillan_extras() -> None:
    content = (REPOSITORY / "requirements-dev.txt").read_text(encoding="utf-8")
    assert content == (
        "# Development dependencies are authoritative in pyproject.toml.\n"
        "-e .[dev]\n"
    )
    assert "../pds-core" not in content
