"""문서의 데이터 표가 코드와 같은지 — **어느 섹션의 어느 표인지까지** 검사합니다.

문서 전체에 같은 줄이 있는지만 보면, 다른 섹션(예: 십이운성 표)에 잘못 들어간 행이나 제자리에 남은 옛 값을
놓칩니다. 그래서 섹션 범위를 찾고, 그 안의 표의 머리글·행 수·칸 수·일간 순서를 확인한 뒤 120칸을 순서까지 코드와
맞댑니다.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from pysaju import EARTHLY_BRANCHES, HEAVENLY_STEMS, TWELVE_STAGES, get_twelve_stage
from pysaju.constants import CLIMATE_YONGSIN

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "docs" / "four-pillars.md"
needs_docs = pytest.mark.skipif(not GUIDE.is_file(), reason="docs/ 가 없는 환경(sdist 등)")

MONTHS = ("인월", "묘월", "진월", "사월", "오월", "미월", "신월", "유월", "술월", "해월", "자월", "축월")
CLIMATE_HEADER = ("일간", *MONTHS)
STAGE_HEADER = ("천간", *EARTHLY_BRANCHES)
EMPTY = "—"


def section(text: str, heading: str, level: int) -> str:
    """``heading``(``#`` 를 ``level`` 개 붙인 제목) 아래부터 같거나 더 높은 제목 앞까지. 없으면 빈 문자열."""
    marks = "#" * level
    start = text.find(f"\n{marks} {heading}\n")
    if start < 0:
        return ""
    rest = text[start + 1 :]
    end = re.search(rf"\n#{{1,{level}}} ", rest[len(marks) + len(heading) + 3 :])
    return rest if end is None else rest[: len(marks) + len(heading) + 3 + end.start()]


def first_table(body: str, first_header_cell: str) -> list[list[str]]:
    """``body`` 에서 머리글 첫 칸이 ``first_header_cell`` 인 표를 줄마다 칸으로 쪼개 돌려줍니다(머리글·구분선 포함)."""
    lines = body.split("\n")
    starts = [i for i, line in enumerate(lines) if line.startswith(f"| {first_header_cell} |")]
    if not starts:
        return []
    table: list[list[str]] = []
    for line in lines[starts[0] :]:
        if not line.startswith("|"):
            break
        table.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return table


def climate_table_problems(text: str) -> list[str]:
    """``## 용신`` → ``### 조후용신`` 의 표가 :data:`CLIMATE_YONGSIN` 과 어긋난 곳(없으면 빈 목록)."""
    body = section(section(text, "용신", 2), "조후용신", 3)
    table = first_table(body, "일간")
    if not table:
        return ["## 용신 아래 ### 조후용신 에서 표를 찾지 못함"]
    problems: list[str] = []
    if tuple(table[0]) != CLIMATE_HEADER:
        problems.append(f"머리글이 {CLIMATE_HEADER} 가 아님: {table[0]}")
    rows = table[2:]  # 구분선 건너뜀
    if len(rows) != len(HEAVENLY_STEMS):
        problems.append(f"행이 {len(HEAVENLY_STEMS)}개여야 하는데 {len(rows)}개")
    stems = [row[0] for row in rows]
    if stems != list(HEAVENLY_STEMS):
        problems.append(f"일간 순서가 갑~계가 아님(중복·누락 포함): {stems}")
    for row, expected in zip(rows, CLIMATE_YONGSIN, strict=False):
        if len(row) != 1 + len(MONTHS):
            problems.append(f"{row[0]} 행의 칸이 {1 + len(MONTHS)}개가 아님: {len(row)}개")
            continue
        problems += [
            f"{row[0]}·{month}: 문서 {cell!r} ≠ 코드 {code!r}"
            for month, cell, code in zip(MONTHS, row[1:], expected, strict=True)
            if (cell if cell != EMPTY else "") != code
        ]
    return problems


# ---------------------------------------------------------------- 실제 문서


@needs_docs
def test_the_climate_table_in_the_guide_is_exactly_the_table_in_the_code() -> None:
    # given
    text = GUIDE.read_text(encoding="utf-8")

    # when
    problems = climate_table_problems(text)

    # then
    assert problems == []


@needs_docs
def test_the_twelve_stage_table_in_the_guide_is_the_stage_function_for_every_stem_and_branch() -> None:
    # given
    text = GUIDE.read_text(encoding="utf-8")
    table = first_table(section(section(text, "12운성", 2), "쓰는 표", 3), "천간")
    rows = {row[0]: row[1:] for row in table[2:]}

    # when
    wrong = [
        (label, branch, cell)
        for label, cells in rows.items()
        for stem in label.split(" · ")
        for branch, cell in zip(EARTHLY_BRANCHES, cells, strict=True)
        if get_twelve_stage(stem, branch) != cell.replace("*", "")
    ]

    # then
    labels = sorted(["갑", "을", "병 · 무", "정 · 기", "경", "신", "임", "계"])
    assert (list(table[0]), sorted(rows), wrong) == (list(STAGE_HEADER), labels, [])


@needs_docs
def test_every_stage_name_in_the_guide_table_is_a_real_stage() -> None:
    # given
    text = GUIDE.read_text(encoding="utf-8")
    table = first_table(section(section(text, "12운성", 2), "쓰는 표", 3), "천간")

    # when
    names = {cell.replace("*", "") for row in table[2:] for cell in row[1:]}

    # then
    assert names <= set(TWELVE_STAGES)


# ---------------------------------------------------------------- 검증이 잘못된 표를 잡는지(회귀)


def good_climate_row(index: int) -> str:
    return f"| {HEAVENLY_STEMS[index]} | " + " | ".join(cell or EMPTY for cell in CLIMATE_YONGSIN[index]) + " |"


def guide(rows: list[str], *, header: str | None = None, extra_section: str = "") -> str:
    """조후용신 표를 담은 최소 문서 — ``rows`` 를 그대로 넣습니다."""
    head = header or "| " + " | ".join(CLIMATE_HEADER) + " |"
    separator = "| " + " | ".join("---" for _ in CLIMATE_HEADER) + " |"
    table = "\n".join([head, separator, *rows])
    return f"# 사주 계산\n\n{extra_section}\n## 용신\n\n### 조후용신\n\n{table}\n\n### 넣지 않은 것\n\n끝\n\n## 대운\n"


def good_rows() -> list[str]:
    return [good_climate_row(i) for i in range(len(HEAVENLY_STEMS))]


def test_a_correct_table_has_no_problems() -> None:
    # when
    problems = climate_table_problems(guide(good_rows()))

    # then
    assert problems == []


def test_a_wrong_cell_is_found() -> None:
    # given
    rows = good_rows()
    rows[0] = rows[0].replace("丙癸", "丙壬", 1)

    # when
    problems = climate_table_problems(guide(rows))

    # then
    assert problems == ["갑·인월: 문서 '丙壬' ≠ 코드 '丙癸'"]


def test_a_correct_row_that_exists_only_in_another_section_does_not_save_a_wrong_table() -> None:
    # given
    # 올바른 갑 행은 십이운성 같은 다른 섹션에 있고, 조후용신 섹션의 갑 행은 옛 값입니다
    rows = good_rows()
    rows[0] = rows[0].replace("丙癸", "丙壬", 1)
    other = "## 12운성\n\n" + good_climate_row(0) + "\n"

    # when
    problems = climate_table_problems(guide(rows, extra_section=other))

    # then
    assert problems == ["갑·인월: 문서 '丙壬' ≠ 코드 '丙癸'"]


def test_correct_rows_in_the_wrong_section_only_are_not_enough() -> None:
    # given
    text = "# 사주 계산\n\n## 12운성\n\n" + "\n".join(good_rows()) + "\n\n## 용신\n\n### 조후용신\n\n표 없음\n"

    # when
    problems = climate_table_problems(text)

    # then
    assert problems == ["## 용신 아래 ### 조후용신 에서 표를 찾지 못함"]


def test_swapped_stems_are_found() -> None:
    # given
    rows = good_rows()
    rows[0], rows[1] = rows[1], rows[0]

    # when
    problems = climate_table_problems(guide(rows))

    # then
    assert any(problem.startswith("일간 순서가 갑~계가 아님") for problem in problems)


def test_swapped_month_columns_in_the_header_are_found() -> None:
    # given
    months = list(CLIMATE_HEADER)
    months[1], months[2] = months[2], months[1]
    header = "| " + " | ".join(months) + " |"

    # when
    problems = climate_table_problems(guide(good_rows(), header=header))

    # then
    assert problems == [f"머리글이 {CLIMATE_HEADER} 가 아님: {months}"]


def test_swapped_month_columns_in_a_row_are_found() -> None:
    # given
    # 갑 행의 인월(丙癸)과 묘월(庚) 칸을 맞바꿈
    rows = good_rows()
    cells = rows[0].strip("| ").split(" | ")
    cells[1], cells[2] = cells[2], cells[1]
    rows[0] = "| " + " | ".join(cells) + " |"

    # when
    problems = climate_table_problems(guide(rows))

    # then
    assert problems == ["갑·인월: 문서 '庚' ≠ 코드 '丙癸'", "갑·묘월: 문서 '丙癸' ≠ 코드 '庚'"]


def test_a_missing_row_is_found() -> None:
    # given
    rows = good_rows()
    del rows[4]

    # when
    problems = climate_table_problems(guide(rows))

    # then
    assert problems[0] == "행이 10개여야 하는데 9개"
    assert any(problem.startswith("일간 순서가 갑~계가 아님") for problem in problems)


def test_a_duplicated_row_is_found() -> None:
    # given
    rows = good_rows()
    rows.insert(1, rows[0])

    # when
    problems = climate_table_problems(guide(rows))

    # then
    assert problems[0] == "행이 10개여야 하는데 11개"


def test_a_row_with_a_missing_cell_is_found() -> None:
    # given
    rows = good_rows()
    rows[3] = rows[3].rsplit(" | ", 1)[0] + " |"

    # when
    problems = climate_table_problems(guide(rows))

    # then
    assert problems == ["정 행의 칸이 13개가 아님: 12개"]


def test_the_old_overwrite_of_the_twelve_stage_table_would_be_caught() -> None:
    # given
    # 조후 데이터가 십이운성 표의 행을 덮어쓴 문서 — 십이운성 표 검사가 잡아야 합니다
    damaged = "| 갑 | " + " | ".join(CLIMATE_YONGSIN[0]) + " |"
    cells = [cell.replace("*", "") for cell in damaged.strip("|").split("|")]

    # when
    stage_names = {c.strip() for c in cells[1:]}

    # then
    assert not stage_names <= set(TWELVE_STAGES)
