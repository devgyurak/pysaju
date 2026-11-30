"""문서(README·docs/)가 코드와 어긋나지 않는지.

- ```` ```python ```` 블록은 **그대로 실행되는 예제**입니다. 문서마다 위에서부터 차례로 실행하고,
  줄 옆(``식  # 값``)이나 식만 있는 줄의 바로 아랫줄(``# 값``)에 적힌 값이 실제 결과와 같은지
  봅니다. 줄 옆 주석이 한글 설명으로 시작하면 값이 아니라 설명으로 봅니다.
- ```` ```py ```` 블록은 실행하지 않는 **시그니처 표기**입니다. ``docs/reference.md`` 의 것은 실제
  함수 시그니처와 대조합니다.
"""

from __future__ import annotations

import contextlib
import dataclasses
import inspect
import io
import re
from functools import cache
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import pysaju

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
DOCS = ROOT / "docs"
REFERENCE = DOCS / "reference.md"
CALENDAR = DOCS / "calendar.md"
#: 실행 예제가 꼭 있어야 하는 안내 문서
GUIDES = ("four-pillars.md", "true-solar-time.md", "calendar.md")
#: sdist 에는 docs/ 가 실리지 않습니다 — 거기서 돌릴 때는 README 만 봅니다.
DOCUMENTS = (README, *sorted(DOCS.glob("*.md")))
needs_docs = pytest.mark.skipif(not REFERENCE.is_file(), reason="docs/ 가 없는 환경(sdist 등)")

RUNNABLE = re.compile(r"```python\n(.*?)```", re.DOTALL)
SIGNATURE = re.compile(r"```py\n(.*?)```", re.DOTALL)
SECTION = re.compile(r"^### `(?P<name>\w+)`[^\n]*\n(?P<body>.*?)(?=^##|\Z)", re.DOTALL | re.MULTILINE)
LINK = re.compile(r"\]\((?P<target>[^)\s]+)\)")
REPOSITORY_FILE = "https://github.com/devgyurak/pysaju/blob/main/"
#: 값처럼 보이는 주석만 대조합니다 — 한글 설명으로 시작하는 주석은 설명입니다.
VALUE_LIKE = re.compile(r"(?:[(\[{']|-?\d|…|(?:True|False|None)\b|[A-Za-z_][\w.]*\()")
#: 값 뒤의 덧말(``   ← 설명``, `` — 설명``)
TRAILING_NOTE = re.compile(r"\s{2,}.*$|\s+—\s.*$")
TERM_ROW = re.compile(r"^\| (\d+) \| (\S+) \| (\S+) \| (\S+) \| (\d\d-\d\d \d\d:\d\d) \|$", re.MULTILINE)


