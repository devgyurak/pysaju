"""테스트·소스 규약을 AST 로 강제합니다 (AGENTS.md §5, §6).

- 테스트 함수 안에 ``if`` / ``for`` / ``while`` 문 금지 (§6.1)
- 테스트 함수마다 ``# when`` · ``# then`` (또는 ``# when & then``), 순서는 given → when → then (§6.2)
- 텍스트 파일 I/O 에 ``encoding=`` 명시 (§5)
"""

from __future__ import annotations

import ast
import io
import tokenize
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TEST_FILES = sorted((ROOT / "tests").rglob("test_*.py"))
PYTHON_FILES = sorted(
    [
        *(ROOT / "src").rglob("*.py"),
        *(ROOT / "tests").rglob("*.py"),
        *(ROOT / "scripts").rglob("*.py"),
    ]
)

CONTROL_FLOW = (ast.If, ast.For, ast.AsyncFor, ast.While)
PHASE_MARKERS = {"# given": "given", "# when": "when", "# then": "then", "# when & then": "when & then"}
PHASE_ORDER = {"given": 0, "when": 1, "when & then": 1, "then": 2}


@dataclass(frozen=True, slots=True)
class CollectedTest:
    path: Path
    node: ast.FunctionDef | ast.AsyncFunctionDef
    source: str

    @property
    def label(self) -> str:
        return f"{self.path.relative_to(ROOT)}::{self.node.name}"


def _test_functions() -> list[CollectedTest]:
    found: list[CollectedTest] = []
    for path in TEST_FILES:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        candidates = [
            *tree.body,
            *(item for cls in tree.body if isinstance(cls, ast.ClassDef) for item in cls.body),
        ]
        found.extend(
            CollectedTest(path, node, source)
            for node in candidates
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test_")
        )
    return found


TEST_FUNCTIONS = _test_functions()


def _phase_comments(fn: CollectedTest) -> list[str]:
    start, end = fn.node.lineno, fn.node.end_lineno or fn.node.lineno
    tokens = tokenize.generate_tokens(io.StringIO(fn.source).readline)
    return [
        PHASE_MARKERS[tok.string.strip().lower()]
        for tok in tokens
        if tok.type == tokenize.COMMENT and start <= tok.start[0] <= end and tok.string.strip().lower() in PHASE_MARKERS
    ]


def _control_flow_lines(fn: CollectedTest) -> list[int]:
    return [node.lineno for node in ast.walk(fn.node) if isinstance(node, CONTROL_FLOW)]


def _is_text_open_without_encoding(call: ast.Call) -> bool:
    keywords = {kw.arg for kw in call.keywords}
    func = call.func
    if isinstance(func, ast.Name) and func.id == "open":
        mode_args = [*call.args[1:2], *(kw.value for kw in call.keywords if kw.arg == "mode")]
        binary = any(isinstance(m, ast.Constant) and isinstance(m.value, str) and "b" in m.value for m in mode_args)
        return not binary and "encoding" not in keywords
    if isinstance(func, ast.Attribute) and func.attr in {"read_text", "write_text"}:
        return "encoding" not in keywords
    return False


def _unencoded_io(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [
        node.lineno for node in ast.walk(tree) if isinstance(node, ast.Call) and _is_text_open_without_encoding(node)
    ]


def _fromtimestamp_calls(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"fromtimestamp", "utcfromtimestamp"}
    ]


def test_style_rules_found_tests_to_check() -> None:
    # when
    count = len(TEST_FUNCTIONS)

    # then
    assert count > 0


@pytest.mark.parametrize("fn", TEST_FUNCTIONS, ids=lambda fn: fn.label)
def test_no_control_flow_statements(fn: CollectedTest) -> None:
    # when
    lines = _control_flow_lines(fn)

    # then
    assert lines == [], f"{fn.label}: 테스트 안의 if/for/while (줄 {lines}) — parametrize 나 컴프리헨션으로"


@pytest.mark.parametrize("fn", TEST_FUNCTIONS, ids=lambda fn: fn.label)
def test_every_test_follows_given_when_then(fn: CollectedTest) -> None:
    # when
    phases = _phase_comments(fn)
    has_when = "when" in phases or "when & then" in phases
    has_then = "then" in phases or "when & then" in phases
    ordered = [PHASE_ORDER[p] for p in phases] == sorted(PHASE_ORDER[p] for p in phases)

    # then
    assert (has_when, has_then, ordered) == (True, True, True), f"{fn.label}: 단계 주석 {phases}"


@pytest.mark.parametrize("path", PYTHON_FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_text_io_declares_encoding(path: Path) -> None:
    # when
    lines = _unencoded_io(path)

    # then
    assert lines == [], f"{path.relative_to(ROOT)}: encoding= 없는 텍스트 I/O (줄 {lines})"


@pytest.mark.parametrize("path", PYTHON_FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_fromtimestamp_which_rejects_pre_1970_on_windows(path: Path) -> None:
    # when
    lines = _fromtimestamp_calls(path)

    # then

    # 윈도우는 음수 유닉스 초에서 OSError — 기준 시각 + timedelta 로 만드세요(tests/clock.py)
    assert lines == [], f"{path.relative_to(ROOT)}: datetime.fromtimestamp 사용 (줄 {lines})"
