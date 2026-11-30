"""천문 계산 — Jean Meeus *Astronomical Algorithms* (2판)의 풀이 예제와 대조합니다.

기대값은 책에 실린 값이고, 허용 오차는 책이 적은 자릿수에 맞춘 것입니다.
"""

from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import pytest

from pysaju.astro import _delta_t_table, ephemeris
from pysaju.astro._moon import new_moon_index_near, new_moon_jd_ut, new_moon_jde
from tests.vsop87 import full_series, requires_vsop87

#: 예제 25.b·28.b 의 순간: 1992-10-13 0h 역학시
JDE_1992_10_13 = 2448908.5
#: 예제 22.a 의 순간: 1987-04-10 0h 역학시
JDE_1987_04_10 = 2446895.5


def _arcsec(degrees: float) -> float:
    return degrees * 3600


def test_vsop87_earth_position_matches_meeus_example_25b() -> None:
    # when
    longitude, radius = ephemeris.earth_heliocentric(JDE_1992_10_13)

    # then

    # L = −43.63484796 rad, R = 0.99760775 AU
    assert abs(longitude - (-43.63484796)) < 5e-8
    assert abs(radius - 0.99760775) < 5e-8


def test_apparent_sun_longitude_matches_meeus_example_25b_plus_the_iau2000_precession_rate() -> None:
    # given
    # Meeus 의 λ = 199°54′21.818″ 은 IAU 1976 세차 기준이라, IERS Conventions 2010 §5.6.2 의
    # δψA = −0.29965″/세기를 T 만큼 더한 값이 기대값입니다
    centuries = (JDE_1992_10_13 - 2451545.0) / 36525
    expected = 199 + 54 / 60 + (21.818 - 0.29965 * centuries) / 3600

    # when
    longitude = ephemeris.apparent_sun_longitude_jde(JDE_1992_10_13)

    # then
    assert abs(_arcsec(longitude - expected)) < 0.002


def test_nutation_matches_meeus_example_22a() -> None:
    # when
    dpsi, deps = ephemeris.nutation_degrees(JDE_1987_04_10)

    # then

    # Δψ = −3.788″, Δε = +9.443″
    assert abs(_arcsec(dpsi) - (-3.788)) < 0.002
    assert abs(_arcsec(deps) - 9.443) < 0.002


def test_mean_obliquity_matches_meeus_example_22a() -> None:
    # when
    epsilon = ephemeris.mean_obliquity_degrees(JDE_1987_04_10)

    # then

    # ε₀ = 23°26′27.407″
    assert abs(_arcsec(epsilon - (23 + 26 / 60 + 27.407 / 3600))) < 0.002


def test_equation_of_time_matches_meeus_example_28b() -> None:
    # when
    minutes = ephemeris.equation_of_time_minutes(ephemeris.jd_ut_from_jde(JDE_1992_10_13))

    # then

    # E = +13분 42.6초
    assert abs(minutes * 60 - (13 * 60 + 42.6)) < 0.1


def test_new_moon_matches_meeus_example_49a() -> None:
    # when
    jde = new_moon_jde(-283)

    # then

    # 1977년 2월 합삭, JDE 2443192.65118
    assert abs(jde - 2443192.65118) < 1e-5


def test_new_moon_index_finds_the_nearest_conjunction() -> None:
    # given
    jd = new_moon_jd_ut(500)

    # when
    found = (new_moon_index_near(jd), new_moon_index_near(jd + 10), new_moon_index_near(jd - 10))

    # then
    assert found == (500, 500, 500)


@pytest.mark.parametrize(
    ("year", "seconds"),
    [(1900, -2.79), (1950, 29.07), (1975, 45.45), (2000, 63.86)],
)
def test_delta_t_matches_published_polynomial_anchor_values(year: int, seconds: float) -> None:
    # when
    value = ephemeris.delta_t_polynomial(year)

    # then
    assert abs(value - seconds) < 1e-9


@pytest.mark.parametrize("boundary", [1600, 1700, 1800, 1860, 1900, 1920, 1941, 1961, 1986, 2005, 2050, 2150])
def test_delta_t_is_continuous_across_polynomial_segments(boundary: int) -> None:
    # when
    jump = ephemeris.delta_t_polynomial(boundary) - ephemeris.delta_t_polynomial(boundary - 1e-9)

    # then

    # 구간마다 다른 다항식이지만 이음새의 어긋남은 1초 미만이어야 합니다
    assert abs(jump) < 1.0


