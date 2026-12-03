"""납음오행 — 기대값은 손으로 옮긴 이름표, 규칙(오행 암산법), 간지 산술, 손으로 따진 원국입니다.

이름표는 우리 ``pysaju.constants.NAYIN`` 과 따로, 간지 두 개씩 묶어 한글로 다시 적었습니다. 이름의 글자는
``lunar_python`` 의 표와도 맞댑니다(``tests/test_crossvalidation.py``).
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    FourPillars,
    InvalidInputError,
    Pillar,
    calculate_four_pillars,
    get_nayin,
    get_nayin_chart,
)
from pysaju.constants import NAYIN_HANJA
from pysaju.ganji import pillar_at


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 값을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


#: 간지 쌍 → 납음 이름. 60갑자 순서대로 두 개씩 한 이름을 나눠 가집니다.
LITERATURE_PAIRS = {
    ("갑자", "을축"): "해중금", ("병인", "정묘"): "노중화", ("무진", "기사"): "대림목",
    ("경오", "신미"): "노방토", ("임신", "계유"): "검봉금", ("갑술", "을해"): "산두화",
    ("병자", "정축"): "간하수", ("무인", "기묘"): "성두토", ("경진", "신사"): "백랍금",
    ("임오", "계미"): "양류목", ("갑신", "을유"): "천중수", ("병술", "정해"): "옥상토",
    ("무자", "기축"): "벽력화", ("경인", "신묘"): "송백목", ("임진", "계사"): "장류수",
    ("갑오", "을미"): "사중금", ("병신", "정유"): "산하화", ("무술", "기해"): "평지목",
    ("경자", "신축"): "벽상토", ("임인", "계묘"): "금박금", ("갑진", "을사"): "복등화",
    ("병오", "정미"): "천하수", ("무신", "기유"): "대역토", ("경술", "신해"): "차천금",
    ("임자", "계축"): "상자목", ("갑인", "을묘"): "대계수", ("병진", "정사"): "사중토",
    ("무오", "기미"): "천상화", ("경신", "신유"): "석류목", ("임술", "계해"): "대해수",
}  # fmt: skip
LITERATURE = {pair: name for pairs, name in LITERATURE_PAIRS.items() for pair in pairs}

#: 이름의 마지막 글자 → 오행
ELEMENT_OF_LAST_CHAR = {"금": "금", "목": "목", "수": "수", "화": "화", "토": "토"}


def rule_element(stem: str, branch: str) -> str:
    """오행수 암산법 — 천간(갑을 1·병정 2·무기 3·경신 4·임계 5)과 지지(자축오미 0·인묘신유 1·진사술해 2)의 수를
    더해 5 를 넘으면 5 를 빼고, 1 금·2 수·3 화·4 토·5 목 으로 읽습니다. 이름표와 따로 오행을 검산합니다."""
    stem_value = HEAVENLY_STEMS.index(stem) // 2 + 1
    branch_value = {0: 0, 1: 0, 6: 0, 7: 0, 2: 1, 3: 1, 8: 1, 9: 1}.get(EARTHLY_BRANCHES.index(branch), 2)
    total = stem_value + branch_value
    return "금수화토목"[(total - 1 if total <= 5 else total - 6)]


@pytest.mark.parametrize(("pair", "name"), sorted(LITERATURE.items()))
def test_every_sexagenary_pair_gets_its_literature_name(pair: str, name: str) -> None:
    # when
    nayin = get_nayin(pair[0], pair[1])

    # then
    assert nayin.name == name


def test_the_name_table_covers_all_sixty_pairs() -> None:
    # when
    pairs, names = len(LITERATURE), set(LITERATURE.values())

    # then
    assert (pairs, len(names)) == (60, 30)


@pytest.mark.parametrize("index", range(60))
def test_element_agrees_with_the_last_character_and_the_counting_rule(index: int) -> None:
    # given
    pillar = pillar_at(index)

    # when
    nayin = get_nayin(pillar.heavenly_stem, pillar.earthly_branch)

    # then
    assert (nayin.element, nayin.element) == (ELEMENT_OF_LAST_CHAR[nayin.name[-1]], rule_element(*pillar.korean))


@pytest.mark.parametrize("index", range(0, 60, 2))
def test_the_two_pairs_of_a_couple_share_the_same_nayin(index: int) -> None:
    # when
    first, second = (get_nayin(p.heavenly_stem, p.earthly_branch) for p in (pillar_at(index), pillar_at(index + 1)))

    # then
    assert first == second


@pytest.mark.parametrize("index", range(60))
def test_the_sixty_cycle_repeats_every_sixty_steps(index: int) -> None:
    # when
    now, later = (get_nayin(p.heavenly_stem, p.earthly_branch) for p in (pillar_at(index), pillar_at(index + 60)))

    # then
    assert now == later


def test_hanja_is_given_with_the_name() -> None:
    # when
    nayin = get_nayin("갑", "자")

    # then
    assert (nayin.name, nayin.hanja, nayin.element) == ("해중금", "海中金", "금")


@pytest.mark.parametrize(("stem", "branch"), [("갑", "축"), ("을", "자"), ("병", "묘")])
def test_a_pair_outside_the_sixty_cycle_is_rejected(stem: str, branch: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="60갑자"):
        get_nayin(stem, branch)


@pytest.mark.parametrize(("stem", "branch"), [("a", "자"), ("갑", "x")])
def test_an_unknown_character_is_rejected(stem: str, branch: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        get_nayin(stem, branch)


def test_the_chart_follows_the_four_pillars() -> None:
    # given
    # 1987-03-08 07:40 은 정묘연주·계묘월주·병진일주·임진시주(docs/four-pillars.md)
    pillars = FourPillars(Pillar("정", "묘"), Pillar("계", "묘"), Pillar("병", "진"), Pillar("임", "진"))

    # when
    chart = get_nayin_chart(pillars)

    # then
    # 정묘 노중화 · 계묘 금박금 · 병진 사중토 · 임진 장류수 — 이름표를 손으로 따라가 얻은 값
    assert (chart.year.name, chart.month.name, chart.day.name, chart.hour.name) == (
        "노중화",
        "금박금",
        "사중토",
        "장류수",
    )


def test_the_calculated_result_carries_the_chart() -> None:
    # when
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    assert saju.nayin == get_nayin_chart(saju)
    assert saju.nayin.day.name == "사중토"


def test_the_chart_rejects_a_non_pillars_argument() -> None:
    # when & then
    with pytest.raises(TypeError, match="FourPillars"):
        _loose(get_nayin_chart)("갑자")


#: 「삼명통회」 권1(NLC416-13jh000156 영인본, PDF 35~36쪽·인쇄쪽 一九~二〇)에서 읽은 납음 이름 서른 — 쌍 순서대로.
#: 갑신·을유는 영인본이 「井泉水」 라 적습니다(우리 표는 통용 이름 「泉中水」).
SANMING_TONGHUI_HANJA = (
    "海中金", "爐中火", "大林木", "路傍土", "劍鋒金", "山頭火", "澗下水", "城頭土", "白鑞金", "楊柳木",
    "井泉水", "屋上土", "霹靂火", "松柏木", "長流水", "沙中金", "山下火", "平地木", "壁上土", "金箔金",
    "覆燈火", "天河水", "大驛土", "釵釧金", "桑柘木", "大溪水", "沙中土", "天上火", "石榴木", "大海水",
)  # fmt: skip


def test_hanja_names_agree_with_the_sanming_tonghui_scan_except_the_one_variant() -> None:
    # when
    differing = [
        (i, ours, theirs)
        for i, (ours, theirs) in enumerate(zip(NAYIN_HANJA, SANMING_TONGHUI_HANJA, strict=True))
        if ours != theirs
    ]

    # then
    assert differing == [(10, "泉中水", "井泉水")]
