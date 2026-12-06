"""생성물(음력·절기·한국 표준시 표)을 체크섬으로 고정하고, 생성기로 다시 만들어 대조합니다."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from itertools import accumulate
from pathlib import Path

import pytest

from pysaju.astro import _terms_table
from pysaju.lunar import _table
from pysaju.solar_time import _kst_table
from tests.kasi import requires_kasi
from tests.vsop87 import requires_vsop87

ROOT = Path(__file__).resolve().parent.parent
GENERATED = [
    ROOT / "src/pysaju/astro/_delta_t_table.py",
    ROOT / "src/pysaju/astro/_terms_table.py",
    ROOT / "src/pysaju/lunar/_table.py",
    ROOT / "src/pysaju/solar_time/_kst_table.py",
]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def test_lunar_table_checksum_is_pinned() -> None:
    # when
    text = "\n".join(f"{_table.FIRST_YEAR + i},{jdn},{leap},{bits}" for i, (jdn, leap, bits) in enumerate(_table.YEARS))

    # then
    assert (len(_table.YEARS), _sha(text)) == (710, "20ffcdd49fd794cbe95b18a98e0531f97a3f568ac697c67b5d242a65128130e0")


def test_terms_table_checksum_is_pinned() -> None:
    # when
    minutes = list(accumulate(_terms_table.DELTAS, initial=_terms_table.FIRST_MINUTE))

    # then
    assert (len(minutes), _sha(",".join(map(str, minutes)))) == (
        503 * 24,  # 1799~2301년 — 사주 입력 1800~2300년의 양 끝 한 해씩 여유
        "fdc496b18fac23d399df17bc0d4672f93a5bcb9cd6e8c6b29a3b33377cbbbdba",
    )


def test_kst_table_has_the_iana_transitions() -> None:
    # when
    count = len(_kst_table.TRANSITIONS)

    # then

    # 1908·1911 표준시 변경 2번, 1954·1961 표준시 변경 2번, 서머타임 12해 × 2번
    assert (count, _kst_table.INITIAL_OFFSET_SECONDS) == (28, 8 * 3600 + 27 * 60 + 52)


@pytest.mark.parametrize("path", GENERATED, ids=lambda p: p.name)
def test_generated_files_carry_the_do_not_edit_header(path: Path) -> None:
    # when
    head = path.read_text(encoding="utf-8")[:400]

    # then
    assert ("자동 생성 — 직접 수정 금지" in head, "uv run python scripts/generate_tables.py" in head) == (True, True)


@requires_kasi
@requires_vsop87
def test_generator_reproduces_the_committed_tables() -> None:
    # when
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_tables.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )

    # then
    assert result.returncode == 0, result.stdout + result.stderr
