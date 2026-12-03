"""격국 — 기대값은 월령 규칙의 정의(건록·양인 표, 정기의 십신, 투출 우선)와 손으로 따진 원국입니다.

판정 틀이 통용 관법이라(docs/four-pillars.md 의 "격국") 문헌 표가 아니라 정의에서 손으로 따진 값으로 맞댑니다.
건록·양인 자리는 우리 상수와 따로, 십간록(「삼명통회」·「연해자평」)과 양인(건록 앞 한 칸)을 글자로 다시 적었습니다.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

import pytest

from pysaju import (
    EARTHLY_BRANCHES,
    GYEOKGUK,
    GYEOKGUK_HANJA,
    HEAVENLY_STEMS,
    FourPillars,
    Gyeokguk,
    GyeokgukCandidate,
    InvalidInputError,
    Pillar,
    calculate_four_pillars,
    get_gyeokguk,
    get_hidden_stems,
    get_ten_god,
)


def pillar(korean: str) -> Pillar:
    return Pillar(HEAVENLY_STEMS[HEAVENLY_STEMS.index(korean[0])], EARTHLY_BRANCHES[EARTHLY_BRANCHES.index(korean[1])])


def four(year: str, month: str, day: str, hour: str) -> FourPillars:
    """한글 간지 네 개(``"정묘"`` …)로 네 기둥을 만듭니다."""
    return FourPillars(pillar(year), pillar(month), pillar(day), pillar(hour))


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 값을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


#: 일간 → 건록 지지(십간록). 무·기는 병·정을 따라 사·오(화토동법)
PROSPERITY = {
    "갑": "인",
    "을": "묘",
    "병": "사",
    "정": "오",
    "무": "사",
    "기": "오",
    "경": "신",
    "신": "유",
    "임": "해",
    "계": "자",
}
#: 양간 → 양인 지지(건록 앞 한 칸). 갑 묘·병 오·무 오·경 유·임 자
BLADE = {"갑": "묘", "병": "오", "무": "오", "경": "유", "임": "자"}
PEERS = ("비견", "겁재")
GOD_TO_GYEOK = {
    "식신": "식신격", "상관": "상관격", "편재": "편재격", "정재": "정재격",
    "편관": "편관격", "정관": "정관격", "편인": "편인격", "정인": "정인격",
}  # fmt: skip


def core(result: Gyeokguk) -> Gyeokguk:
    """대표 격국의 여섯 필드만 — 후보 목록(``candidates``)은 따로 검증합니다."""
    return dataclasses.replace(result, candidates=())


def quiet_stems_for(branch: str) -> str:
    """월지 ``branch`` 의 지장간에 없는 천간 하나 — 연간·월간·시간을 이것으로 채우면 투출이 없습니다."""
    hidden = get_hidden_stems(branch).stems
    return next(stem for stem in HEAVENLY_STEMS if stem not in hidden)


def quiet_chart(day_stem: str, month_branch: str) -> FourPillars:
    """투출이 없는 원국 — 연·월·시의 천간을 월령 지장간에 없는 천간으로 채웁니다(간지 짝은 맞추지 않습니다)."""
    quiet = quiet_stems_for(month_branch)
    return four(quiet + "자", quiet + month_branch, day_stem + "자", quiet + "자")


# ---------------------------------------------------------------- 월지의 자리로 정하는 격


@pytest.mark.parametrize(("stem", "branch"), sorted(PROSPERITY.items()))
def test_month_branch_at_the_prosperity_position_is_a_geonrok_geok(stem: str, branch: str) -> None:
    # when
    result = get_gyeokguk(four("갑자", "갑" + branch, stem + "자", "갑자"))

    # then
    assert (result.name, result.reason, result.ten_god, result.stem, result.slot) == (
        "건록격",
        "prosperity",
        None,
        None,
        None,
    )


@pytest.mark.parametrize(("stem", "branch"), sorted(BLADE.items()))
def test_month_branch_at_a_yang_stems_blade_position_is_a_yangin_geok(stem: str, branch: str) -> None:
    # when
    result = get_gyeokguk(four("갑자", "갑" + branch, stem + "자", "갑자"))

    # then
    assert (result.name, result.reason, result.hanja) == ("양인격", "blade", "陽刃格")


@pytest.mark.parametrize(("stem", "branch"), [("을", "진"), ("정", "미"), ("기", "미"), ("신", "술"), ("계", "축")])
def test_a_yin_stem_has_no_yangin_geok_at_the_position_before_its_prosperity(stem: str, branch: str) -> None:
    # when
    result = get_gyeokguk(quiet_chart(stem, branch))

    # then
    assert result.name != "양인격"


# ---------------------------------------------------------------- 투출이 없을 때 — 정기의 십신


@pytest.mark.parametrize("stem", HEAVENLY_STEMS)
@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_without_reveals_the_geok_follows_the_main_stems_ten_god(stem: str, branch: str) -> None:
    # given
    main = get_hidden_stems(branch).main
    god = get_ten_god(stem, main)
    expected = (
        "건록격"
        if PROSPERITY[stem] == branch
        else "양인격"
        if BLADE.get(stem) == branch
        else "월겁격"
        if god in PEERS
        else GOD_TO_GYEOK[god]
    )

    # when
    result = get_gyeokguk(quiet_chart(stem, branch))

    # then
    assert result.name == expected


@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_the_main_source_agrees_with_revealed_when_nothing_is_revealed(branch: str) -> None:
    # given
    chart = quiet_chart("병", branch)

    # when
    revealed, main = get_gyeokguk(chart), get_gyeokguk(chart, source="main")

    # then
    assert revealed == main


# ---------------------------------------------------------------- 손으로 따진 원국


def test_spring_chart_without_reveal_takes_the_main_stem() -> None:
    # given
    # 1987-03-08 07:40 정묘·계묘·병진·임진: 병화 일간, 월지 묘는 병의 록(사)도 인(오)도 아님.
    # 묘의 지장간은 을(정기)·갑(여기)인데 천간 정·계·병·임 어디에도 없어 정기 을(정인)로 정인격
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when
    result = get_gyeokguk(saju)

    # then
    assert core(result) == Gyeokguk("정인격", "main", "정인", "을", "main", ())
    assert saju.gyeokguk == result


def test_winter_chart_is_a_yangin_geok() -> None:
    # when
    result = get_gyeokguk(calculate_four_pillars(1987, 12, 9, 3, 30))

    # then
    # 임수 일간, 월지 자 — 임의 건록 해 앞 한 칸이 자
    assert core(result) == Gyeokguk("양인격", "blade", None, None, None, ())


def test_a_hidden_stem_on_the_surface_decides_the_geok() -> None:
    # when
    result = get_gyeokguk(calculate_four_pillars(2000, 1, 1, 0, 0))

    # then
    # 기묘·병자·무오·임자: 무토 일간, 월지 자의 지장간은 계(정기, 정재)·임(여기, 편재). 정기 계는 천간에 없고
    # 여기 임이 시간에 드러나 편재격
    assert core(result) == Gyeokguk("편재격", "revealed", "편재", "임", "initial", ("hour",))


def test_the_main_source_ignores_the_reveal() -> None:
    # when
    result = get_gyeokguk(calculate_four_pillars(2000, 1, 1, 0, 0), source="main")

    # then
    assert core(result) == Gyeokguk("정재격", "main", "정재", "계", "main", ())


def test_the_middle_stem_is_chosen_when_only_it_is_revealed() -> None:
    # given
    # 갑목 일간, 월지 사의 지장간은 병(정기, 식신)·경(중기, 편관)·무(여기, 편재). 연간 경만 드러남
    chart = four("경자", "신사", "갑진", "을해")

    # when
    result = get_gyeokguk(chart)

    # then
    assert core(result) == Gyeokguk("편관격", "revealed", "편관", "경", "middle", ("year",))


def test_the_main_stem_wins_when_the_main_and_the_middle_are_both_revealed() -> None:
    # given
    # 위 원국에서 시간을 병으로 바꿔 정기 병과 중기 경이 모두 드러남
    chart = four("경자", "신사", "갑진", "병인")

    # when
    result = get_gyeokguk(chart)

    # then
    assert core(result) == Gyeokguk("식신격", "revealed", "식신", "병", "main", ("hour",))


def test_a_peer_stem_revealed_in_a_miscellaneous_month_is_a_wolgeop_geok() -> None:
    # given
    # 「자평진전」 論雜氣如何取用: 「如甲生三月，透戊則用偏財，透癸則用正印，透乙則用月刦是也」.
    # 1995-04-13 06:00 을해·경진·갑술·정묘: 갑목 일간, 월지 진의 지장간은 무(정기)·계(중기)·을(여기)
    # 이고 을만 연간에 드러남
    saju = calculate_four_pillars(1995, 4, 13, 6, 0)

    # when
    result = get_gyeokguk(saju)

    # then
    assert core(result) == Gyeokguk("월겁격", "revealed", "겁재", "을", "initial", ("year",))


# 「論雜氣如何取用」 의 조건은 「甲生三月」(일간 갑·진월)과 투출한 천간뿐이고 나머지 기둥은 원문이 주지 않습니다.
# 아래 원국은 그 조건만 확인하려고 만든 **인위적 fixture** 입니다(나머지 천간은 월령 지장간 무·계·을과 겹치지 않게
# 골랐고, 간지 짝만 맞춤). 을목 사례의 1995-04-13 06:00 만 실제 달력에서 나오는 원국입니다.
SINGLE_REVEAL_CASES = [
    # 무토만 투출(연간) → 편재
    (four("무자", "경진", "갑술", "정해"), Gyeokguk("편재격", "revealed", "편재", "무", "main", ("year",))),
    # 계수만 투출(연간) → 정인
    (four("계해", "경진", "갑술", "정묘"), Gyeokguk("정인격", "revealed", "정인", "계", "middle", ("year",))),
    # 을목만 투출(연간) → 월겁 — 1995-04-13 06:00(을해·경진·갑술·정묘) 은 실제 달력의 원국
    (four("을해", "경진", "갑술", "정묘"), Gyeokguk("월겁격", "revealed", "겁재", "을", "initial", ("year",))),
]


@pytest.mark.parametrize("chart", [c for c, _ in SINGLE_REVEAL_CASES], ids=["wu_only", "gui_only", "yi_only"])
def test_each_single_reveal_of_the_passage_has_exactly_one_candidate(chart: FourPillars) -> None:
    # when
    result = get_gyeokguk(chart)

    # then
    assert len(result.candidates) == 1


@pytest.mark.parametrize(("chart", "expected"), SINGLE_REVEAL_CASES, ids=["wu_only", "gui_only", "yi_only"])
def test_the_single_reveals_of_the_same_passage(chart: FourPillars, expected: Gyeokguk) -> None:
    # when
    result = get_gyeokguk(chart)

    # then
    assert core(result) == expected
    assert [(c.name, c.ten_god, c.stem, c.slot, c.revealed_positions) for c in result.candidates] == [
        (expected.name, expected.ten_god, expected.stem, expected.slot, expected.revealed_positions)
    ]


def test_multiple_reveals_are_all_kept_and_the_main_stem_represents_them() -> None:
    # given
    # 갑목·진월에서 무(정기)와 을(여기)이 함께 투출 — 「兼透則兼用」.
    # 대표는 정기부터 먼저 드러난 무토(편재)이고 을목(월겁)도 후보로 남는다
    chart = four("무자", "경진", "갑술", "을해")

    # when
    result = get_gyeokguk(chart)

    # then
    assert core(result) == Gyeokguk("편재격", "revealed", "편재", "무", "main", ("year",))
    assert result.candidates == (
        GyeokgukCandidate("편재격", "편재", "무", "main", ("year",)),
        GyeokgukCandidate("월겁격", "겁재", "을", "initial", ("hour",)),
    )


def test_all_three_hidden_stems_revealed_gives_three_candidates_in_main_middle_initial_order() -> None:
    # given
    # 갑목·진월의 무·계·을이 연간·월간·시간에 하나씩. 월간 계는 계진 짝이 맞지 않는 인위적 fixture
    chart = FourPillars(Pillar("무", "자"), Pillar("계", "진"), Pillar("갑", "술"), Pillar("을", "해"))

    # when
    result = get_gyeokguk(chart)

    # then
    assert [(c.stem, c.slot, c.name) for c in result.candidates] == [
        ("무", "main", "편재격"),
        ("계", "middle", "정인격"),
        ("을", "initial", "월겁격"),
    ]


def test_the_main_source_keeps_the_candidates_but_names_the_main_stem() -> None:
    # when
    result = get_gyeokguk(four("무자", "경진", "갑술", "을해"), source="main")

    # then
    assert core(result) == Gyeokguk("편재격", "main", "편재", "무", "main", ())
    assert [c.stem for c in result.candidates] == ["무", "을"]


@pytest.mark.parametrize(("day", "month"), [("갑", "인"), ("갑", "묘")], ids=["prosperity", "blade"])
def test_prosperity_and_blade_months_do_not_look_at_reveals(day: str, month: str) -> None:
    # when
    result = get_gyeokguk(four("병인", "무" + month, day + "진", "병인"))

    # then
    assert result.candidates == ()


def test_no_reveal_means_no_candidates() -> None:
    # when
    result = get_gyeokguk(four("갑자", "갑자", "갑자", "갑자"))

    # then
    assert result.candidates == ()


def test_the_main_source_ignores_a_revealed_peer_in_a_miscellaneous_month() -> None:
    # when
    result = get_gyeokguk(calculate_four_pillars(1995, 4, 13, 6, 0), source="main")

    # then
    assert core(result) == Gyeokguk("편재격", "main", "편재", "무", "main", ())


def test_the_day_stem_itself_is_not_a_reveal() -> None:
    # given
    # 기토 일간·축월: 정기 기는 비견이고 일간 자신뿐이라 투출이 아님 — 정기로 정해 월겁격(main)
    chart = four("갑자", "을축", "기사", "갑자")

    # when
    result = get_gyeokguk(chart)

    # then
    assert (result.name, result.reason, result.revealed_positions) == ("월겁격", "main", ())


def test_a_peer_stem_revealed_outside_the_miscellaneous_months_is_still_skipped() -> None:
    # given
    # 병화 일간·인월(사맹월): 지장간은 갑(정기)·병(중기, 비견)·무(여기, 식신). 병과 무가 드러나고 갑은 없음 —
    # 이 달에는 잡기의 규칙이 없어 비견 병을 건너뛰고 무로 식신격. 사맹월의 비겁 투출은 읽은 대목이 없어
    # 건너뜀으로 둔 것
    chart = four("병오", "무인", "병진", "무오")

    # when
    result = get_gyeokguk(chart)

    # then
    assert core(result) == Gyeokguk("식신격", "revealed", "식신", "무", "initial", ("month", "hour"))


@pytest.mark.parametrize(
    ("chart", "god", "stem"),
    [
        # 을목 일간, 월지 인의 정기 갑은 겁재 — 건록(묘)도 양인도 아니라 월겁격
        (four("계미", "경인", "을미", "신사"), "겁재", "갑"),
        # 기토 일간, 월지 축의 정기 기는 비견 — 기의 건록은 오라 월겁격
        (four("갑자", "을축", "기사", "갑자"), "비견", "기"),
    ],
    ids=["yin_wood_in_tiger", "yin_earth_in_ox"],
)
def test_a_peer_main_stem_outside_the_prosperity_and_blade_positions_is_a_wolgeop_geok(
    chart: FourPillars, god: str, stem: str
) -> None:
    # when
    result = get_gyeokguk(chart)

    # then
    assert (result.name, result.reason, result.ten_god, result.stem, result.slot) == (
        "월겁격",
        "main",
        god,
        stem,
        "main",
    )


def test_a_non_peer_hidden_stem_overrides_a_peer_main_stem_when_revealed() -> None:
    # given
    # 위의 을목 일간·월지 인(정기 갑 겁재)에서 시간에 병이 드러나면 중기 병(상관)으로 상관격
    chart = four("계미", "경인", "을미", "병자")

    # when
    result = get_gyeokguk(chart)

    # then
    assert core(result) == Gyeokguk("상관격", "revealed", "상관", "병", "middle", ("hour",))


# ---------------------------------------------------------------- 이름표와 입력 검증


def test_names_and_hanja_are_parallel() -> None:
    # when
    hanja = [Gyeokguk(name, "main", None, None, None, ()).hanja for name in GYEOKGUK]

    # then
    assert (len(GYEOKGUK), hanja) == (11, list(GYEOKGUK_HANJA))


@pytest.mark.parametrize("god", sorted(GOD_TO_GYEOK))
def test_every_non_peer_ten_god_has_its_geok_name(god: str) -> None:
    # when
    name = GOD_TO_GYEOK[god]

    # then
    assert (name, name in GYEOKGUK) == (god + "격", True)


@pytest.mark.parametrize("source", ["main_only", "", "Main"])
def test_unknown_source_string_is_invalid(source: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="source"):
        _loose(get_gyeokguk)(four("갑자", "갑자", "갑자", "갑자"), source=source)


@pytest.mark.parametrize("bad", [None, 1, 1.5, True, b"main", ("main",)], ids=repr)
def test_a_non_string_source_raises_type_error(bad: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(get_gyeokguk)(four("갑자", "갑자", "갑자", "갑자"), source=bad)


@pytest.mark.parametrize("bad", ["정묘", None, ("정", "묘")], ids=repr)
def test_get_gyeokguk_requires_four_pillars(bad: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="FourPillars"):
        _loose(get_gyeokguk)(bad)


def test_source_is_keyword_only() -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(get_gyeokguk)(four("갑자", "갑자", "갑자", "갑자"), "main")


def test_a_real_chart_without_reveals_takes_the_main_stem() -> None:
    # given
    # 2003-10-30 16:15 계미·임술·병자·병신: 병화 일간, 월지 술의 지장간 신(여기)·정(중기)·무(정기)는
    # 천간 계·임·병·병 어디에도 없다
    saju = calculate_four_pillars(2003, 10, 30, 16, 15)

    # when
    result = get_gyeokguk(saju)

    # then
    assert result == Gyeokguk("식신격", "main", "식신", "무", "main", ())
    assert saju.gyeokguk == result
