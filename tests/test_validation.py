"""입력 검증 — 타입이 틀리면 TypeError, 값이 안 되면 InvalidInputError."""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from functools import cache

import pytest

from pysaju import (
    FourPillars,
    InvalidInputError,
    LuckPillar,
    LuckPillarInfo,
    Pillar,
    PysajuError,
    TrueSolarTime,
    apparent_solar_longitude,
    calculate_four_pillars,
    equation_of_time_minutes,
    four_pillars_to_string,
    get_branch_ten_god,
    get_daily_luck,
    get_day_pillar,
    get_earthly_branch_element,
    get_heavenly_stem_element,
    get_hidden_stem_ten_gods,
    get_hidden_stems,
    get_luck_pillars,
    get_monthly_luck,
    get_solar_term,
    get_ten_god,
    get_ten_god_chart,
    get_three_disaster,
    get_three_disaster_branches,
    get_twelve_spirit,
    get_twelve_spirit_chart,
    get_twelve_stage,
    get_twelve_stage_chart,
    get_void_branches,
    get_yearly_luck,
    lunar_to_solar,
    solar_to_lunar,
)
from pysaju.astro.solar_terms import term_seconds
from pysaju.features.hidden_stems import hidden_stem_chart, hidden_stem_ten_god_chart
from tests.clock import from_unix

NOT_INTS = [2024.0, 1.5, True, None, "2024", [2024]]
GOOD = (2000, 6, 15, 12, 30)


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 타입을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


#: 시·분 자리의 ``None`` 은 타입 오류가 아니라 "생시를 모름" 입니다 — 하나만 ``None`` 이면 ``InvalidInputError``
#: (tests/test_unknown_birth_time.py).
NON_INT_DATE_PARTS = [
    pytest.param(position, bad, id=f"{bad!r}-{position}")
    for position in range(5)
    for bad in NOT_INTS
    if not (bad is None and position >= 3)
]


@pytest.mark.parametrize(("position", "bad"), NON_INT_DATE_PARTS)
def test_non_int_date_parts_raise_type_error(position: int, bad: object) -> None:
    # given
    args: list[object] = list(GOOD)
    args[position] = bad

    # when & then
    with pytest.raises(TypeError):
        _loose(calculate_four_pillars)(*args)


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        ((1799, 12, 31, 12, 0), {}),
        ((2301, 1, 1, 12, 0), {}),
        ((2023, 2, 29, 12, 0), {}),
        ((2000, 6, 15, 24, 0), {}),
        ((2000, 6, 15, 12, 60), {}),
        ((2000, 6, 15, -1, 0), {}),
        ((2101, 1, 1, 12, 0), {"lunar": True}),
        ((1799, 1, 1, 12, 0), {"lunar": True}),
        ((2023, 3, 1, 12, 0), {"lunar": True, "leap_month": True}),
        ((2024, 1, 31, 12, 0), {"lunar": True}),
    ],
)
def test_out_of_range_saju_inputs_are_invalid(args: tuple[int, ...], kwargs: dict[str, object]) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        _loose(calculate_four_pillars)(*args, **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"lunar": 1},
        {"lunar": "yes"},
        {"leap_month": None},
        {"true_solar_time": {"longitude": 127}},
        {"true_solar_time": 5},
    ],
)
def test_wrongly_typed_options_raise_type_error(kwargs: dict[str, object]) -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(calculate_four_pillars)(*GOOD, **kwargs)


@pytest.mark.parametrize("kwargs", [{"day_boundary": "zi"}, {"day_boundary": "Jasi"}, {"gender": "m"}, {"gender": ""}])
def test_unknown_choice_strings_are_invalid(kwargs: dict[str, object]) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        _loose(calculate_four_pillars)(*GOOD, **kwargs)


@pytest.mark.parametrize("kwargs", [{"day_boundary": None}, {"day_boundary": 1}, {"gender": 1}, {"gender": True}])
def test_non_string_choices_raise_type_error(kwargs: dict[str, object]) -> None:
    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(calculate_four_pillars)(*GOOD, **kwargs)


