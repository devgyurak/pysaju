"""오행 분포·통근·투출·일간 강약 — 기대값은 규칙의 정의와 손으로 따진 원국입니다.

일간을 돕는 오행은 일간과 같은 오행과 일간을 생하는 오행(상생 목→화→토→금→수→목)입니다. 득령은 월지, 득지는
일지, 득세는 나머지 다섯 글자(연간·월간·시간·연지·시지) 가운데 셋 이상이 일간을 도울 때입니다. 판정 기준 자체가
이 라이브러리가 채택한 것이라(docs/four-pillars.md 의 "오행 분포와 강약") 문헌 표가 아니라 정의에서 손으로 따진 값으로
맞댑니다.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    DayMasterStrength,
    ElementCounts,
    FourPillars,
    InvalidInputError,
    Pillar,
    Reveal,
    Root,
    calculate_four_pillars,
    find_revealed_stems,
    find_roots,
    get_day_master_strength,
    get_earthly_branch_element,
    get_element_counts,
    get_heavenly_stem_element,
    get_hidden_stems,
)


def pillar(korean: str) -> Pillar:
    """한글 간지(``"정묘"``)로 기둥을 만듭니다."""
    return Pillar(HEAVENLY_STEMS[HEAVENLY_STEMS.index(korean[0])], EARTHLY_BRANCHES[EARTHLY_BRANCHES.index(korean[1])])


def four(year: str, month: str, day: str, hour: str) -> FourPillars:
    """한글 간지 네 개(``"정묘"`` …)로 네 기둥을 만듭니다."""
    return FourPillars(pillar(year), pillar(month), pillar(day), pillar(hour))


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 값을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


#: 상생(목→화→토→금→수→목)에서 본 "일간 오행을 돕는 오행" — 같은 오행과 일간을 낳는 오행
SUPPORTS = {"목": {"목", "수"}, "화": {"화", "목"}, "토": {"토", "화"}, "금": {"금", "토"}, "수": {"수", "금"}}

# 1987-03-08 07:40 — 정묘연주, 계묘월주, 병진일주, 임진시주
SPRING = four("정묘", "계묘", "병진", "임진")
# 1987-12-09 03:30 — 정묘연주, 임자월주, 임진일주, 임인시주
WINTER = four("정묘", "임자", "임진", "임인")
# 1992-10-24 05:30 — 임신연주, 경술월주, 계유일주, 을묘시주
AUTUMN = four("임신", "경술", "계유", "을묘")
# 득령·득지는 못 얻었지만 나머지 다섯 글자가 모두 일간 갑(목)을 돕는 사주 — 방법에 따라 갈립니다
CROWD = four("임자", "계축", "갑진", "갑인")
# 득령·득지는 얻었지만 나머지 다섯 글자는 하나도 돕지 않는 사주
LONELY = four("경신", "병인", "갑자", "무진")


# ---------------------------------------------------------------- 오행 분포


@pytest.mark.parametrize(
    ("pillars", "counts"),
    [
        # 천간 정화·계수·병화·임수, 지지 묘목·묘목·진토·진토
        (SPRING, (2, 2, 2, 0, 2)),
        # 천간 정화·임수·임수·임수, 지지 묘목·자수·진토·인목
        (WINTER, (2, 1, 1, 0, 4)),
        # 천간 임수·경금·계수·을목, 지지 신금·술토·유금·묘목
        (AUTUMN, (2, 0, 1, 3, 2)),
    ],
    ids=["spring", "winter", "autumn"],
)
def test_element_counts_count_the_eight_characters(
    pillars: FourPillars, counts: tuple[int, int, int, int, int]
) -> None:
    # when
    result = get_element_counts(pillars)

    # then
    assert (result.wood, result.fire, result.earth, result.metal, result.water) == counts


def test_element_counts_can_unfold_the_hidden_stems() -> None:
    # when
    result = get_element_counts(SPRING, basis="hidden_stems")

    # then
    # 천간 정·계·병·임(화 2, 수 2) + 묘의 갑·을 둘씩(목 4) + 진의 을·계·무 둘씩(목 2, 수 2, 토 2)
    assert (result.wood, result.fire, result.earth, result.metal, result.water) == (6, 2, 2, 0, 4)


@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_hidden_stem_basis_counts_four_stems_plus_every_hidden_stem(branch: str) -> None:
    # given
    pillars = four(*("갑" + branch for _ in range(4)))

    # when
    total = get_element_counts(pillars, basis="hidden_stems").total

    # then
    assert total == 4 + 4 * len(get_hidden_stems(branch).stems)


def test_element_count_total_is_eight_by_default() -> None:
    # when
    totals = [get_element_counts(p).total for p in (SPRING, WINTER, AUTUMN, CROWD, LONELY)]

    # then
    assert totals == [8, 8, 8, 8, 8]


@pytest.mark.parametrize(("element", "count"), [("목", 2), ("화", 1), ("토", 1), ("금", 0), ("수", 4)])
def test_element_counts_get_by_element_name(element: str, count: int) -> None:
    # when
    result = get_element_counts(WINTER)

    # then
    assert _loose(result.get)(element) == count


def test_element_counts_reject_an_unknown_element() -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        _loose(ElementCounts(1, 1, 1, 1, 1).get)("물")


# ---------------------------------------------------------------- 통근


def test_roots_follow_stem_order_then_branch_order_then_main_middle_initial() -> None:
    # when
    roots = find_roots(WINTER)

    # then
    # 연간 정(화): 시지 인의 중기 병. 월간·일간·시간 임(수): 월지 자의 정기 계·여기 임, 일지 진의 중기 계
    expected = (
        Root("year", "hour", "middle", "병"),
        *(
            Root(stem, branch, slot, hidden)
            for stem in ("month", "day", "hour")
            for branch, slot, hidden in (("month", "main", "계"), ("month", "initial", "임"), ("day", "middle", "계"))
        ),
    )
    assert roots == expected


def test_roots_ignore_polarity_and_match_by_element() -> None:
    # given
    # 일간 갑(양목)이 묘(갑·을)에 갖는 뿌리는 정기 을(음목)과 여기 갑 둘 다입니다
    pillars = four("경신", "기묘", "갑자", "경오")

    # when
    roots = [r for r in find_roots(pillars) if r.stem_position == "day" and r.branch_position == "month"]

    # then
    assert [(r.slot, r.hidden_stem) for r in roots] == [("main", "을"), ("initial", "갑")]


def test_a_stem_without_any_matching_hidden_stem_has_no_root() -> None:
    # given
    # 연간 병화는 지지 자·진·신·술 어디에도 화가 숨어 있지 않다 (자 임계, 진 을계무, 신 무임경, 술 신정무 — 술에 정)
    pillars = four("병자", "병진", "경신", "경진")

    # when
    roots = [r for r in find_roots(pillars) if r.stem_position == "year"]

    # then
    # 병(화): 술이 없으므로 뿌리 없음
    assert roots == []


@pytest.mark.parametrize("index", range(60))
def test_every_root_hides_a_same_element_stem_in_the_branch(index: int) -> None:
    # given
    stem, branch = HEAVENLY_STEMS[index % 10], EARTHLY_BRANCHES[index % 12]
    pillars = four(stem + branch, "갑인", "병오", "경신")
    positions = dict(zip(("year", "month", "day", "hour"), pillars.pillars, strict=True))

    # when
    bad = [
        r
        for r in find_roots(pillars)
        if r.hidden_stem not in get_hidden_stems(positions[r.branch_position].earthly_branch).stems
        or get_heavenly_stem_element(r.hidden_stem)
        != get_heavenly_stem_element(positions[r.stem_position].heavenly_stem)
    ]

    # then
    assert bad == []


# ---------------------------------------------------------------- 투출


def test_revealed_stems_list_hidden_stems_that_appear_on_the_heavenly_stems() -> None:
    # when
    revealed = find_revealed_stems(WINTER)

    # then
    # 월지 자의 여기 임이 월간·일간·시간에 드러남. 시지 인의 중기 병은 천간 정(丁)과 다른 글자라 투출이 아님
    assert revealed == (Reveal("month", "initial", "임", ("month", "day", "hour")),)


def test_revealed_stems_follow_branch_order_and_main_first() -> None:
    # given
    # 월지 인(무·병·갑)의 갑과 병이 천간에 있고, 일지 오(병·기·정)의 병·정도 있음
    pillars = four("갑자", "병인", "정오", "병오")

    # when
    revealed = find_revealed_stems(pillars)

    # then
    assert revealed == (
        Reveal("month", "main", "갑", ("year",)),
        Reveal("month", "middle", "병", ("month", "hour")),
        Reveal("day", "main", "정", ("day",)),
        Reveal("day", "initial", "병", ("month", "hour")),
        Reveal("hour", "main", "정", ("day",)),
        Reveal("hour", "initial", "병", ("month", "hour")),
    )


def test_main_stem_comes_first_within_a_branch() -> None:
    # when
    revealed = find_revealed_stems(four("갑자", "을축", "병인", "정묘"))

    # then
    # 천간은 갑·을·병·정, 지지는 자(임·계)·축(계·신·기)·인(무·병·갑)·묘(갑·을). 자·축에는 드러난 것이 없고
    # 인은 정기 갑 다음 중기 병, 묘는 정기 을 다음 여기 갑
    assert [(r.branch_position, r.slot, r.stem) for r in revealed] == [
        ("day", "main", "갑"),
        ("day", "middle", "병"),
        ("hour", "main", "을"),
        ("hour", "initial", "갑"),
    ]


def test_no_hidden_stem_on_the_surface_means_no_reveal() -> None:
    # when
    revealed = find_revealed_stems(four("갑자", "갑자", "갑자", "갑자"))

    # then
    # 자에는 임·계만 숨어 있고 천간은 모두 갑
    assert revealed == ()


# ---------------------------------------------------------------- 강약


@pytest.mark.parametrize("stem", HEAVENLY_STEMS)
@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_in_season_means_the_month_branch_element_helps_the_day_master(stem: str, branch: str) -> None:
    # given
    pillars = four("갑자", "갑" + branch, stem + "자", "갑자")

    # when
    result = get_day_master_strength(pillars)

    # then
    assert result.in_season == (get_earthly_branch_element(branch) in SUPPORTS[get_heavenly_stem_element(stem)])


@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_on_day_branch_reads_the_day_branch_element(branch: str) -> None:
    # given
    pillars = four("갑자", "갑자", "병" + branch, "갑자")

    # when
    result = get_day_master_strength(pillars)

    # then
    assert result.on_day_branch == (get_earthly_branch_element(branch) in SUPPORTS["화"])


@pytest.mark.parametrize(
    ("pillars", "expected"),
    [
        # 병화 일간: 연간 정·연지 묘·월지 묘가 돕고 월간 계·일지 진·시간 임·시지 진은 못 도움 — 득세는 다섯 글자 중 둘
        (SPRING, (True, False, False, (("year", "stem"), ("year", "branch"), ("month", "branch")), "신약")),
        # 임수 일간: 월간 임·월지 자·시간 임이 돕고, 다섯 글자 중에는 월간·시간 둘뿐
        (WINTER, (True, False, False, (("month", "stem"), ("month", "branch"), ("hour", "stem")), "신약")),
        # 계수 일간: 연간 임·연지 신·월간 경·일지 유가 돕고 월지 술은 못 도움 — 다섯 글자 중 셋이라 득세
        (
            AUTUMN,
            (False, True, True, (("year", "stem"), ("year", "branch"), ("month", "stem"), ("day", "branch")), "신강"),
        ),
    ],
    ids=["spring", "winter", "autumn"],
)
def test_strength_of_hand_worked_charts(pillars: FourPillars, expected: tuple[object, ...]) -> None:
    # when
    result = get_day_master_strength(pillars)

    # then
    # 순서: 득령, 득지, 득세, 돕는 글자, 강약
    assert (result.in_season, result.on_day_branch, result.with_support, result.supporters, result.level) == expected


def test_three_gains_count_matches_the_flags() -> None:
    # when
    result = get_day_master_strength(AUTUMN)

    # then
    assert (result.gains, result.support_count, result.day_master, result.method) == (2, 4, "계", "gains")


@pytest.mark.parametrize(
    ("pillars", "gains_level", "majority_level"),
    [
        # 득령·득지 없이 다섯 글자가 모두 돕는다: 득세 하나(1) → 신약 / 일곱 중 다섯 → 신강
        (CROWD, "신약", "신강"),
        # 득령·득지(2) → 신강 / 일곱 중 둘 → 신약
        (LONELY, "신강", "신약"),
        # 두 방법이 같은 사주
        (AUTUMN, "신강", "신강"),
        (SPRING, "신약", "신약"),
    ],
    ids=["crowd", "lonely", "autumn", "spring"],
)
def test_the_two_methods_can_disagree(pillars: FourPillars, gains_level: str, majority_level: str) -> None:
    # when
    gains = get_day_master_strength(pillars, method="gains")
    majority = get_day_master_strength(pillars, method="majority")

    # then
    assert (gains.level, majority.level) == (gains_level, majority_level)


def test_both_methods_fill_the_same_flags_and_supporters() -> None:
    # when
    gains = get_day_master_strength(CROWD, method="gains")
    majority = get_day_master_strength(CROWD, method="majority")

    # then
    assert (gains.in_season, gains.on_day_branch, gains.with_support, gains.supporters) == (
        majority.in_season,
        majority.on_day_branch,
        majority.with_support,
        majority.supporters,
    )
    assert (gains.method, majority.method) == ("gains", "majority")


def test_the_calculated_result_carries_the_default_counts_and_strength() -> None:
    # when
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    assert saju.element_counts == get_element_counts(saju)
    assert saju.strength == get_day_master_strength(saju)
    assert saju.strength == DayMasterStrength(
        "병", True, False, False, (("year", "stem"), ("year", "branch"), ("month", "branch")), "신약", "gains"
    )


# ---------------------------------------------------------------- 입력 검증


@pytest.mark.parametrize("basis", ["hidden", "", "Characters"])
def test_unknown_element_basis_string_is_invalid(basis: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="basis"):
        _loose(get_element_counts)(SPRING, basis=basis)


@pytest.mark.parametrize("method", ["weighted", "", "Gains"])
def test_unknown_strength_method_string_is_invalid(method: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="method"):
        _loose(get_day_master_strength)(SPRING, method=method)


@pytest.mark.parametrize("bad", [None, 1, 1.5, True, b"gains", ("gains",)], ids=repr)
def test_non_string_options_raise_type_error(bad: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(get_element_counts)(SPRING, basis=bad)
    with pytest.raises(TypeError, match="str"):
        _loose(get_day_master_strength)(SPRING, method=bad)


@pytest.mark.parametrize("fn", [get_element_counts, find_roots, find_revealed_stems, get_day_master_strength])
@pytest.mark.parametrize("bad", ["정묘", None, ("정", "묘")], ids=repr)
def test_functions_require_four_pillars(fn: Callable[..., object], bad: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="FourPillars"):
        fn(bad)


def test_options_are_keyword_only() -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(get_day_master_strength)(SPRING, "majority")


# ---------------------------------------------------------------- 실제 원국 — 문서의 한계 사례


def test_a_real_chart_shows_roots_that_the_surface_strength_does_not_count() -> None:
    # given
    # 2003-10-30 16:15 계미·임술·병자·병신. 손으로 센 값: 천간 계수·임수·병화·병화(수 2, 화 2), 지지 미토·술토·자수·신금
    # (토 2, 수 1, 금 1). 병화 일간을 돕는 글자(화·목)는 시간의 병 하나뿐이다.
    # 미(정·을·기)와 술(신·정·무)의 지장간에 정화가 있다
    saju = calculate_four_pillars(2003, 10, 30, 16, 15)

    # when
    day_roots = [r for r in find_roots(saju) if r.stem_position == "day"]
    majority = get_day_master_strength(saju, method="majority")

    # then
    assert str(saju) == "계미연주, 임술월주, 병자일주, 병신시주"
    assert saju.element_counts == ElementCounts(wood=0, fire=2, earth=2, metal=1, water=3)
    assert saju.strength == DayMasterStrength("병", False, False, False, (("hour", "stem"),), "신약", "gains")
    assert majority.level == "신약"
    # 병화는 여기·중기의 정화에 뿌리를 두지만(통근) 연지 미의 중기 을목(인성)은 화의 뿌리가 아니다
    assert day_roots == [Root("day", "year", "initial", "정"), Root("day", "month", "middle", "정")]


@pytest.mark.parametrize(
    ("chart", "flags", "level_by_method"),
    [
        # 사례 A — 득령·득지 없음, 나머지 다섯 글자가 모두 일간 갑을 도움
        (CROWD, (False, False, True), {"gains": "신약", "majority": "신강"}),
        # 사례 B — 득령·득지 있음, 나머지 다섯 글자는 하나도 돕지 않음
        (LONELY, (True, True, False), {"gains": "신강", "majority": "신약"}),
    ],
    ids=["case_a", "case_b"],
)
def test_the_two_methods_reverse_on_the_documented_cases(
    chart: FourPillars, flags: tuple[bool, bool, bool], level_by_method: dict[str, str]
) -> None:
    # when
    results = {m: get_day_master_strength(chart, method=m) for m in ("gains", "majority")}  # type: ignore[arg-type]

    # then
    first = results["gains"]
    assert (first.in_season, first.on_day_branch, first.with_support) == flags
    assert {m: r.level for m, r in results.items()} == level_by_method
