"""출처 검사 스크립트가 검사 불능을 성공으로 처리하지 않는지 — 토큰은 합성 문자열만 씁니다.

실제 금지 토큰은 어디에도 적지 않습니다(AGENTS.md §1).
"""

from __future__ import annotations

import importlib.util
import io
import subprocess
import sys
import tarfile
import zipfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_provenance.py"
needs_script = pytest.mark.skipif(not SCRIPT.is_file(), reason="scripts/ 가 없는 환경(sdist 등)")
#: 합성 금지 토큰 — 실제 목록과 무관합니다
TOKEN = "zzsynthetictoken"


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_provenance_under_test", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclass 가 모듈을 이름으로 찾습니다
    spec.loader.exec_module(module)
    return module


def _git_repository(path: Path) -> None:
    """파일 하나를 커밋한 저장소를 만듭니다."""
    (path / "readme.txt").write_text("깨끗한 내용\n", encoding="utf-8")
    for command in (
        ["init", "-q"],
        ["add", "."],
        ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "ADD: 첫 커밋"],
    ):
        subprocess.run(["git", "-C", str(path), *command], check=True, capture_output=True)


def _wheel(path: Path, name: str = "pkg-1-py3-none-any.whl", body: str = "깨끗함\n") -> None:
    with zipfile.ZipFile(path / name, "w") as zf:
        zf.writestr("pkg/__init__.py", body)
        zf.writestr("pkg-1.dist-info/METADATA", "Name: pkg\n")


def _sdist(path: Path, name: str = "pkg-1.tar.gz", body: str = "깨끗함\n") -> None:
    data = body.encode("utf-8")
    with tarfile.open(path / name, "w:gz") as tf:
        info = tarfile.TarInfo("pkg-1/PKG-INFO")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))


@pytest.fixture
def module(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ModuleType:
    script = load_script()
    monkeypatch.setattr(script, "ROOT", tmp_path)
    monkeypatch.setattr(script, "_tokens_from_checkout", set)
    monkeypatch.setenv(script.ENV_VAR, TOKEN)
    # tmp_path 위쪽에 우연히 git 저장소가 있어도 찾지 않게 합니다
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    return script


# ---------------------------------------------------------------- git 실패


@needs_script
def test_a_directory_that_is_not_a_git_repository_cannot_be_checked(
    module: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # when
    code = module.main([])

    # then
    assert code == 2
    assert "출처 검사 불능" in capsys.readouterr().err


@needs_script
def test_a_missing_git_executable_cannot_be_checked(
    module: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # given
    monkeypatch.setenv("PATH", "")

    # when
    code = module.main([])

    # then
    assert code == 2
    assert "git 을 실행할 수 없습니다" in capsys.readouterr().err


@needs_script
def test_a_clean_git_repository_passes(module: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # given
    _git_repository(tmp_path)

    # when
    code = module.main([])

    # then
    assert (code, "통과" in capsys.readouterr().out) == (0, True)


@needs_script
def test_a_token_in_a_tracked_file_is_found_without_printing_it(
    module: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # given
    _git_repository(tmp_path)
    (tmp_path / "note.txt").write_text(f"{TOKEN.upper()} 를 언급\n", encoding="utf-8")

    # when
    code = module.main([])

    # then
    captured = capsys.readouterr()
    assert (code, TOKEN in captured.err.lower(), "note.txt:1" in captured.err) == (1, False, True)


@needs_script
def test_git_error_text_is_masked_when_it_contains_a_token(
    module: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # given
    def failing(*_args: str) -> str:
        raise module.CheckUnavailableError(f"저장소 {TOKEN} 를 열 수 없음")

    monkeypatch.setattr(module, "_git", failing)

    # when
    code = module.main([])

    # then
    err = capsys.readouterr().err
    assert (code, TOKEN in err, "***" in err) == (2, False, True)


# ---------------------------------------------------------------- --dist


def _dist_findings(module: ModuleType, tmp_path: Path) -> list[str]:
    return [f"{f.where} [{f.kind}]" for f in module.scan_dist(module.collect_tokens())]


@needs_script
def test_dist_with_only_an_unrelated_file_reports_both_artifacts_missing(module: ModuleType, tmp_path: Path) -> None:
    # given
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "empty.txt").write_text("", encoding="utf-8")

    # when
    findings = _dist_findings(module, tmp_path)

    # then
    assert [("wheel" in f, "sdist" in f) for f in findings] == [(True, False), (False, True)]


@needs_script
def test_a_missing_dist_directory_reports_both_artifacts_missing(module: ModuleType, tmp_path: Path) -> None:
    # when
    findings = _dist_findings(module, tmp_path)

    # then
    assert len(findings) == 2


@needs_script
@pytest.mark.parametrize(("make", "missing"), [(_wheel, "sdist"), (_sdist, "wheel")], ids=["wheel_only", "sdist_only"])
def test_dist_with_only_one_artifact_reports_the_other_missing(
    module: ModuleType, tmp_path: Path, make: Callable[[Path], None], missing: str
) -> None:
    # given
    (tmp_path / "dist").mkdir()
    make(tmp_path / "dist")

    # when
    findings = _dist_findings(module, tmp_path)

    # then
    assert [missing in f for f in findings] == [True]


@needs_script
def test_dist_with_both_clean_artifacts_passes(module: ModuleType, tmp_path: Path) -> None:
    # given
    (tmp_path / "dist").mkdir()
    _wheel(tmp_path / "dist")
    _sdist(tmp_path / "dist")

    # when
    findings = _dist_findings(module, tmp_path)

    # then
    assert findings == []


@needs_script
@pytest.mark.parametrize("which", ["wheel", "sdist"])
def test_a_token_inside_either_artifact_is_found(module: ModuleType, tmp_path: Path, which: str) -> None:
    # given
    dist = tmp_path / "dist"
    dist.mkdir()
    _wheel(dist, body=f"{TOKEN}\n" if which == "wheel" else "깨끗함\n")
    _sdist(dist, body=f"{TOKEN}\n" if which == "sdist" else "깨끗함\n")

    # when
    findings = _dist_findings(module, tmp_path)

    # then
    assert [f for f in findings if "산출물 내용" in f or "메타데이터" in f] != []
    assert all(TOKEN not in f for f in findings)


@needs_script
@pytest.mark.parametrize(("name", "kind"), [("pkg-1-py3-none-any.whl", "wheel"), ("pkg-1.tar.gz", "sdist")])
def test_a_corrupt_artifact_is_reported_not_skipped(module: ModuleType, tmp_path: Path, name: str, kind: str) -> None:
    # given
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / name).write_bytes(b"not an archive")
    (_sdist if kind == "wheel" else _wheel)(dist)

    # when
    findings = _dist_findings(module, tmp_path)

    # then
    assert [f for f in findings if "열 수 없음" in f] != []


@needs_script
def test_an_empty_archive_is_reported(module: ModuleType, tmp_path: Path) -> None:
    # given
    dist = tmp_path / "dist"
    dist.mkdir()
    with zipfile.ZipFile(dist / "pkg-1-py3-none-any.whl", "w"):
        pass
    _sdist(dist)

    # when
    findings = _dist_findings(module, tmp_path)

    # then
    assert [f for f in findings if "비어 있음" in f] != []