def test_gender_none_stays_the_explicit_omission() -> None:
    # when
    saju = calculate_four_pillars(*GOOD, gender=None)

    # then
    assert saju.luck_pillars is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"yin_direction": "forward"},
        {"yin_direction": "Reverse"},
        {"earth_follows": "earth"},
        {"earth_follows": "화"},
    ],
)
def test_unknown_twelve_stage_rules_are_invalid(kwargs: dict[str, object]) -> None:
    # given
    saju = calculate_four_pillars(*GOOD)

    # when & then
    with pytest.raises(InvalidInputError):
        _loose(get_twelve_stage)("갑", "해", **kwargs)
    with pytest.raises(InvalidInputError):
        _loose(get_twelve_stage_chart)(saju, **kwargs)


@pytest.mark.parametrize(
    "kwargs", [{"yin_direction": None}, {"yin_direction": 0}, {"earth_follows": None}, {"earth_follows": 1}], ids=repr
)
def test_non_string_twelve_stage_rules_raise_type_error(kwargs: dict[str, object]) -> None:
    # given
    saju = calculate_four_pillars(*GOOD)

    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(get_twelve_stage)("갑", "해", **kwargs)
    with pytest.raises(TypeError, match="str"):
        _loose(get_twelve_stage_chart)(saju, **kwargs)


def test_twelve_stage_rules_are_keyword_only() -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(get_twelve_stage)("갑", "해", "same")


@pytest.mark.parametrize("base", ["month", "hour", "Year", "", "연"])
def test_unknown_twelve_spirit_bases_are_invalid(base: str) -> None:
    # given
    saju = calculate_four_pillars(*GOOD)

    # when & then
    with pytest.raises(InvalidInputError):
        _loose(get_twelve_spirit_chart)(saju, base=base)


@pytest.mark.parametrize("base", [None, 0, True, ("year",)], ids=repr)
def test_non_string_twelve_spirit_bases_raise_type_error(base: object) -> None:
    # given
    saju = calculate_four_pillars(*GOOD)

    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(get_twelve_spirit_chart)(saju, base=base)


def test_twelve_spirit_arguments_are_keyword_only() -> None:
    # given
    saju = calculate_four_pillars(*GOOD)

    # when & then
    with pytest.raises(TypeError):
        _loose(get_twelve_spirit)("인", "오")
    with pytest.raises(TypeError):
        _loose(get_twelve_spirit_chart)(saju, "day")


@pytest.mark.parametrize("bad", ["도화", "겁", "劫殺", "", "역마살"])
def test_positions_rejects_names_that_are_not_twelve_spirits(bad: str) -> None:
    # given
    chart = calculate_four_pillars(*GOOD).twelve_spirits

    # when & then
    with pytest.raises(InvalidInputError):
        _loose(chart.positions)(bad)


@pytest.mark.parametrize("bad", [None, 0, ["장성"]], ids=repr)
def test_positions_rejects_non_string_names_with_type_error(bad: object) -> None:
    # given
    chart = calculate_four_pillars(*GOOD).twelve_spirits

    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(chart.positions)(bad)


@pytest.mark.parametrize("longitude", [math.nan, math.inf, -math.inf, 180.5, -181, 10**400])
def test_impossible_longitudes_are_invalid(longitude: float) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        TrueSolarTime(longitude=longitude)


@pytest.mark.parametrize(
    "kwargs", [{"longitude": "127"}, {"longitude": True}, {"equation_of_time": 1}, {"historical_dst": None}]
)
def test_wrongly_typed_true_solar_time_fields_raise_type_error(kwargs: dict[str, object]) -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(TrueSolarTime)(**kwargs)


@pytest.mark.parametrize("fn", [apparent_solar_longitude, equation_of_time_minutes])
@pytest.mark.parametrize("moment", [datetime(2024, 1, 1), date(2024, 1, 1), 1_700_000_000, "2024-01-01"], ids=repr)
def test_sun_functions_reject_anything_but_aware_datetimes(fn: Callable[..., float], moment: object) -> None:
    # when & then
    with pytest.raises(TypeError):
        fn(moment)


def test_luck_pillars_reject_naive_moment() -> None:
    # when & then
    with pytest.raises(TypeError):
        get_luck_pillars(moment=datetime(2024, 1, 1), month_pillar=Pillar("병", "인"), year_stem_index=0, gender="male")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"year_stem_index": 10},
        {"gender": "x"},
        {"count": 0},
        {"count": 121},
        {"month_pillar": Pillar("갑", "축")},
        {"moment": datetime(1, 1, 1, tzinfo=UTC)},
    ],
)
def test_impossible_luck_pillar_requests_are_invalid(kwargs: dict[str, object]) -> None:
    # given
    base: dict[str, object] = {
        "moment": datetime(2024, 6, 1, tzinfo=UTC),
        "month_pillar": Pillar("경", "오"),
        "year_stem_index": 0,
        "gender": "male",
    }

    # when & then
    with pytest.raises(InvalidInputError):
        _loose(get_luck_pillars)(**{**base, **kwargs})


