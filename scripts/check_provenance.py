"""출처 비공개 검사 (AGENTS.md §1).

금지 토큰을 저장소 어디에도 적지 않기 위해, 목록을 실행할 때마다 유도합니다.

- 로컬: ``.upstream/`` 의 git remote(소유자·저장소 이름)와 ``package.json`` 의
  ``name``·``repository``·``homepage``
- CI: 환경 변수 ``PROVENANCE_DENYLIST`` (쉼표 구분)

두 출처를 합친 뒤 대소문자를 무시하고, 하이픈·밑줄·공백을 뺀 변형까지 찾습니다. 검사 대상은
커밋될 파일(추적 중이거나 gitignore 되지 않은 새 파일)의 경로와 내용, 모든 커밋 메시지,
그리고 ``--dist`` 를 주면 ``dist/`` 의 sdist·wheel 안 파일과 메타데이터입니다.

토큰은 **출력하지 않습니다.** 위치와 종류만 보고해 CI 로그에 남지 않게 합니다. 검사할 수 없으면
실패합니다 — 조용히 통과시키지 않습니다: 토큰을 하나도 모으지 못했거나, 검사에 필요한 git 명령이
실패했거나(저장소가 아님 등), ``--dist`` 에서 wheel·sdist 를 하나라도 찾지 못했거나 열지 못했을 때입니다.

사용법::

    uv run python scripts/check_provenance.py          # 저장소 파일 + 커밋 메시지
    uv run python scripts/check_provenance.py --dist   # + dist/ 의 배포 산출물
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tarfile
import zipfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_SOURCE_DIR = ROOT / ".upstream"
ENV_VAR = "PROVENANCE_DENYLIST"
MIN_TOKEN_LENGTH = 4
SEPARATORS = re.compile(r"[-_\s]+")


class CheckUnavailableError(RuntimeError):
    """검사를 할 수 없는 상태 — 0건으로 통과시키면 안 되므로 호출자가 비정상 종료합니다."""


@dataclass(frozen=True, slots=True)
class Finding:
    where: str
    kind: str


def _url_parts(url: str) -> list[str]:
    """저장소 URL 에서 소유자·저장소 이름만 뽑습니다(호스트 이름은 버립니다)."""
    cleaned = url.strip()
    cleaned = re.sub(r"^(git\+)?[a-z]+://", "", cleaned)
    cleaned = re.sub(r"^[^@/]+@", "", cleaned)  # ssh: user@host:owner/repo
    cleaned = cleaned.split("#", 1)[0].split("?", 1)[0].rstrip("/")
    cleaned = re.sub(r"\.git$", "", cleaned)
    segments = [s for s in re.split(r"[/:]", cleaned) if s]
    if len(segments) >= 3:  # host/owner/repo[/...]
        return segments[1:3]
    if len(segments) == 2 and "." not in segments[0]:  # 단축형 owner/repo
        return segments
    return segments[-1:]


def _tokens_from_checkout() -> set[str]:
    tokens: set[str] = set()
    if not TOKEN_SOURCE_DIR.is_dir():
        return tokens
    remote = subprocess.run(
        ["git", "-C", str(TOKEN_SOURCE_DIR), "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        check=False,
    )
    if remote.returncode == 0 and remote.stdout.strip():
        tokens.update(_url_parts(remote.stdout))
    package_json = TOKEN_SOURCE_DIR / "package.json"
    if package_json.is_file():
        meta = json.loads(package_json.read_text(encoding="utf-8"))
        name = meta.get("name")
        if isinstance(name, str):
            tokens.add(name.rsplit("/", 1)[-1])  # @scope/name 이면 이름만
            tokens.update(part.lstrip("@") for part in name.split("/"))
        for field in ("repository", "homepage"):
            value = meta.get(field)
            url = value.get("url") if isinstance(value, dict) else value
            if isinstance(url, str):
                tokens.update(_url_parts(url))
    return tokens


def _tokens_from_env() -> set[str]:
    raw = os.environ.get(ENV_VAR, "")
    return {part.strip() for part in raw.split(",") if part.strip()}


def collect_tokens() -> list[str]:
    """금지 토큰과 그 변형(소문자, 구분자 제거)을 돌려줍니다."""
    variants: set[str] = set()
    for token in _tokens_from_checkout() | _tokens_from_env():
        lowered = token.lower()
        variants.add(lowered)
        variants.add(SEPARATORS.sub("", lowered))
    return sorted(v for v in variants if len(v) >= MIN_TOKEN_LENGTH)


def _git(*args: str) -> str:
    """git 출력을 돌려줍니다. 실행하지 못하거나 실패하면 ``CheckUnavailableError`` — 빈 결과와 구별하기 위해서입니다."""
    try:
        result = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False)
    except OSError as error:
        msg = f"git 을 실행할 수 없습니다 ({error.__class__.__name__})"
        raise CheckUnavailableError(msg) from error
    if result.returncode != 0:
        lines = result.stderr.strip().splitlines()
        detail = lines[-1] if lines else "출력 없음"
        msg = f"git {args[0]} 이(가) 실패했습니다 (종료 코드 {result.returncode}): {detail}"
        raise CheckUnavailableError(msg)
    return result.stdout


def _repository_files() -> list[str]:
    listed = _git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted({p for p in listed.split("\0") if p})


def _matches(text: str, tokens: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in tokens)


def _scan_text(text: str, where: str, kind: str, tokens: list[str]) -> Iterator[Finding]:
    for number, line in enumerate(text.splitlines(), start=1):
        if _matches(line, tokens):
            yield Finding(f"{where}:{number}", kind)


def _decode(data: bytes) -> str | None:
    if b"\0" in data[:8192]:
        return None  # 바이너리
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def scan_repository(tokens: list[str]) -> Iterator[Finding]:
    for relative in _repository_files():
        if _matches(relative, tokens):
            yield Finding(relative, "경로")
        path = ROOT / relative
        if not path.is_file() or path.is_symlink():
            continue
        text = _decode(path.read_bytes())
        if text is not None:
            yield from _scan_text(text, relative, "내용", tokens)


def scan_commit_messages(tokens: list[str]) -> Iterator[Finding]:
    log = _git("log", "--all", "--format=%H%x00%B%x1e")
    for record in log.split("\x1e"):
        commit, _, message = record.strip().partition("\0")
        if commit and _matches(message, tokens):
            yield Finding(f"커밋 {commit[:12]}", "커밋 메시지")
    refs = _git("for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/tags")
    for ref in refs.split():
        if _matches(ref, tokens):
            yield Finding(f"ref {ref}", "브랜치·태그 이름")


def _archive_members(archive: Path) -> Iterator[tuple[str, bytes]]:
    if archive.suffix in {".whl", ".zip"}:
        with zipfile.ZipFile(archive) as zf:
            for info in zf.infolist():
                if not info.is_dir():
                    yield info.filename, zf.read(info)
    elif archive.name.endswith((".tar.gz", ".tgz")):
        with tarfile.open(archive, "r:gz") as tf:
            for member in tf.getmembers():
                extracted = tf.extractfile(member) if member.isfile() else None
                if extracted is not None:
                    yield member.name, extracted.read()


def _scan_archive(archive: Path, tokens: list[str]) -> Iterator[Finding]:
    members = 0
    try:
        for name, data in _archive_members(archive):
            members += 1
            where = f"dist/{archive.name}!{name}"
            if _matches(name, tokens):
                yield Finding(where, "산출물 경로")
            text = _decode(data)
            if text is not None:
                kind = "메타데이터" if name.endswith(("METADATA", "PKG-INFO")) else "산출물 내용"
                yield from _scan_text(text, where, kind, tokens)
    except (zipfile.BadZipFile, tarfile.TarError, OSError, EOFError) as error:
        yield Finding(f"dist/{archive.name}", f"산출물을 열 수 없음 ({error.__class__.__name__})")
        return
    if members == 0:
        yield Finding(f"dist/{archive.name}", "산출물이 비어 있음")


def scan_dist(tokens: list[str]) -> Iterator[Finding]:
    """wheel 과 sdist 를 **각각** 찾아 열어 검사합니다. 둘 중 하나라도 없으면 실패입니다."""
    dist = ROOT / "dist"
    files = sorted(p for p in dist.glob("*") if p.is_file()) if dist.is_dir() else []
    wheels = [p for p in files if p.suffix == ".whl"]
    sdists = [p for p in files if p.name.endswith(".tar.gz")]
    if not wheels:
        yield Finding("dist/", "wheel(.whl) 없음 — uv build 를 먼저 돌리세요")
    if not sdists:
        yield Finding("dist/", "sdist(.tar.gz) 없음 — uv build 를 먼저 돌리세요")
    for path in files:
        if _matches(path.name, tokens):
            yield Finding(f"dist/{path.name}", "산출물 이름")
    for archive in [*wheels, *sdists]:
        yield from _scan_archive(archive, tokens)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="다른 구현의 이름·주소가 저장소·이력·배포물에 없는지 검사합니다.")
    parser.add_argument("--dist", action="store_true", help="dist/ 의 sdist·wheel 내용과 메타데이터까지 검사")
    args = parser.parse_args(argv)

    tokens = collect_tokens()
    if not tokens:
        print(
            "출처 검사 불능: 금지 토큰을 모으지 못했습니다. "
            f".upstream/ 체크아웃이나 환경 변수 {ENV_VAR} 가 필요합니다.",
            file=sys.stderr,
        )
        return 2

    try:
        findings = [*scan_repository(tokens), *scan_commit_messages(tokens)]
    except CheckUnavailableError as error:
        # git 의 오류 문구에 토큰이 섞여도 로그에 남지 않게 가립니다
        message = str(error)
        for token in tokens:
            message = re.sub(re.escape(token), "***", message, flags=re.IGNORECASE)
        print(f"출처 검사 불능: {message}", file=sys.stderr)
        return 2
    if args.dist:
        findings.extend(scan_dist(tokens))

    scope = "저장소 파일 + 커밋 메시지" + (" + dist" if args.dist else "")
    if findings:
        print(f"출처 검사 실패 ({scope}): {len(findings)}건 — 토큰은 표시하지 않습니다.", file=sys.stderr)
        for finding in findings:
            print(f"  {finding.where} [{finding.kind}]", file=sys.stderr)
        return 1
    print(f"출처 검사 통과 ({scope}): 금지 토큰 {len(tokens)}개 변형 기준 0건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