def label(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


@cache
def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@cache
def blocks(path: Path) -> tuple[str, ...]:
    return tuple(RUNNABLE.findall(text(path)))


@cache
def namespace_after(path: Path, index: int) -> dict[str, object]:
    """``path`` 의 예제를 ``index`` 번째까지 차례로 실행한 뒤의 이름공간."""
    namespace: dict[str, object] = {}
    for block in blocks(path)[: index + 1]:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(block, namespace)  # 문서 예제를 그대로 실행하는 것이 이 테스트의 목적
    return namespace


def is_expression(code: str) -> bool:
    try:
        compile(code, "<doc>", "eval")
    except SyntaxError:
        return False
    return True


def expectations_in(block: str) -> list[tuple[str, str]]:
    """블록에서 ``(식, 적힌 값)`` 을 모읍니다."""
    found: list[tuple[str, str]] = []
    lines = block.splitlines()
    for number, line in enumerate(lines):
        if not line or line[0] in " #":
            continue
        code, _, comment = line.partition("  # ")
        following = lines[number + 1] if number + 1 < len(lines) else ""
        if code.startswith("print(") and code.endswith(")") and comment:
            found.append((f"str({code[6:-1]})", comment))
        elif comment and VALUE_LIKE.match(comment) and is_expression(code):
            found.append((code, comment))
        elif not comment and following.startswith("# ") and is_expression(code):
            found.append((code, following[2:]))
    return [(expr, TRAILING_NOTE.sub("", expected).strip()) for expr, expected in found]


def shown(value: object) -> tuple[str, str]:
    """값이 문서에 적힐 수 있는 두 모양 — ``str`` 과 줄인 ``repr``."""
    short = repr(value).replace("datetime.datetime(", "datetime(").replace("datetime.timezone.utc", "timezone.utc")
    return str(value), short


def matches(value: object, expected: str) -> bool:
    candidates = shown(value)
    if expected.startswith("…"):
        return any(c.endswith(expected.lstrip("… ")) for c in candidates)
    if expected.endswith("…"):
        return any(c.startswith(expected.rstrip("…")) for c in candidates)
    return expected in candidates


EXAMPLES = [
    pytest.param(path, index, id=f"{label(path)}:{index}") for path in DOCUMENTS for index in range(len(blocks(path)))
]
EXPECTATIONS = [
    pytest.param(path, index, expr, expected, id=f"{label(path)}:{index}:{expr[:40]}")
    for path in DOCUMENTS
    for index, block in enumerate(blocks(path))
    for expr, expected in expectations_in(block)
]


def render_signature(name: str) -> str:
    """``inspect`` 가 읽은 시그니처를 문서에 적는 모양으로."""
    signature = inspect.signature(getattr(pysaju, name))
    parts: list[str] = []
    keyword_marker_added = False
    for parameter in signature.parameters.values():
        if parameter.kind is inspect.Parameter.KEYWORD_ONLY and not keyword_marker_added:
            parts.append("*")
            keyword_marker_added = True
        default = "" if parameter.default is inspect.Parameter.empty else f" = {parameter.default!r}"
        parts.append(f"{parameter.name}: {parameter.annotation}{default}")
    return f"{name}({', '.join(parts)}) -> {signature.return_annotation}"


def squeeze(code: str) -> str:
    """공백·줄바꿈·끝 쉼표·따옴표 종류의 차이를 지웁니다."""
    return re.sub(r"\s+", "", code).replace(",)", ")").replace("'", '"')


def public_members(cls: type) -> list[str]:
    fields = [f.name for f in dataclasses.fields(cls)] if dataclasses.is_dataclass(cls) else []
    own = [
        name
        for name, member in vars(cls).items()
        if not name.startswith("_") and (isinstance(member, property) or inspect.isfunction(member))
    ]
    return [*fields, *own]


def reference_sections() -> dict[str, str]:
    return {m["name"]: m["body"] for m in SECTION.finditer(text(REFERENCE))}


def local_link_targets(path: Path) -> list[Path]:
    """문서의 링크 가운데 이 저장소의 파일을 가리키는 것들."""
    targets: list[Path] = []
    for match in LINK.finditer(text(path)):
        target = match["target"].split("#")[0]
        if target.startswith(REPOSITORY_FILE):
            targets.append(ROOT / target.removeprefix(REPOSITORY_FILE))
        elif target and "://" not in target and not target.startswith("mailto:"):
            targets.append(path.parent / target)
    return targets


def test_readme_has_runnable_examples() -> None:
    # when
    count = len(blocks(README))

    # then
    assert count >= 3


@needs_docs
def test_every_guide_has_runnable_examples() -> None:
    # when
    empty = [name for name in GUIDES if not blocks(DOCS / name)]

    # then
    assert empty == []


@pytest.mark.parametrize(("path", "index"), EXAMPLES)
def test_documented_example_runs(path: Path, index: int) -> None:
    # when & then
    assert namespace_after(path, index)


@pytest.mark.parametrize(("path", "index", "expr", "expected"), EXPECTATIONS)
def test_documented_value_matches(path: Path, index: int, expr: str, expected: str) -> None:
    # given
    namespace = dict(namespace_after(path, index))

    # when
    value = eval(expr, namespace)  # 문서에 적힌 식을 그대로 평가합니다

    # then
    assert matches(value, expected), f"{expr} → {shown(value)[1]} (문서: {expected})"


@needs_docs
def test_document_links_point_to_existing_files() -> None:
    # when
    broken = [
        f"{label(path)} → {target.relative_to(ROOT)}"
        for path in DOCUMENTS
        for target in local_link_targets(path)
        if not target.resolve().exists()
    ]

    # then
    assert broken == []


@needs_docs
def test_reference_mentions_every_public_name() -> None:
    # given
    reference = text(REFERENCE)

    # when
    missing = [name for name in pysaju.__all__ if f"`{name}`" not in reference and f"`{name}(" not in reference]

    # then
    assert missing == []


@needs_docs
def test_reference_signatures_match_code() -> None:
    # given
    documented = squeeze("\n".join(SIGNATURE.findall(text(REFERENCE))))
    functions = [name for name in pysaju.__all__ if inspect.isfunction(getattr(pysaju, name))]

    # when
    stale = [render_signature(name) for name in functions if squeeze(render_signature(name)) not in documented]

    # then
    assert stale == []


@needs_docs
def test_reference_lists_every_model_member() -> None:
    # given
    sections = reference_sections()
    models = [name for name in pysaju.__all__ if dataclasses.is_dataclass(getattr(pysaju, name))]

    # when
    missing = [
        f"{name}.{member}"
        for name in models
        for member in public_members(getattr(pysaju, name))
        if f"`{member}" not in sections.get(name, "")
    ]

    # then
    assert missing == []


@needs_docs
def test_solar_term_table_matches_calculation() -> None:
    # given
    seoul = ZoneInfo("Asia/Seoul")
    documented = [(int(i), name, hanja, kind, when) for i, name, hanja, kind, when in TERM_ROW.findall(text(CALENDAR))]

    # when
    calculated = [
        (
            t.index,
            t.name,
            t.hanja,
            "절" if t.index % 2 == 0 else "중기",
            t.date.astimezone(seoul).strftime("%m-%d %H:%M"),
        )
        for t in pysaju.get_solar_terms_of_year(2025)
    ]

    # then
    assert documented == calculated