@pytest.mark.parametrize(
    ("moment", "count"),
    [
        (datetime(9998, 12, 31, tzinfo=UTC), 2),
        (datetime(9900, 1, 1, tzinfo=UTC), 11),
        (datetime(8810, 1, 1, tzinfo=UTC), 120),
    ],
)
def test_luck_pillars_whose_handover_passes_year_9999_are_invalid(moment: datetime, count: int) -> None:
    # when & then
    # 마지막 교운 = 출생 + (첫 교운까지, 0보다 큼) + (count − 1) × 10년 — 셋 다 10000년을 넘어 datetime 밖입니다
    with pytest.raises(InvalidInputError):
        get_luck_pillars(moment=moment, month_pillar=Pillar("경", "오"), year_stem_index=0, gender="male", count=count)


#: datetime 이 나타내는 마지막 초 9999-12-31T23:59:59Z 의 유닉스 초
LAST_DATETIME_SECOND = 253_402_300_799
LAST_DATETIME = datetime(9999, 12, 31, 23, 59, 59, tzinfo=UTC)


def _last_handover(birth: int, jeol: int, count: int) -> int:
    """순행 출생의 마지막 교운(유닉스 초) — 규칙을 그대로 옮긴 식: 출생 + 경과 × 121.7475(0.5초 올림) + 10년씩."""
    elapsed = jeol - birth
    return birth + (2 * elapsed * 1_217_475 + 10_000) // 20_000 + (count - 1) * 315_569_520


@cache
def _latest_handover_gap(jeol: int, count: int) -> int:
    """마지막 교운이 datetime 안에 드는 가장 긴 출생~절입 간격(초)."""
    return max(e for e in range(30 * 86400) if _last_handover(jeol - e, jeol, count) <= LAST_DATETIME_SECOND)


#: 9906년 경칩 — 그 앞 열흘쯤에 난 갑년 남성(순행)은 대운 열 개째가 9999년 말에 걸립니다
LATE_JEOL = term_seconds(9906, 4)


def _late_luck(gap: int) -> LuckPillarInfo:
    return get_luck_pillars(
        moment=from_unix(LATE_JEOL - gap), month_pillar=Pillar("경", "오"), year_stem_index=0, gender="male"
    )


def test_luck_pillars_reach_the_last_datetime_second() -> None:
    # given
    gap = _latest_handover_gap(LATE_JEOL, 10)

    # when
    luck = _late_luck(gap)

    # then
    # 간격이 1초 늘면 마지막 교운은 121.7475 − 1 ≈ 120.7초 늦어지므로, 한계 초에서 그만큼 안쪽이어야 경계입니다
    assert timedelta(0) <= LAST_DATETIME - luck.pillars[-1].start < timedelta(seconds=122)


def test_luck_pillars_one_step_past_the_last_datetime_second_are_invalid() -> None:
    # given
    gap = _latest_handover_gap(LATE_JEOL, 10) + 1

    # when & then
    with pytest.raises(InvalidInputError):
        _late_luck(gap)


@pytest.mark.parametrize("fn", [get_yearly_luck, get_monthly_luck])
@pytest.mark.parametrize("year", [1799, 2300, 9999, -1])
def test_yearly_and_monthly_luck_reject_years_outside_1800_to_2299(fn: Callable[..., object], year: int) -> None:
    # given
    saju = calculate_four_pillars(*GOOD, gender="male")

    # when & then
    with pytest.raises(InvalidInputError):
        fn(saju, year)


@pytest.mark.parametrize("fn", [get_yearly_luck, get_monthly_luck])
@pytest.mark.parametrize("year", [True, 2026.0, "2026", None], ids=repr)
def test_yearly_and_monthly_luck_reject_non_int_years(fn: Callable[..., object], year: object) -> None:
    # given
    saju = calculate_four_pillars(*GOOD, gender="male")

    # when & then
    with pytest.raises(TypeError):
        fn(saju, year)