@pytest.mark.parametrize("year", [-1000, 0, 1000])
def test_delta_t_grows_into_the_past(year: int) -> None:
    # when
    later, earlier = ephemeris.delta_t_seconds(year + 100), ephemeris.delta_t_seconds(year)

    # then
    assert earlier > later > 0


@pytest.mark.parametrize("seconds", [0.0, -5.0e9, 1.7e9, 1.0e10])
def test_julian_day_and_unix_seconds_round_trip(seconds: float) -> None:
    # when
    back = ephemeris.unix_seconds_from_jd(ephemeris.jd_from_unix_seconds(seconds))

    # then
    assert abs(back - seconds) < 1e-3


def test_unix_epoch_is_julian_day_2440587_5() -> None:
    # when
    jd = ephemeris.jd_from_unix_seconds(0)

    # then
    assert jd == 2440587.5


def test_tt_and_ut_conversions_invert_each_other() -> None:
    # given
    jd_ut = 2460000.25

    # when
    back = ephemeris.jd_ut_from_jde(ephemeris.jde_from_jd_ut(jd_ut))

    # then
    assert abs(back - jd_ut) * 86400 < 1e-3


@pytest.mark.parametrize("target", [0, 15, 90, 179.5, 270, 345])
def test_solver_lands_on_the_target_longitude(target: float) -> None:
    # given
    guess = 2460000.5 + target / 0.9856

    # when
    jd = ephemeris.solve_sun_longitude(target, guess)

    # then
    difference = (ephemeris.apparent_sun_longitude(jd) - target + 180) % 360 - 180
    assert abs(difference) < 1e-8


def test_sun_moves_about_one_degree_per_day() -> None:
    # given
    jd = 2460000.5

    # when
    rate = (ephemeris.apparent_sun_longitude(jd + 1) - ephemeris.apparent_sun_longitude(jd)) % 360

    # then
    assert 0.95 < rate < 1.02


def test_equation_of_time_stays_within_its_annual_range() -> None:
    # when
    values = [ephemeris.equation_of_time_minutes(2460000.5 + day) for day in range(0, 366, 3)]

    # then

    # 한 해 동안 약 −14.3 ~ +16.4분
    assert (-14.6 < min(values) < -14.0, 16.2 < max(values) < 16.6) == (True, True)


def test_apparent_longitude_is_normalised_to_one_turn() -> None:
    # when
    values = [ephemeris.apparent_sun_longitude(2460000.5 + day) for day in range(0, 400, 7)]

    # then
    assert all(0 <= v < 360 for v in values)


def test_earth_sun_distance_stays_within_its_annual_range() -> None:
    # when
    radii = [ephemeris.earth_heliocentric(2460000.5 + day)[1] for day in range(0, 366, 5)]

    # then
    # 근일점 약 0.9833 AU, 원일점 약 1.0167 AU
    assert (0.9832 < min(radii) < 0.9835, 1.0165 < max(radii) < 1.0168) == (True, True)
    assert all(math.isfinite(r) for r in radii)


@requires_vsop87
def test_truncated_series_stays_within_an_arcsecond_of_the_full_series() -> None:
    # given
    # Meeus 부록 III 의 축약판은 1″ 안팎의 정밀도를 목표로 줄인 것입니다
    series = full_series()
    moments = [JDE_1992_10_13 + 365.25 * k for k in range(-200, 301, 25)]

    # when
    gaps = [abs(ephemeris.earth_heliocentric(jde)[0] - ephemeris.earth_heliocentric(jde, series)[0]) for jde in moments]

    # then
    assert max(gaps) < math.radians(1 / 3600)


@requires_vsop87
def test_full_series_moves_terms_by_seconds_not_minutes() -> None:
    # given
    series = full_series()
    targets = [((285 + 15 * i) % 360, 2451550.5 + 15.2184 * i) for i in range(24)]

    # when
    # 축약판과 전체판의 절입 차이(초)
    gaps = [
        abs(ephemeris.solve_sun_longitude(t, g) - ephemeris.solve_sun_longitude(t, g, series)) * 86400
        for t, g in targets
    ]

    # then
    assert max(gaps) < 20


