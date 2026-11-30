"""음양력 변환 — 한국천문연구원(KASI) 자료와 전수 대조하고, 천문 계산 규칙을 검증합니다."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from pysaju import (
    LUNAR_MAX_YEAR,
    LUNAR_MIN_YEAR,
    InvalidInputError,
    LunarDate,
    SolarDate,
    is_valid_solar_date,
    lunar_to_solar,
    solar_to_lunar,
)
from pysaju.lunar._rules import compute_months, principal_term_jdns
from pysaju.lunar.calendar_table import months_of
from tests.kasi import consecutive_pairs, kasi_months, requires_kasi

LAST_KASI_YEAR_COMPLETE = 2049


def _ymd(d: SolarDate) -> tuple[int, int, int]:
    return d.year, d.month, d.day


def _utc9(_jd: float) -> float:
    return 9.0


@requires_kasi
def test_every_kasi_month_start_converts_to_lunar_first_day() -> None:
    # when
    mismatches = [
        (m, ours)
        for m in kasi_months()
        if (ours := solar_to_lunar(m.first_day.year, m.first_day.month, m.first_day.day))
        != LunarDate(m.lunar_year, m.month, 1, m.leap)
    ]

    # then
    assert (len(kasi_months()), mismatches) == (8162, [])


@requires_kasi
def test_every_kasi_lunar_first_day_converts_back_to_its_solar_date() -> None:
    # when
    mismatches = [
        (m, ours)
        for m in kasi_months()
        if (ours := lunar_to_solar(m.lunar_year, m.month, 1, leap_month=m.leap))
        != SolarDate(m.first_day.year, m.first_day.month, m.first_day.day)
    ]

    # then
    assert mismatches == []


@requires_kasi
def test_month_lengths_follow_kasi_month_starts() -> None:
    # when
    # 그 달의 마지막 날은 다음 달 초하루 전날
    mismatches = [
        (a, ours)
        for a, b in consecutive_pairs()
        if (ours := lunar_to_solar(a.lunar_year, a.month, b.jdn - a.jdn, leap_month=a.leap))
        != SolarDate(*(b.first_day - timedelta(days=1)).timetuple()[:3])
    ]

    # then
    assert mismatches == []


@requires_kasi
def test_kasi_month_length_field_disagrees_with_its_own_dates_only_in_1597() -> None:
    # when
    # KASI 응답의 '그 달 날수' 칸과 '다음 달 초하루' 가 어긋나는 곳(표는 날짜 쪽을 따릅니다)
    odd = [(a.lunar_year, a.month) for a, b in consecutive_pairs() if a.jdn + a.days_field != b.jdn]

    # then
    assert odd == [(1597, 8), (1597, 9)]


@requires_kasi
def test_leap_months_match_kasi_for_every_year() -> None:
    # given
    kasi_leaps = {m.lunar_year: m.month for m in kasi_months() if m.leap}

    # when
    mismatches = [
        (year, ours)
        for year in range(LUNAR_MIN_YEAR, LAST_KASI_YEAR_COMPLETE + 1)
        if (ours := next((s.month for s in months_of(year) if s.leap), None)) != kasi_leaps.get(year)
    ]

    # then
    assert mismatches == []


@requires_kasi
def test_kasi_day_names_follow_the_julian_day_cycle() -> None:
    # given
    # 일진은 율리우스 적일에 49 를 더해 60 으로 나눈 나머지의 간지입니다
    stems, branches = "갑을병정무기경신임계", "자축인묘진사오미신유술해"

    # when
    mismatches = [m for m in kasi_months() if stems[(m.jdn + 49) % 10] + branches[(m.jdn + 49) % 12] != m.iljin]

    # then
    assert mismatches == []


@requires_kasi
def test_astronomical_rules_reproduce_kasi_from_1912() -> None:
    # given
    # 1912년부터 KASI 도 UTC+9 를 날짜 경계로 씁니다
    kasi = {(m.lunar_year, m.month, m.leap): m.jdn for m in kasi_months() if 1912 <= m.lunar_year <= 2049}

    # when
    computed = {(m.lunar_year, m.month, m.leap): m.start_jdn for m in compute_months(1912, 2049, _utc9)}

    # then
    assert computed == kasi


def test_computed_years_have_twelve_or_thirteen_months_of_29_or_30_days() -> None:
    # when
    bad = [
        (year, [s.days for s in months_of(year)])
        for year in range(2050, LUNAR_MAX_YEAR + 1)
        if len(months_of(year)) not in (12, 13) or any(s.days not in (29, 30) for s in months_of(year))
    ]

    # then
    assert bad == []


def test_computed_leap_months_contain_no_principal_term() -> None:
    # given
    # 정기법: 윤달은 중기(황경 30° 의 배수)가 들지 않는 달
    terms = principal_term_jdns(2050, LUNAR_MAX_YEAR + 1, _utc9)
    leaps = [s for year in range(2051, LUNAR_MAX_YEAR + 1) for s in months_of(year) if s.leap]

    # when
    with_term = [s for s in leaps if any(s.first_jdn <= t < s.end_jdn for t in terms)]

    # then
    assert (len(leaps) > 10, with_term) == (True, [])


def test_lunar_years_join_without_gaps() -> None:
    # when
    gaps = [
        year
        for year in range(LUNAR_MIN_YEAR, LUNAR_MAX_YEAR)
        if months_of(year)[-1].end_jdn != months_of(year + 1)[0].first_jdn
    ]

    # then
    assert gaps == []


@pytest.mark.parametrize(
    ("solar", "lunar"),
    [
        ((1391, 2, 13), LunarDate(1391, 1, 1, False)),  # 표의 첫날
        ((2024, 2, 10), LunarDate(2024, 1, 1, False)),  # 2024년 설날
        ((2023, 3, 22), LunarDate(2023, 2, 1, True)),  # 2023년 윤2월
        ((2020, 5, 23), LunarDate(2020, 4, 1, True)),  # 2020년 윤4월
    ],
)
def test_known_dates_convert_both_ways(solar: tuple[int, int, int], lunar: LunarDate) -> None:
    # when
    forward = solar_to_lunar(*solar)
    back = lunar_to_solar(lunar.year, lunar.month, lunar.day, leap_month=lunar.is_leap_month)

    # then
    assert (forward, back) == (lunar, SolarDate(*solar))


@pytest.mark.parametrize("year", [1391, 1600, 1900, 2000, 2050, 2051, 2100])
def test_round_trip_through_every_day_of_a_lunar_year(year: int) -> None:
    # given
    days = [(span, day) for span in months_of(year) for day in range(1, span.days + 1)]

    # when
    broken = [
        (span.month, span.leap, day)
        for span, day in days
        if solar_to_lunar(*_ymd(lunar_to_solar(year, span.month, day, leap_month=span.leap)))
        != LunarDate(year, span.month, day, span.leap)
    ]

    # then
    assert broken == []


@pytest.mark.parametrize("solar", [(1391, 2, 12), (1000, 1, 1)])
def test_dates_before_the_table_are_rejected(solar: tuple[int, int, int]) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        solar_to_lunar(*solar)


def test_day_after_the_last_lunar_day_is_rejected() -> None:
    # given
    last = months_of(LUNAR_MAX_YEAR)[-1]
    final = lunar_to_solar(LUNAR_MAX_YEAR, last.month, last.days, leap_month=last.leap)
    after = date(final.year, final.month, final.day) + timedelta(days=1)

    # when & then
    with pytest.raises(InvalidInputError):
        solar_to_lunar(after.year, after.month, after.day)


@pytest.mark.parametrize(
    ("year", "month", "day", "leap"),
    [(2024, 1, 31, False), (2023, 3, 1, True), (1390, 1, 1, False), (2101, 1, 1, False), (2024, 13, 1, False)],
)
def test_impossible_lunar_dates_are_rejected(year: int, month: int, day: int, leap: bool) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        lunar_to_solar(year, month, day, leap_month=leap)


def test_lunar_month_30_is_rejected_when_the_month_has_29_days() -> None:
    # given
    short = next(s for s in months_of(2024) if s.days == 29)

    # when & then
    with pytest.raises(InvalidInputError):
        lunar_to_solar(2024, short.month, 30, leap_month=short.leap)


@pytest.mark.parametrize(
    ("args", "valid"),
    [
        ((2024, 2, 29), True),
        ((2023, 2, 29), False),
        ((1900, 2, 29), False),
        ((2000, 2, 29), True),
        ((2024, 4, 31), False),
        ((2024, 13, 1), False),
        ((0, 1, 1), False),
        ((10000, 1, 1), False),
        ((2024.0, 1, 1), False),
        ((True, 1, 1), False),
        (("2024", 1, 1), False),
    ],
)
def test_is_valid_solar_date(args: tuple[object, object, object], valid: bool) -> None:
    # when
    result = is_valid_solar_date(*args)

    # then
    assert result is valid