@pytest.mark.parametrize("fn", [get_yearly_luck, get_monthly_luck])
def test_yearly_and_monthly_luck_need_a_saju_result(fn: Callable[..., object]) -> None:
    # given
    # 십신은 일간만 있으면 되지만, 걸린 대운까지 보려면 사주 계산 결과여야 합니다
    four = FourPillars(Pillar("갑", "자"), Pillar("병", "인"), Pillar("갑", "자"), Pillar("갑", "자"))

    # when & then
    with pytest.raises(TypeError):
        fn(four, 2026)


def _daily(fn: Callable[..., object]) -> Callable[..., object]:
    """일진·일운을 같은 (연, 월, 일) 인자로 부르게 맞춥니다."""
    saju = calculate_four_pillars(*GOOD)
    return fn if fn is get_day_pillar else lambda *ymd: fn(saju, *ymd)


@pytest.mark.parametrize("fn", [get_day_pillar, get_daily_luck])
@pytest.mark.parametrize("ymd", [(2023, 2, 29), (2026, 13, 1), (0, 1, 1), (10000, 1, 1), (2026, 4, 31)])
def test_daily_pillar_and_luck_reject_dates_not_on_the_calendar(
    fn: Callable[..., object], ymd: tuple[int, int, int]
) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        _daily(fn)(*ymd)


@pytest.mark.parametrize("fn", [get_day_pillar, get_daily_luck])
@pytest.mark.parametrize("position", range(3))
@pytest.mark.parametrize("bad", [2.0, True, "1", None], ids=repr)
def test_daily_pillar_and_luck_reject_non_int_date_parts(fn: Callable[..., object], position: int, bad: object) -> None:
    # given
    ymd: list[object] = [2026, 12, 2]
    ymd[position] = bad

    # when & then
    with pytest.raises(TypeError):
        _daily(fn)(*ymd)


def test_daily_luck_needs_a_saju_result() -> None:
    # given
    four = FourPillars(Pillar("갑", "자"), Pillar("병", "인"), Pillar("갑", "자"), Pillar("갑", "자"))

    # when & then
    with pytest.raises(TypeError):
        _loose(get_daily_luck)(four, 2026, 12, 2)


