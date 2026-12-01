"""입력 검증 — 타입이 틀리면 TypeError, 값이 안 되면 InvalidInputError."""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import UTC, date, datetime

import pytest

from pysaju import (
    InvalidInputError,
    Pillar,
    PysajuError,
    TrueSolarTime,
    apparent_solar_longitude,
    calculate_four_pillars,
    equation_of_time_minutes,
    four_pillars_to_string,
    get_branch_ten_god,
    get_heavenly_stem_element,
    get_hidden_stem_ten_gods,
    get_hidden_stems,
    get_luck_pillars,
    get_solar_term,
    get_ten_god,
    get_ten_god_chart,
    get_twelve_stage,
    get_twelve_stage_chart,
    get_void_branches,
    lunar_to_solar,
    solar_to_lunar,
)
from pysaju.features.hidden_stems import hidden_stem_chart, hidden_stem_ten_god_chart

NOT_INTS = [2024.0, 1.5, True, None, "2024", [2024]]
GOOD = (2000, 6, 15, 12, 30)


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 타입을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


@pytest.mark.parametrize("position", range(5))
@pytest.mark.parametrize("bad", NOT_INTS, ids=repr)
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


@pytest.mark.parametrize("kwargs", [{"day_boundary": "zi"}, {"day_boundary": None}, {"gender": "m"}, {"gender": 1}])
def test_unknown_choices_are_invalid(kwargs: dict[str, object]) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        _loose(calculate_four_pillars)(*GOOD, **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"yin_direction": "forward"},
        {"yin_direction": "Reverse"},
        {"yin_direction": None},
        {"earth_follows": "earth"},
        {"earth_follows": "화"},
        {"earth_follows": 1},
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


def test_twelve_stage_rules_are_keyword_only() -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(get_twelve_stage)("갑", "해", "same")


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
        (get_hidden_stems, (0,)),
        (get_hidden_stem_ten_gods, ("자", "인")),
        (get_hidden_stem_ten_gods, ("갑", "을")),
        (get_twelve_stage, ("자", "해")),
        (get_twelve_stage, ("갑", "갑")),
        (get_twelve_stage, ("甲", "亥")),
        (get_twelve_stage, (None, "해")),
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
    "fn",
    [get_ten_god_chart, four_pillars_to_string, hidden_stem_chart, hidden_stem_ten_god_chart, get_twelve_stage_chart],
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
