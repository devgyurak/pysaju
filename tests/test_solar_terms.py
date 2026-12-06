"""24절기 — KASI 역서의 절입 시각, 표의 물리적 일관성, 사주 연·월 경계."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone
from itertools import pairwise

import pytest

from pysaju import (
    SOLAR_TERM_NAMES,
    SOLAR_TERM_NAMES_HANJA,
    InvalidInputError,
    calculate_four_pillars,
    calculate_four_pillars_from_datetime,
    get_monthly_luck,
    get_solar_term,
    get_solar_terms_of_year,
    get_yearly_luck,
)
from pysaju.astro import ephemeris, solar_terms
from pysaju.astro.solar_terms import (
    TABLE_FIRST_YEAR,
    TABLE_LAST_YEAR,
    jeol_after,
    jeol_at_or_before,
    saju_month_at,
    saju_year_and_month_at,
    saju_year_at,
    term_minute,
    term_seconds,
)
from tests.kasi import almanac_terms, requires_almanac
from tests.vsop87 import full_series, requires_vsop87

KST = timezone(timedelta(hours=9))
SAMPLE_YEARS = [1800, 1801, 1900, 1969, 1970, 2000, 2024, 2100, 2299, 2300]


@requires_vsop87
@pytest.mark.parametrize("year", SAMPLE_YEARS)
def test_sun_sits_on_the_term_longitude_at_the_tabulated_minute(year: int) -> None:
    # given
    # 독립 검증이 아니라 반올림 일관성 검사입니다(같은 엔진으로 같은 표를 잽니다)
    series = full_series()

    # when
    # 표는 전체 VSOP87D 로 구해 분으로 반올림했으므로, 그 급수로 보면 태양은 많아야 30초(약 0.00035°) 어긋납니다
    errors = [
        abs(
            (ephemeris.apparent_sun_longitude(ephemeris.jd_from_unix_seconds(term_seconds(year, i)), series)
             - (285 + 15 * i) + 180) % 360 - 180
        )
        for i in range(24)
    ]  # fmt: skip

    # then
    assert max(errors) < 0.00036


def test_table_terms_are_in_time_order_with_plausible_gaps() -> None:
    # when
    minutes = [term_minute(y, i) for y in range(TABLE_FIRST_YEAR, TABLE_LAST_YEAR + 1) for i in range(24)]
    gaps_days = {round((b - a) / 1440) for a, b in pairwise(minutes)}

    # then

    # 절기 사이는 14~16일
    assert gaps_days <= {14, 15, 16}


@pytest.mark.parametrize("year", [1, 100, 1000, TABLE_FIRST_YEAR - 1, TABLE_LAST_YEAR + 1, 5000])
def test_years_outside_the_table_are_computed_in_order(year: int) -> None:
    # when
    terms = get_solar_terms_of_year(year)

    # then
    assert all(a.date < b.date for a, b in pairwise(terms))
    assert {t.date.year for t in terms} == {year}


def test_gregorian_drift_moves_xiaohan_of_9999_into_the_previous_year() -> None:
    # given
    # 그레고리력 한 해는 회귀년보다 약 26초 길어 수천 년 뒤엔 절기가 달력보다 이틀쯤 앞섭니다
    terms = get_solar_terms_of_year(9999)

    # when
    first_years = (terms[0].date.year, terms[1].date.year, terms[-1].date.year)

    # then
    assert first_years == (9998, 9999, 9999)
    assert all(a.date < b.date for a, b in pairwise(terms))


@pytest.mark.parametrize("year", [TABLE_FIRST_YEAR, TABLE_LAST_YEAR])
def test_table_edges_join_smoothly_with_computed_neighbours(year: int) -> None:
    # given
    outside = year - 1 if year == TABLE_FIRST_YEAR else year + 1

    # when
    gap = abs(term_minute(year, 0) - term_minute(outside, 0)) / 1440

    # then

    # 이웃 해의 같은 절기는 한 해(약 365.24일) 차이
    assert abs(gap - 365.24) < 1.0


#: 사주가 받는 가장 이른·늦은 출생 순간 — 1800-01-01 00:00 과 2300-12-31 23:59 를 UTC 오프셋의 끝(±23:59)에서 본 것
EARLIEST_BIRTH = datetime(1800, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=23, minutes=59)))
LATEST_BIRTH = datetime(2300, 12, 31, 23, 59, tzinfo=timezone(-timedelta(hours=23, minutes=59)))


def _seconds(moment: datetime) -> float:
    return (moment - datetime(1970, 1, 1, tzinfo=UTC)).total_seconds()


def test_bounding_jeols_of_edge_births_are_the_tabled_edge_years() -> None:
    # when
    # 가장 이른 출생의 역행 대운은 그 앞 절(1799년 대설, 22번), 가장 늦은 출생의 순행 대운은 그 뒤 절(2301년 소한,
    # 0번)을 씁니다.
    edges = [jeol_at_or_before(_seconds(EARLIEST_BIRTH))[1:], jeol_after(_seconds(LATEST_BIRTH))[1:]]

    # then
    assert (edges, TABLE_FIRST_YEAR, TABLE_LAST_YEAR) == ([(1799, 22), (2301, 0)], 1799, 2301)


def _no_runtime_terms(year: int, index: int) -> int:
    msg = f"표 밖 즉석 계산이 불렸습니다: {year}년 {index}번 절기"
    raise AssertionError(msg)


#: 범위 끝의 공개 입구 — 남녀(순행·역행 대운), 한국 기록·시간대 datetime·생시 미상, 2300년 세운·월운
EDGE_CALLS = [
    pytest.param(lambda: calculate_four_pillars(1800, 1, 1, 0, 0, gender="male"), id="1800-first-minute-male"),
    pytest.param(lambda: calculate_four_pillars(1800, 1, 1, 0, 0, gender="female"), id="1800-first-minute-female"),
    pytest.param(lambda: calculate_four_pillars(2300, 12, 31, 23, 59, gender="male"), id="2300-last-minute-male"),
    pytest.param(lambda: calculate_four_pillars(2300, 12, 31, 23, 59, gender="female"), id="2300-last-minute-female"),
    pytest.param(lambda: calculate_four_pillars(1800, 1, 1, gender="male"), id="1800-unknown-time"),
    pytest.param(lambda: calculate_four_pillars(2300, 12, 31, gender="female"), id="2300-unknown-time"),
    pytest.param(lambda: calculate_four_pillars_from_datetime(EARLIEST_BIRTH, gender="male"), id="earliest-male"),
    pytest.param(lambda: calculate_four_pillars_from_datetime(EARLIEST_BIRTH, gender="female"), id="earliest-female"),
    pytest.param(lambda: calculate_four_pillars_from_datetime(LATEST_BIRTH, gender="male"), id="latest-male"),
    pytest.param(lambda: calculate_four_pillars_from_datetime(LATEST_BIRTH, gender="female"), id="latest-female"),
    pytest.param(
        lambda: get_yearly_luck(calculate_four_pillars(2300, 12, 31, 23, 59, gender="male"), 2300), id="yearly-2300"
    ),
    pytest.param(
        lambda: get_monthly_luck(calculate_four_pillars(2300, 12, 31, 23, 59, gender="male"), 2300), id="monthly-2300"
    ),
]


@pytest.mark.parametrize("call", EDGE_CALLS)
def test_edge_inputs_never_fall_back_to_runtime_term_calculation(
    call: Callable[[], object], monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    # 표 밖 절입을 즉석 계산하는 길을 막습니다 — 표를 다시 1800~2300 으로 줄이면 여기서 실패합니다.
    monkeypatch.setattr(solar_terms, "_computed_minute", _no_runtime_terms)

    # when
    result = call()

    # then
    assert result is not None


def test_solar_term_carries_names_and_utc_date() -> None:
    # when
    term = get_solar_term(2024, 2)

    # then
    assert (term.index, term.name, term.hanja, term.date.tzinfo) == (2, "입춘", "立春", UTC)


def test_term_names_cover_twenty_four_terms_in_order() -> None:
    # when
    names = (SOLAR_TERM_NAMES[0], SOLAR_TERM_NAMES[2], SOLAR_TERM_NAMES[5], SOLAR_TERM_NAMES[23])

    # then
    assert (len(SOLAR_TERM_NAMES), len(SOLAR_TERM_NAMES_HANJA), names) == (24, 24, ("소한", "입춘", "춘분", "동지"))


@pytest.mark.parametrize(("year", "index"), [(0, 0), (10000, 0), (2024, -1), (2024, 24)])
def test_out_of_range_term_requests_are_invalid(year: int, index: int) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        get_solar_term(year, index)


@pytest.mark.parametrize("year", SAMPLE_YEARS)
def test_saju_year_changes_exactly_at_lichun(year: int) -> None:
    # given
    lichun = term_seconds(year, 2)

    # when
    years = (saju_year_at(lichun - 1), saju_year_at(lichun))

    # then
    assert years == (year - 1, year)


@pytest.mark.parametrize("index", range(0, 24, 2))
def test_saju_month_changes_exactly_at_each_jeol(index: int) -> None:
    # given
    at = term_seconds(2024, index)
    expected = (index // 2 - 1) % 12 + 1  # 입춘 → 1(인월) … 대설 → 11(자월), 소한 → 12(축월)

    # when
    months = (saju_month_at(at - 1), saju_month_at(at))

    # then
    assert months == ((expected - 2) % 12 + 1, expected)


def test_jeol_lookups_bracket_the_instant() -> None:
    # given
    instant = datetime(2024, 3, 1, tzinfo=UTC).timestamp()

    # when
    before, after = jeol_at_or_before(instant), jeol_after(instant)

    # then

    # 2024년 입춘(2)과 경칩(4) 사이
    assert (before[1:], after[1:]) == ((2024, 2), (2024, 4))


def test_jeol_lookup_crosses_the_new_year() -> None:
    # given
    instant = datetime(2024, 1, 1, tzinfo=UTC).timestamp()

    # when
    before, after = jeol_at_or_before(instant), jeol_after(instant)

    # then

    # 2023년 대설(22)과 2024년 소한(0) 사이
    assert (before[1:], after[1:]) == ((2023, 22), (2024, 0))


#: 표 전체와 앞뒤 한 해
EVERY_TERM_YEARS = range(TABLE_FIRST_YEAR - 1, TABLE_LAST_YEAR + 2)
#: (절입에서 옮길 초, 그 순간이 속한 절기 번호의 차이)
OFFSETS = ((-1, -1), (-0.5, -1), (0, 0), (0.5, 0))


def _every_term_instant() -> list[tuple[int, float]]:
    """모든 절입 앞뒤의 ``(속한 절기의 일련번호, 순간)``."""
    return [
        (year * 24 + index + shift, term_seconds(year, index) + offset)
        for year in EVERY_TERM_YEARS
        for index in range(24)
        for offset, shift in OFFSETS
    ]


def _expected_lookups(number: int) -> tuple[tuple[int, int], tuple[int, int], int]:
    """절기 ``number`` 에 속한 순간의 (직전 절, 다음 절, 사주 연도). 절은 짝수 번호, 해는 입춘에 바뀝니다."""
    year, index = divmod(number, 24)
    following = number + 1
    return divmod(number - number % 2, 24), divmod(following + following % 2, 24), year if index >= 2 else year - 1


def test_every_jeol_and_lichun_lookup_switches_exactly_at_the_term_instant() -> None:
    # when
    mismatches = [
        (number, instant, actual)
        for number, instant in _every_term_instant()
        if (actual := (jeol_at_or_before(instant)[1:], jeol_after(instant)[1:], saju_year_at(instant)))
        != _expected_lookups(number)
    ]

    # then
    assert mismatches == []


#: 절기(번호 ÷ 2)가 든 절기 달 — 소한·대한 축월(12), 입춘·우수 인월(1) … 대설·동지 자월(11)
MONTH_OF_TERM_PAIR = (12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)


def test_saju_year_and_month_come_out_together_at_every_term_instant() -> None:
    # when
    mismatches = [
        (number, instant, actual)
        for number, instant in _every_term_instant()
        if (actual := saju_year_and_month_at(instant))
        != (_expected_lookups(number)[2], MONTH_OF_TERM_PAIR[number % 24 // 2])
    ]

    # then
    assert mismatches == []


@pytest.mark.parametrize("year", [1801, 1802, 2024, 2299, 2300])
def test_xiaohan_and_dahan_still_belong_to_the_previous_saju_year(year: int) -> None:
    # given
    xiaohan, dahan, lichun = term_seconds(year, 0), term_seconds(year, 1), term_seconds(year, 2)

    # when
    years = (saju_year_at(xiaohan), saju_year_at(dahan + 0.5), saju_year_at(lichun - 0.5), saju_year_at(lichun + 0.5))

    # then

    # 소한·대한은 입춘 전이라 전년도
    assert years == (year - 1, year - 1, year - 1, year)


@pytest.mark.parametrize("year", [1800, 2024, 2300])
def test_middle_terms_do_not_open_a_month(year: int) -> None:
    # given
    chunfen = term_seconds(year, 5)

    # when
    around = (jeol_at_or_before(chunfen)[1:], jeol_after(chunfen)[1:], saju_month_at(chunfen))

    # then

    # 춘분(5)은 경칩(4)이 연 묘월(2) 안
    assert around == ((year, 4), (year, 6), 2)


#: 역서와 분 단위로 갈려도 되는 비율의 상한. 반올림 전 값이 한쪽으로 δ초 치우치면 분 단위로 갈리는 비율은
#: 약 δ/60 이므로, 4% 는 평균 약 2.4초의 치우침에 해당합니다. 이보다 크면 ΔT 같은 체계 오차로 봅니다.
#: (관측 ΔT 를 넣기 전, 2005년 이후를 다항식으로 외삽하던 표는 약 5초 일러 21/240 = 8.8% 였습니다.)
ALMANAC_MAX_MISMATCH_RATE = 0.04


@requires_almanac
def test_terms_are_within_a_minute_of_the_kasi_almanac() -> None:
    # given
    # 한국천문연구원 역서(2018~2027년판)의 24기 표 — NASA JPL 천체위치표 기반의 독립 계산
    terms = almanac_terms()

    # when
    far = [
        (t.year, t.index, term_minute(t.year, t.index) - t.utc_minute)
        for t in terms
        if abs(term_minute(t.year, t.index) - t.utc_minute) > 1
    ]

    # then
    assert (len(terms), far) == (240, [])


@requires_almanac
def test_terms_rarely_round_to_a_different_minute_than_the_kasi_almanac() -> None:
    # given
    terms = almanac_terms()

    # when
    differing = [
        (t.year, t.index, term_minute(t.year, t.index) - t.utc_minute)
        for t in terms
        if term_minute(t.year, t.index) != t.utc_minute
    ]

    # then
    assert len(differing) / len(terms) <= ALMANAC_MAX_MISMATCH_RATE, differing