@pytest.mark.parametrize("branch", ["子", "쥐", "", "자축"], ids=repr)
def test_three_disaster_rejects_strings_that_are_not_a_korean_branch(branch: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        _loose(get_three_disaster_branches)(branch)
    with pytest.raises(InvalidInputError):
        _loose(get_three_disaster)(branch, 2026)


@pytest.mark.parametrize("branch", [0, None, b"x"], ids=repr)
def test_three_disaster_rejects_non_string_branches_with_type_error(branch: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(get_three_disaster_branches)(branch)
    with pytest.raises(TypeError, match="str"):
        _loose(get_three_disaster)(branch, 2026)


@pytest.mark.parametrize("year", [0, -1, 10000])
def test_three_disaster_rejects_years_outside_1_to_9999(year: int) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        get_three_disaster("자", year)


@pytest.mark.parametrize("year", [2026.0, True, "2026", None], ids=repr)
def test_three_disaster_rejects_non_int_years(year: object) -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(get_three_disaster)("자", year)


def test_luck_pillar_rejects_a_naive_handover() -> None:
    # when & then
    with pytest.raises(TypeError):
        LuckPillar(age=1, pillar=Pillar("갑", "자"), start=datetime(2026, 1, 1))


def test_luck_pillar_info_rejects_handovers_out_of_order() -> None:
    # given
    later = LuckPillar(age=11, pillar=Pillar("을", "축"), start=datetime(2036, 1, 1, tzinfo=UTC))
    earlier = LuckPillar(age=1, pillar=Pillar("갑", "자"), start=datetime(2026, 1, 1, tzinfo=UTC))

    # when & then
    # 세운·월운이 순서를 믿고 이분 탐색하므로 만들 때 막습니다
    with pytest.raises(InvalidInputError):
        LuckPillarInfo(forward=True, start_age=1, start_years=0, start_months=0, start_days=0, pillars=(later, earlier))


@pytest.mark.parametrize("pillars", [("x",), [], None], ids=repr)
def test_luck_pillar_info_rejects_anything_but_a_tuple_of_luck_pillars(pillars: object) -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(LuckPillarInfo)(forward=True, start_age=1, start_years=0, start_months=0, start_days=0, pillars=pillars)


def test_luck_pillars_require_a_pillar_object() -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(get_luck_pillars)(
            moment=datetime(2024, 6, 1, tzinfo=UTC), month_pillar="경오", year_stem_index=0, gender="male"
        )


@pytest.mark.parametrize(
    ("fn", "args"),
    [
        (get_ten_god, ("갑", "X")),
        (get_ten_god, ("甲", "갑")),
        (get_branch_ten_god, ("갑", "갑")),
        (get_void_branches, ("갑", "축")),
        (get_hidden_stems, ("갑",)),
        (get_hidden_stems, ("子",)),
        (get_hidden_stem_ten_gods, ("자", "인")),
        (get_hidden_stem_ten_gods, ("갑", "을")),
        (get_twelve_stage, ("자", "해")),
        (get_twelve_stage, ("갑", "갑")),
        (get_twelve_stage, ("甲", "亥")),
        (lambda b: get_twelve_spirit(b, base_branch="오"), ("갑",)),
        (lambda b: get_twelve_spirit(b, base_branch="오"), ("寅",)),
        (lambda b: get_twelve_spirit("인", base_branch=b), ("병",)),
        (lambda b: get_twelve_spirit("인", base_branch=b), ("午",)),
        (get_heavenly_stem_element, ("",)),
        (Pillar, ("갑", "1")),
    ],
)
def test_unknown_stems_branches_and_impossible_pairs_are_invalid(
    fn: Callable[..., object], args: tuple[object, ...]
) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        fn(*args)


@pytest.mark.parametrize(
    ("fn", "args"),
    [
        (get_ten_god, (None, "갑")),
        (get_ten_god, ("갑", 1)),
        (get_branch_ten_god, ("갑", None)),
        (get_void_branches, (None, "자")),
        (get_hidden_stems, (0,)),
        (get_hidden_stems, (None,)),
        (get_hidden_stem_ten_gods, ("갑", b"\xec\x9e\x90")),
        (get_twelve_stage, (None, "해")),
        (get_twelve_stage, ("갑", 3)),
        (lambda b: get_twelve_spirit(b, base_branch="오"), (None,)),
        (lambda b: get_twelve_spirit("인", base_branch=b), (1,)),
        (get_heavenly_stem_element, (None,)),
        (get_earthly_branch_element, (7,)),
        (Pillar, (None, "자")),
        (Pillar, (1, "자")),
        (Pillar, ("갑", None)),
        (Pillar, ("갑", 0)),
    ],
    ids=repr,
)
def test_non_string_stems_and_branches_raise_type_error(fn: Callable[..., object], args: tuple[object, ...]) -> None:
    # when & then
    with pytest.raises(TypeError, match="str"):
        fn(*args)


@pytest.mark.parametrize(
    "fn",
    [
        get_ten_god_chart,
        four_pillars_to_string,
        hidden_stem_chart,
        hidden_stem_ten_god_chart,
        get_twelve_stage_chart,
        get_twelve_spirit_chart,
    ],
)
def test_chart_helpers_require_four_pillars(fn: Callable[..., object]) -> None:
    # when & then
    with pytest.raises(TypeError):
        fn("갑자")


@pytest.mark.parametrize("bad", NOT_INTS, ids=repr)
def test_calendar_conversions_reject_non_int_parts(bad: object) -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(solar_to_lunar)(bad, 1, 1)
    with pytest.raises(TypeError):
        _loose(lunar_to_solar)(bad, 1, 1)
    with pytest.raises(TypeError):
        _loose(get_solar_term)(bad, 0)


def test_leap_flag_must_be_bool() -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(lunar_to_solar)(2023, 2, 1, leap_month=1)


def test_huge_integer_years_are_invalid_not_overflowing() -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        solar_to_lunar(10**400, 1, 1)


def test_invalid_input_error_is_a_value_error_and_pysaju_error() -> None:
    # when
    error = InvalidInputError("x")

    # then
    assert isinstance(error, ValueError)
    assert isinstance(error, PysajuError)


def test_type_error_messages_name_the_argument() -> None:
    # when
    with pytest.raises(TypeError) as info:
        _loose(calculate_four_pillars)(2000.0, 1, 1, 0, 0)

    # then
    assert "year" in str(info.value)
    assert str(info.value).count("float") == 1
