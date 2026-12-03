"""용신 후보 — 억부용신은 상생·상극의 정의와 손으로 따진 원국, 조후용신은 「궁통보감」 본문의 첫 대목과 맞댑니다.

억부용신: 상생(목→화→토→금→수→목)과 상극(목→토→수→화→금→목)에서 일간 오행으로부터 식상(내가 생함)·재성(내가 극함)·
관성(나를 극함)·인성(나를 생함)·비겁(같은 오행)을 따로 적어 맞댑니다. 조후용신: ``tests/yongsin_quotes.py`` 의 120칸
첫 대목(위키문헌 본문 그대로)에서 표의 천간이 글에 나오는 순서와 어긋나지 않는지 봅니다. 표를 옮긴 규칙이 칸마다 글을
읽은 것이라 일부 칸은 첫 문장 밖의 대목에서 옮겼고, 그런 칸은 아래에 이유와 함께 적었습니다.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from pysaju import (
    CLIMATE_YONGSIN,
    EARTHLY_BRANCHES,
    EARTHLY_BRANCHES_HANJA,
    FIVE_ELEMENTS,
    HEAVENLY_STEMS,
    HEAVENLY_STEMS_HANJA,
    BalanceYongsin,
    ClimateYongsin,
    FourPillars,
    InvalidInputError,
    Pillar,
    Yongsin,
    calculate_four_pillars,
    get_balance_yongsin,
    get_climate_yongsin,
    get_day_master_strength,
    get_earthly_branch_element,
    get_heavenly_stem_element,
    get_yongsin,
)
from tests.yongsin_expectations import EXPECTATIONS
from tests.yongsin_quotes import QUOTES

ROOT = Path(__file__).resolve().parent.parent
STEM_HANJA = set(HEAVENLY_STEMS_HANJA)

#: 첫 문장이 표의 천간을 하나도 부르지 않아 그 뒤 대목에서 옮긴 칸
LATER_SENTENCE_CELLS = {"乙申", "丙申", "丁午", "戊辰", "戊巳", "庚卯", "庚巳", "辛寅", "癸申"}
#: 같은 칸의 뒤 문장이 순서를 바로잡아 첫 문장의 순서와 다르게 옮긴 칸 — 己申·己酉·己戌 은 뒤 문장이 「癸先丙後」,
#: 辛戌 은 「先壬後甲」, 壬未 는 「先辛後甲，次取癸水」
REORDERED_BY_LATER_SENTENCE = {"己申", "己酉", "己戌", "辛戌", "壬未"}
#: 첫 문장이 표의 천간을 용신이 아닌 자리에서 부르는 칸(이미 있다·쓰지 말라·꺼린다) 또는 책 순서가 글의 순서와 다른 칸 —
#: 乙巳 「自有丙火」, 庚巳 「巳內有戊。丙不鎔金」, 戊戌 「不可專用丙」, 戊辰 「不見丙甲癸者」(순서는 「三春」 개요),
#: 辛子 「壬丙兩透」(앞에서 꺼리는 癸·困丙火 가 나옴), 辛未 「己土當權 … 先用壬水」(己土 는 서술)
DESCRIBED_NOT_PRESCRIBED = {"乙巳", "庚巳", "戊戌", "戊辰", "辛子", "辛未"}
#: 계절 단위 개요에서 옮긴 칸 — 독립 기대값(``tests/yongsin_expectations.py``)의 표지
SEASON_LEAD_CELLS = {cell for cell, e in EXPECTATIONS.items() if e.season_lead}

#: 그 칸의 문단이 **보조**(「佐」·「輔」·「酌用」·「參酌」·「滋」·「不可少」 등)로만 든 천간 — 표에 들어가면 안 됩니다.
#: 위키문헌 oldid 2294674 의 달 문단 전체를 읽고 역할을 가른 것(주·차·보조·조건·금기·서술)에서 보조 판정만 옮겼습니다.
AUXILIARY_STEMS = {
    "甲申": "甲", "甲戌": "壬", "甲子": "丙", "乙戌": "辛", "乙巳": "丙庚辛", "丙寅": "庚", "丙辰": "甲",
    "丙巳": "庚", "丙未": "庚", "丙子": "戊甲", "丙丑": "甲", "丁午": "庚", "丁申": "丙", "丁子": "癸",
    "戊巳": "丙", "戊午": "丙", "戊子": "甲", "戊丑": "甲", "己辰": "甲", "己巳": "辛", "己午": "辛",
    "己未": "辛", "己申": "辛壬", "己酉": "辛壬", "己戌": "辛壬", "己亥": "甲丁", "己子": "甲丁",
    "己丑": "甲丁", "庚卯": "甲", "庚酉": "丙", "庚丑": "甲", "辛寅": "庚", "辛未": "庚", "辛申": "甲戊",
    "辛亥": "戊甲", "壬寅": "丙", "壬辰": "癸", "壬巳": "丙庚", "壬午": "庚辛", "壬申": "丁", "壬丑": "甲丁",
    "癸辰": "辛甲", "癸午": "壬",
}  # fmt: skip

GENERATES = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
CONTROLS = {"목": "토", "토": "수", "수": "화", "화": "금", "금": "목"}
GENERATED_BY = {v: k for k, v in GENERATES.items()}
CONTROLLED_BY = {v: k for k, v in CONTROLS.items()}


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 값을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


def pillar(korean: str) -> Pillar:
    return Pillar(HEAVENLY_STEMS[HEAVENLY_STEMS.index(korean[0])], EARTHLY_BRANCHES[EARTHLY_BRANCHES.index(korean[1])])


def four(year: str, month: str, day: str, hour: str) -> FourPillars:
    """한글 간지 네 개(``"정묘"`` …)로 네 기둥을 만듭니다."""
    return FourPillars(pillar(year), pillar(month), pillar(day), pillar(hour))


def cell_chart(cell: str) -> FourPillars:
    """한자 칸(``"甲寅"``)의 일간·월지만 맞춘 원국 — 나머지 자리는 갑자."""
    stem = HEAVENLY_STEMS[HEAVENLY_STEMS_HANJA.index(cell[0])]
    branch = EARTHLY_BRANCHES[EARTHLY_BRANCHES_HANJA.index(cell[1])]
    return four("갑자", "갑" + branch, stem + "자", "갑자")


def stem_with_element(element: str) -> str:
    return next(s for s in HEAVENLY_STEMS if get_heavenly_stem_element(s) == element)


def branch_with_element(element: str) -> str:
    return next(b for b in EARTHLY_BRANCHES if get_earthly_branch_element(b) == element)


def uniform_chart(day_stem: str, element: str) -> FourPillars:
    """일간 ``day_stem`` 말고 모든 글자(월지·일지 포함)가 오행 ``element`` 인 원국."""
    s, b = stem_with_element(element), branch_with_element(element)
    return four(s + b, s + b, day_stem + b, s + b)


def first_occurrences(quote: str) -> list[str]:
    """첫 대목에 나오는 천간을 처음 나온 순서로, 겹치지 않게."""
    seen: list[str] = []
    for ch in quote:
        if ch in STEM_HANJA and ch not in seen:
            seen.append(ch)
    return seen


# ---------------------------------------------------------------- 조후용신


def test_the_table_has_a_cell_for_every_stem_and_month() -> None:
    # when
    shape = (len(CLIMATE_YONGSIN), {len(row) for row in CLIMATE_YONGSIN}, len(QUOTES))

    # then
    assert shape == (10, {12}, 120)


@pytest.mark.parametrize("cell", sorted(QUOTES))
def test_climate_stems_follow_the_order_of_the_book_lead_sentence(cell: str) -> None:
    # given
    named = first_occurrences(QUOTES[cell][1])

    # when
    stems = [HEAVENLY_STEMS_HANJA[HEAVENLY_STEMS.index(s)] for s in get_climate_yongsin(cell_chart(cell)).stems]

    # then
    # 첫 문장에 나오는 표의 천간은 문장의 순서와 같아야 한다(뒤 문장이 순서를 바로잡은 칸만 예외)
    in_quote = [s for s in stems if s in named]
    expected = sorted(in_quote, key=named.index)
    assert in_quote == expected or cell in REORDERED_BY_LATER_SENTENCE | DESCRIBED_NOT_PRESCRIBED


@pytest.mark.parametrize("cell", sorted(AUXILIARY_STEMS))
def test_stems_the_book_gives_only_as_auxiliary_are_not_in_the_table(cell: str) -> None:
    # when
    stems = [HEAVENLY_STEMS_HANJA[HEAVENLY_STEMS.index(s)] for s in get_climate_yongsin(cell_chart(cell)).stems]

    # then
    assert [s for s in stems if s in AUXILIARY_STEMS[cell]] == []


@pytest.mark.parametrize("cell", sorted(EXPECTATIONS))
def test_every_cell_matches_the_independently_derived_expectation_and_season_flag(cell: str) -> None:
    # given
    expected = EXPECTATIONS[cell]

    # when
    result = get_climate_yongsin(cell_chart(cell))
    stems = "".join(HEAVENLY_STEMS_HANJA[HEAVENLY_STEMS.index(s)] for s in result.stems)

    # then
    # 순서가 같은 문단에서 갈리는 칸은 천간 집합만 맞댑니다
    comparable = (
        (stems, result.from_season_lead) if expected.order_certain else (sorted(stems), result.from_season_lead)
    )
    wanted = (
        (expected.stems, expected.season_lead)
        if expected.order_certain
        else (sorted(expected.stems), expected.season_lead)
    )
    assert comparable == wanted


def test_the_independent_expectations_cover_every_cell_with_a_decisive_sentence() -> None:
    # when
    quoted = {cell: bool(e.source_quote) for cell, e in EXPECTATIONS.items()}

    # then
    assert set(EXPECTATIONS) == set(QUOTES)
    assert quoted == dict.fromkeys(QUOTES, True)


def test_no_cell_is_empty_now_that_the_ding_fire_months_use_the_season_lead() -> None:
    # when
    empty = [cell for cell, e in EXPECTATIONS.items() if not e.stems]

    # then
    assert empty == []


def test_the_documented_table_is_the_table_in_the_code() -> None:
    # given
    guide = (ROOT / "docs" / "four-pillars.md").read_text(encoding="utf-8")
    rows = [
        f"| {stem} | " + " | ".join(cell or "—" for cell in row) + " |"
        for stem, row in zip(HEAVENLY_STEMS, CLIMATE_YONGSIN, strict=True)
    ]

    # when
    missing = [row for row in rows if row not in guide]

    # then
    assert missing == []


@pytest.mark.parametrize(
    ("cell", "stems"),
    [
        ("甲戌", "丁癸"),
        ("甲子", "丁庚"),
        ("乙巳", "癸"),
        ("乙申", "己"),
        ("庚卯", "丁"),
        ("庚巳", "壬戊丙"),
        ("庚酉", "丁甲"),
        ("辛未", "壬己"),
        ("壬寅", "庚"),
        ("壬午", "癸"),
        ("癸辰", "丙"),
        ("丁酉", "甲庚丙"),
        ("丁戌", "甲庚"),
        ("丁子", "庚甲"),
    ],
)
def test_the_cells_the_review_asked_about_are_pinned(cell: str, stems: str) -> None:
    # when
    result = "".join(HEAVENLY_STEMS_HANJA[HEAVENLY_STEMS.index(s)] for s in get_climate_yongsin(cell_chart(cell)).stems)

    # then
    assert result == stems


@pytest.mark.parametrize(
    ("cell", "stems"),
    [
        ("甲子", "丁庚"),
        ("丙未", "壬"),
        ("丙子", "壬"),
        ("甲午", "癸丁庚"),
        ("甲未", "丁庚"),
        ("壬午", "癸"),
        ("辛未", "壬己"),
    ],
)
def test_pinned_cells_keep_only_primary_and_secondary_stems(cell: str, stems: str) -> None:
    # when
    result = "".join(HEAVENLY_STEMS_HANJA[HEAVENLY_STEMS.index(s)] for s in get_climate_yongsin(cell_chart(cell)).stems)

    # then
    assert result == stems


@pytest.mark.parametrize("cell", sorted(set(QUOTES) - LATER_SENTENCE_CELLS - {"丁酉", "丁戌", "丁子"}))
def test_the_first_climate_stem_is_named_in_the_lead_sentence(cell: str) -> None:
    # when
    first = HEAVENLY_STEMS_HANJA[HEAVENLY_STEMS.index(get_climate_yongsin(cell_chart(cell)).stems[0])]

    # then
    assert first in QUOTES[cell][1]


@pytest.mark.parametrize("cell", sorted(LATER_SENTENCE_CELLS - DESCRIBED_NOT_PRESCRIBED))
def test_cells_taken_from_later_sentences_name_none_of_their_stems_in_the_lead(cell: str) -> None:
    # given
    stems = [HEAVENLY_STEMS_HANJA[HEAVENLY_STEMS.index(s)] for s in get_climate_yongsin(cell_chart(cell)).stems]

    # when
    named_in_lead = [s for s in stems if s in QUOTES[cell][1][1:] and s != cell[0]]

    # then
    assert named_in_lead == []


@pytest.mark.parametrize("cell", ["丁酉", "丁戌", "丁子"])
def test_the_book_gives_a_special_pattern_for_these_ding_fire_months(cell: str) -> None:
    # when
    stems = get_climate_yongsin(cell_chart(cell)).stems

    # then
    # 정화 酉(팔)·戌(구)·子(십일)월의 달 문단 첫 문장은 「棄命從財」·「傷官傷盡」·「棄命從殺」 같은 특수한 경우만
    # 말합니다. 그래서 일반 용신은 계절 개요(「三秋丁火 … 耑用甲木」·「三冬丁火微寒，耑用庚甲」)에서 가져오고
    # 계절 개요 칸으로 표시합니다
    result = get_climate_yongsin(cell_chart(cell))
    assert "從" in QUOTES[cell][1] or "傷盡" in QUOTES[cell][1]
    assert (stems != (), result.from_season_lead) == (True, True)


@pytest.mark.parametrize("cell", sorted(QUOTES))
def test_only_the_season_lead_cells_are_flagged(cell: str) -> None:
    # when
    flagged = get_climate_yongsin(cell_chart(cell)).from_season_lead

    # then
    assert flagged == (cell in SEASON_LEAD_CELLS)


def test_climate_yongsin_of_a_hand_worked_chart() -> None:
    # given
    # 1987-03-08 07:40 정묘·계묘·병진·임진: 병화 일간, 묘월 — 「二月丙火 … 耑用壬水」.
    # 천간 정·계·병·임 가운데 임이 드러남
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when
    result = get_climate_yongsin(saju)

    # then
    assert result == ClimateYongsin(("임",), ("수",), ("임",), False)


def test_climate_stems_that_are_not_on_the_surface_are_not_revealed() -> None:
    # given
    # 갑목 일간·인월 「得丙癸逢」: 병과 계 둘 다 천간에 없으면 드러난 것이 없다
    chart = four("경자", "무인", "갑진", "경오")

    # when
    result = get_climate_yongsin(chart)

    # then
    assert (result.stems, result.elements, result.revealed) == (("병", "계"), ("화", "수"), ())


def test_revealed_follows_the_book_order_not_the_chart_order() -> None:
    # given
    # 위 원국에서 연간을 계, 시간을 병으로 바꾸면 천간에는 계가 먼저(연) 병이 나중(시)에 놓이지만 책의 순서는 병·계
    chart = four("계해", "무인", "갑진", "병오")

    # when
    result = get_climate_yongsin(chart)

    # then
    assert result.revealed == ("병", "계")


def test_elements_are_listed_once_in_first_appearance_order() -> None:
    # when
    result = get_climate_yongsin(cell_chart("庚寅"))

    # then
    # 경금 인월: 丙甲丁 — 병(화)·갑(목)·정(화). 오행은 화·목
    assert (result.stems, result.elements) == (("병", "갑", "정"), ("화", "목"))


# ---------------------------------------------------------------- 억부용신


@pytest.mark.parametrize("stem", HEAVENLY_STEMS)
def test_a_strong_day_master_is_drained_by_output_wealth_and_officer_elements(stem: str) -> None:
    # given
    element = get_heavenly_stem_element(stem)
    chart = uniform_chart(stem, element)

    # when
    result = get_balance_yongsin(chart)

    # then
    assert (result.level, result.groups) == ("신강", ("식상", "재성", "관성"))
    assert result.elements == (GENERATES[element], CONTROLS[element], CONTROLLED_BY[element])


@pytest.mark.parametrize("stem", HEAVENLY_STEMS)
def test_a_weak_day_master_is_helped_by_resource_and_peer_elements(stem: str) -> None:
    # given
    element = get_heavenly_stem_element(stem)
    chart = uniform_chart(stem, CONTROLS[element])

    # when
    result = get_balance_yongsin(chart)

    # then
    assert (result.level, result.groups) == ("신약", ("인성", "비겁"))
    assert result.elements == (GENERATED_BY[element], element)


def test_balance_yongsin_of_a_hand_worked_chart() -> None:
    # when
    result = get_balance_yongsin(calculate_four_pillars(1987, 3, 8, 7, 40))

    # then
    # 병화 일간은 신약(득령만 얻음) — 인성은 화를 생하는 목, 비겁은 화
    assert result == BalanceYongsin("신약", ("인성", "비겁"), ("목", "화"))


def test_balance_yongsin_follows_the_strength_method() -> None:
    # given
    # 갑목 일간이 득령·득지 없이 나머지 다섯 글자가 모두 돕는 사주 — gains 는 신약, majority 는 신강
    chart = four("임자", "계축", "갑진", "갑인")

    # when
    gains = get_balance_yongsin(chart)
    majority = get_balance_yongsin(chart, method="majority")

    # then
    assert (gains.level, majority.level) == (get_day_master_strength(chart).level, "신강")
    assert (gains.groups, majority.groups) == (("인성", "비겁"), ("식상", "재성", "관성"))


# ---------------------------------------------------------------- 함께, 결과, 입력 검증


def test_get_yongsin_bundles_both_and_the_result_carries_it() -> None:
    # when
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    assert saju.yongsin == get_yongsin(saju)
    assert saju.yongsin == Yongsin(get_balance_yongsin(saju), get_climate_yongsin(saju))


def test_get_yongsin_passes_the_method_to_the_balance_yongsin() -> None:
    # given
    chart = four("임자", "계축", "갑진", "갑인")

    # when
    result = get_yongsin(chart, method="majority")

    # then
    assert result.balance.level == "신강"
    assert result.climate == get_climate_yongsin(chart)


@pytest.mark.parametrize("fn", [get_balance_yongsin, get_climate_yongsin, get_yongsin])
@pytest.mark.parametrize("bad", ["정묘", None, ("정", "묘")], ids=repr)
def test_functions_require_four_pillars(fn: Callable[..., object], bad: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="FourPillars"):
        fn(bad)


@pytest.mark.parametrize("fn", [get_balance_yongsin, get_yongsin])
@pytest.mark.parametrize("method", ["weighted", "", "Gains"])
def test_unknown_strength_method_string_is_invalid(fn: Callable[..., object], method: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="method"):
        _loose(fn)(four("갑자", "갑자", "갑자", "갑자"), method=method)


@pytest.mark.parametrize("fn", [get_balance_yongsin, get_yongsin])
@pytest.mark.parametrize("bad", [None, 1, True, b"gains"], ids=repr)
def test_a_non_string_strength_method_raises_type_error(fn: Callable[..., object], bad: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(fn)(four("갑자", "갑자", "갑자", "갑자"), method=bad)


def test_method_is_keyword_only() -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(get_balance_yongsin)(four("갑자", "갑자", "갑자", "갑자"), "majority")


def test_five_elements_are_all_covered_by_the_independent_cycle_tables() -> None:
    # when
    covered = (set(GENERATES), set(CONTROLS))

    # then
    assert covered == (set(FIVE_ELEMENTS), set(FIVE_ELEMENTS))


# ---------------------------------------------------------------- 실제 원국 · 관법의 출처 보존


def test_balance_yongsin_keeps_the_method_it_came_from() -> None:
    # given
    chart = four("임자", "계축", "갑진", "갑인")

    # when
    gains = get_balance_yongsin(chart)
    majority = get_balance_yongsin(chart, method="majority")

    # then
    # 같은 원국에서 후보가 반대로 갈리므로, 결과가 어느 관법에서 나왔는지 필드로 따라갈 수 있어야 한다
    assert (gains.method, majority.method) == ("gains", "majority")
    assert (gains.groups, majority.groups) == (("인성", "비겁"), ("식상", "재성", "관성"))


def test_a_real_chart_gives_both_candidates_and_does_not_choose_between_them() -> None:
    # given
    # 2003-10-30 16:15 계미·임술·병자·병신. 병화 일간은 득령·득지·득세를 못 얻어 신약(억부: 인성 목·비겁 화).
    # 「궁통보감」 丙火 九月: 「必须先用甲木，次取壬水」 — 조후는 목·수. 월간 임이 천간에 드러남
    saju = calculate_four_pillars(2003, 10, 30, 16, 15)

    # when
    result = get_yongsin(saju)

    # then
    assert result.balance == BalanceYongsin("신약", ("인성", "비겁"), ("목", "화"), "gains")
    assert result.climate == ClimateYongsin(("갑", "임"), ("목", "수"), ("임",), False)
    assert saju.yongsin == result
