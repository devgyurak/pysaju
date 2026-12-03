"""패키징 메타데이터의 불변식 (AGENTS.md §5, §7)."""

from __future__ import annotations

import ast
import hashlib
import re
import tomllib
from pathlib import Path

import pytest

import pysaju
from pysaju._compat import MIN_PYTHON, ensure_supported_python

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
PROJECT = PYPROJECT["project"]
CI_WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
NOTICE_TEXT = (ROOT / "NOTICE").read_text(encoding="utf-8")
#: apache.org 공식 전문(https://www.apache.org/licenses/LICENSE-2.0.txt)의 sha256
APACHE_2_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"


def _version_tuple(text: str) -> tuple[int, int]:
    major, minor = text.split(".")[:2]
    return int(major), int(minor)


def _classifier_versions() -> list[tuple[int, int]]:
    prefix = "Programming Language :: Python :: "
    return sorted(
        _version_tuple(c.removeprefix(prefix))
        for c in PROJECT["classifiers"]
        if c.startswith(prefix) and re.fullmatch(r"\d+\.\d+", c.removeprefix(prefix))
    )


def _ci_matrix_versions() -> list[tuple[int, int]]:
    match = re.search(r"python-version:\s*\[([^\]]+)\]", CI_WORKFLOW)
    assert match is not None, "ci.yml 에 python-version 매트릭스가 없습니다"
    return sorted(_version_tuple(v.strip().strip("\"'")) for v in match.group(1).split(","))


def test_version_is_dynamic_from_git_tags() -> None:
    # when
    dynamic = PROJECT.get("dynamic", [])
    static_version = PROJECT.get("version")

    # then
    assert ("version" in dynamic, static_version) == (True, None)


def test_init_does_not_hardcode_a_version_string() -> None:
    # given
    tree = ast.parse((ROOT / "src" / "pysaju" / "__init__.py").read_text(encoding="utf-8"))

    # when
    assigned = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets)
    ]

    # then
    assert assigned == []


def test_runtime_version_is_a_string() -> None:
    # when
    version = pysaju.__version__

    # then
    assert isinstance(version, str)
    assert version != ""


def test_requires_python_matches_min_python() -> None:
    # when
    requires = PROJECT["requires-python"]

    # then
    assert requires == ">=" + ".".join(map(str, MIN_PYTHON))


def test_classifiers_start_at_min_python() -> None:
    # when
    versions = _classifier_versions()

    # then
    assert versions[0] == MIN_PYTHON


def test_ci_matrix_matches_classifiers() -> None:
    # when
    ci_versions = _ci_matrix_versions()

    # then
    assert ci_versions == _classifier_versions()


def test_ruff_targets_min_python() -> None:
    # when
    target = PYPROJECT["tool"]["ruff"]["target-version"]

    # then
    assert target == "py" + "".join(map(str, MIN_PYTHON))


def test_has_no_runtime_dependencies() -> None:
    # when
    dependencies = PROJECT["dependencies"]

    # then
    assert dependencies == []


def test_license_is_apache_2_and_shipped_with_notice() -> None:
    # when
    license_expr = PROJECT["license"]
    license_files = PROJECT["license-files"]

    # then
    assert (license_expr, license_files) == ("Apache-2.0", ["LICENSE", "NOTICE"])


def test_license_file_is_the_unmodified_apache_2_text() -> None:
    # when
    digest = hashlib.sha256((ROOT / "LICENSE").read_bytes()).hexdigest()

    # then
    assert digest == APACHE_2_SHA256


def test_notice_names_the_copyright_holder_and_data_sources() -> None:
    # when
    lines = NOTICE_TEXT.splitlines()

    # then
    assert "Copyright 2026 devgyurak" in lines
    assert ("Korea Astronomy and Space Science Institute" in NOTICE_TEXT, "IANA" in NOTICE_TEXT) == (True, True)


def test_ships_type_marker() -> None:
    # when
    marker = ROOT / "src" / "pysaju" / "py.typed"

    # then
    assert marker.is_file()


@pytest.mark.parametrize("version", [(3, 9), (3, 10), (2, 7)])
def test_old_python_is_rejected_with_clear_error(version: tuple[int, int]) -> None:
    # when & then
    with pytest.raises(RuntimeError, match=r"3\.11"):
        ensure_supported_python(version)


@pytest.mark.parametrize("version", [MIN_PYTHON, (3, 12), (3, 15), (4, 0)])
def test_supported_python_passes_the_guard(version: tuple[int, int]) -> None:
    # when
    result = ensure_supported_python(version)

    # then
    assert result is None


def _runs_that_resync_the_excluded_group(workflow: str) -> list[str]:
    """``--no-group workflows`` 로 동기화한 잡에서 ``--no-sync``·``--no-project`` 없이 부르는 ``uv run`` 줄.

    ``uv run`` 은 기본 그룹을 다시 동기화해서 빼 둔 ``workflows`` 그룹(actionlint-py)을 되살립니다.
    """
    offenders: list[str] = []
    excluded = False
    for line in workflow.splitlines():
        if re.match(r"^  [\w-]+:\s*$", line):  # 새 잡이 시작되면 환경도 새로 시작
            excluded = False
        if "uv sync" in line:
            excluded = "--no-group workflows" in line
        elif excluded and "uv run " in line and "--no-sync" not in line and "--no-project" not in line:
            offenders.append(line.strip())
    return offenders


@pytest.mark.parametrize("name", ["ci.yml", "release.yml"])
def test_jobs_that_exclude_the_workflows_group_do_not_resync_it(name: str) -> None:
    # given
    workflow = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")

    # when
    offenders = _runs_that_resync_the_excluded_group(workflow)

    # then
    assert offenders == []


def test_the_guard_catches_a_resyncing_run() -> None:
    # given
    sync = "      - run: uv sync --all-groups --no-group workflows --locked\n"
    workflow = f"  test:\n    steps:\n{sync}      - run: uv run pytest\n"

    # when
    offenders = _runs_that_resync_the_excluded_group(workflow)

    # then
    assert offenders == ["- run: uv run pytest"]