USNO_MONTHLY = Path(__file__).resolve().parent.parent / "data" / "delta_t" / "usno_deltat.data"
requires_usno = pytest.mark.skipif(not USNO_MONTHLY.is_file(), reason="USNO ΔT 원본(data/delta_t/)이 없는 환경")


def _usno_monthly() -> list[tuple[float, float]]:
    rows = []
    for line in USNO_MONTHLY.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0].isdigit():
            jd = date(int(parts[0]), int(parts[1]), int(parts[2])).toordinal() + 1721424.5
            rows.append((ephemeris.decimal_year(jd), float(parts[3])))
    return rows


@requires_usno
def test_observed_delta_t_follows_usno_monthly_values() -> None:
    # given
    # USNO 가 직접 발표한 월별 ΔT(1973~). 우리 표는 IERS 자료에서 연 1회 값을 뽑아 선형 보간합니다
    monthly = _usno_monthly()

    # when
    gaps = [abs(ephemeris.delta_t_seconds(year) - value) for year, value in monthly]

    # then
    assert (len(monthly) > 600, max(gaps) < 0.1) == (True, True)


def test_observed_delta_t_joins_the_polynomial_without_a_jump() -> None:
    # given
    first_year = _delta_t_table.POINTS[0][0]

    # when
    jump = ephemeris.delta_t_seconds(first_year) - ephemeris.delta_t_polynomial(first_year - 1e-9)

    # then
    assert abs(jump) < 0.1


def test_future_delta_t_starts_from_the_last_observation_and_returns_to_the_long_term_model() -> None:
    # given
    last_year, last_value = _delta_t_table.POINTS[-1]
    join = ephemeris.LONG_TERM_JOIN_YEAR

    # when
    start = ephemeris.delta_t_seconds(last_year + 1e-9)
    at_join = ephemeris.delta_t_seconds(join - 1e-9)
    after = ephemeris.delta_t_seconds(2200)

    # then
    assert abs(start - last_value) < 1e-6
    assert abs(at_join - ephemeris.delta_t_polynomial(join)) < 1e-6
    assert after == ephemeris.delta_t_polynomial(2200)


def _slope(year: float, step: float = 1e-3) -> float:
    return (ephemeris.delta_t_seconds(year + step) - ephemeris.delta_t_seconds(year - step)) / (2 * step)


def test_future_delta_t_keeps_its_slope_at_both_joins() -> None:
    # given
    last_year, _ = _delta_t_table.POINTS[-1]
    join = ephemeris.LONG_TERM_JOIN_YEAR

    # when
    leaving = (ephemeris.delta_t_seconds(last_year + 1e-3) - ephemeris.delta_t_seconds(last_year)) / 1e-3
    arriving = (ephemeris.delta_t_seconds(join) - ephemeris.delta_t_seconds(join - 1e-3)) / 1e-3

    # then

    # 장기 포물선 −20 + 32u² 의 기울기는 64(y − 1820)/10⁴ 초/년(2150년에 2.112)
    assert abs(leaving - _delta_t_table.FUTURE_SLOPE) < 1e-3
    assert abs(arriving - 64 * (join - 1820) / 10_000) < 1e-2


def test_future_slope_is_the_mean_observed_slope_of_the_last_decade() -> None:
    # given
    last_year, last_value = _delta_t_table.POINTS[-1]

    # when
    mean_slope = (last_value - ephemeris.delta_t_seconds(last_year - 10)) / 10

    # then
    assert abs(_delta_t_table.FUTURE_SLOPE - mean_slope) < 1e-9


def test_observed_delta_t_is_interpolated_linearly_between_points() -> None:
    # given
    (y0, v0), (y1, v1) = _delta_t_table.POINTS[10], _delta_t_table.POINTS[11]

    # when
    middle = ephemeris.delta_t_seconds((y0 + y1) / 2)

    # then
    assert abs(middle - (v0 + v1) / 2) < 1e-9


def test_observed_delta_t_returns_the_last_observation_on_its_day() -> None:
    # given
    last_year, last_value = _delta_t_table.POINTS[-1]

    # when
    value = ephemeris.delta_t_seconds(last_year)

    # then
    assert value == last_value
