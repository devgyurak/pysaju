"""태양의 겉보기 위치와 균시차.

- 지구 위치: VSOP87 축약 급수(:mod:`pysaju.astro._vsop87`)
- 시간 척도: 역학시(TT) = 세계시(UT) + ΔT. 1962년부터 마지막 관측일까지는 관측값(IERS·USNO,
  :mod:`pysaju.astro._delta_t_table`), 그 앞은 Espenak & Meeus(2006)의 구간별 다항식, 그 뒤는 마지막
  관측의 값·기울기에서 2150년 장기 포물선의 값·기울기로 잇는 3차 곡선입니다
- 세차: VSOP87D 의 "그날의 평균 춘분점" 은 IAU 1976 세차(일반세차 5029.0966"/세기)로 옮긴 것이라,
  IAU 2000 이후의 세차율 보정 δψA = −0.29965"/세기(IERS Conventions 2010, §5.6.2)를 더합니다
- 장동: IAU 1980 이론의 큰 항들(0.003" 이상)
- 광행차: −20.4898" / R
- 균시차: 태양 평균 황경과 겉보기 적경의 차이(Meeus 28.1)

이 모듈의 시각 인자는 모두 율리우스일(JD, 소수)입니다. 세계시 기준이면 ``jd_ut``, 역학시
기준이면 ``jde`` 라고 부릅니다.
"""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass
from typing import Final

from pysaju.astro import _delta_t_table
from pysaju.astro._vsop87 import LONGITUDE_SERIES, RADIUS_SERIES, Term

J2000: Final = 2451545.0
UNIX_EPOCH_JD: Final = 2440587.5
SECONDS_PER_DAY: Final = 86400.0
ARCSEC: Final = 1 / 3600
#: IAU 2000 세차율 보정 δψA (각초/율리우스 세기, IERS Conventions 2010 §5.6.2). VSOP87D 의 그날 춘분점은
#: IAU 1976 세차를 따르므로(B판과 D판의 황경 차이가 5029.0964"·T 로 IAU 1976 의 5029.0966"/세기와 같음),
#: 지금 표준의 춘분점으로 옮기려면 황경에 δψA·T 를 더합니다. J2000 에서 1세기 멀어질 때마다 절입이 약 7.3초 움직입니다.
PRECESSION_RATE_CORRECTION_ARCSEC: Final = -0.29965
#: 태양이 하루에 움직이는 평균 황경(도) — 반복 해법의 기울기로만 씁니다
MEAN_SUN_RATE_DEG_PER_DAY: Final = 360 / 365.242189


# ---------------------------------------------------------------- 시간 척도


def jd_from_unix_seconds(seconds: float) -> float:
    """1970-01-01T00:00Z 부터의 초 → 율리우스일."""
    return UNIX_EPOCH_JD + seconds / SECONDS_PER_DAY


def unix_seconds_from_jd(jd: float) -> float:
    """율리우스일 → 1970-01-01T00:00Z 부터의 초."""
    return (jd - UNIX_EPOCH_JD) * SECONDS_PER_DAY


def decimal_year(jd: float) -> float:
    """율리우스일 → 소수 연도. ΔT 의 입력이자 관측 ΔT 표(``_delta_t_table.POINTS``)의 키입니다.

    생성기가 표의 키를 이 함수로 만들므로, 정의를 바꾸면 표를 다시 만들어야 합니다.
    """
    return 2000.0 + (jd - J2000) / 365.2425


def _poly(t: float, coefficients: tuple[float, ...]) -> float:
    total = 0.0
    for c in reversed(coefficients):
        total = total * t + c
    return total


#: 미래 ΔT 가 장기 모형에 닿는 해 — Espenak & Meeus 다항식이 이 해부터 장기 포물선 −20 + 32u² 입니다
LONG_TERM_JOIN_YEAR: Final = 2150.0


def delta_t_seconds(year: float) -> float:
    """ΔT = TT − UT (초). ``year`` 는 :func:`decimal_year` 와 같은 소수 연도입니다.

    - 관측 구간(1962 ~ 마지막 관측일): 관측값(:mod:`pysaju.astro._delta_t_table`)을 선형 보간합니다.
    - 그 앞: :func:`delta_t_polynomial`.
    - 그 뒤 ``LONG_TERM_JOIN_YEAR`` 까지: 3차 에르미트 곡선. 마지막 관측에서 값과 기울기(스냅샷의 최근
      10년 평균 기울기 ``FUTURE_SLOPE``)가 이어지고, 2150년에서 장기 포물선의 값과 기울기에 닿습니다.
      기울기까지 이어야 마지막 관측 직후에 ΔT 가 갑자기 빨리 늘지 않습니다.
    - 2150년부터: 장기 포물선 −20 + 32u², u = (연도 − 1820) / 100.

    미래 ΔT 는 누구도 정확히 알 수 없어 이 연결은 예측이 아니라 가정입니다. 실제 방어선은 릴리스마다
    관측 스냅샷을 갱신하는 것입니다.
    """
    points = _delta_t_table.POINTS  # 모듈 속성으로 읽어야 생성기가 표를 다시 불러올 때 따라옵니다
    if not points or year < points[0][0]:
        return delta_t_polynomial(year)
    last_year, last_value = points[-1]
    if year <= last_year:
        i = bisect.bisect_right(points, (year, math.inf)) - 1
        y0, v0 = points[i]
        if i + 1 == len(points):
            return v0
        y1, v1 = points[i + 1]
        return v0 + (v1 - v0) * (year - y0) / (y1 - y0)
    if year >= LONG_TERM_JOIN_YEAR:
        return delta_t_polynomial(year)
    span = LONG_TERM_JOIN_YEAR - last_year
    s = (year - last_year) / span
    end_value = delta_t_polynomial(LONG_TERM_JOIN_YEAR)
    end_slope = long_term_delta_t_slope(LONG_TERM_JOIN_YEAR)
    return (
        (2 * s**3 - 3 * s**2 + 1) * last_value
        + (s**3 - 2 * s**2 + s) * span * _delta_t_table.FUTURE_SLOPE
        + (-2 * s**3 + 3 * s**2) * end_value
        + (s**3 - s**2) * span * end_slope
    )


def long_term_delta_t_slope(year: float) -> float:
    """장기 포물선 −20 + 32u² 의 기울기(초/년) — d/dy 에 u = (y − 1820)/100 를 넣은 64(y − 1820)/10⁴."""
    return 64 * (year - 1820) / 10_000


def delta_t_polynomial(year: float) -> float:
    """Espenak & Meeus(2006) 의 구간별 다항식(초). 1800~2005 는 관측에 맞춘 값, 그 뒤는 외삽입니다."""
    y = year
    if y < -500 or y >= 2150:
        u = (y - 1820) / 100
        return -20 + 32 * u * u
    if y < 500:
        return _poly(y / 100, (10583.6, -1014.41, 33.78311, -5.952053, -0.1798452, 0.022174192, 0.0090316521))
    if y < 1600:
        return _poly((y - 1000) / 100, (1574.2, -556.01, 71.23472, 0.319781, -0.8503463, -0.005050998, 0.0083572073))
    if y < 1700:
        t = y - 1600
        return 120 - 0.9808 * t - 0.01532 * t * t + t**3 / 7129
    if y < 1800:
        t = y - 1700
        return 8.83 + 0.1603 * t - 0.0059285 * t * t + 0.00013336 * t**3 - t**4 / 1174000
    if y < 1860:
        return _poly(
            y - 1800,
            (13.72, -0.332447, 0.0068612, 0.0041116, -0.00037436, 0.0000121272, -0.0000001699, 0.000000000875),
        )
    if y < 1900:
        t = y - 1860
        return 7.62 + 0.5737 * t - 0.251754 * t * t + 0.01680668 * t**3 - 0.0004473624 * t**4 + t**5 / 233174
    if y < 1920:
        return _poly(y - 1900, (-2.79, 1.494119, -0.0598939, 0.0061966, -0.000197))
    if y < 1941:
        return _poly(y - 1920, (21.20, 0.84493, -0.076100, 0.0020936))
    if y < 1961:
        t = y - 1950
        return 29.07 + 0.407 * t - t * t / 233 + t**3 / 2547
    if y < 1986:
        t = y - 1975
        return 45.45 + 1.067 * t - t * t / 260 - t**3 / 718
    if y < 2005:
        return _poly(y - 2000, (63.86, 0.3345, -0.060374, 0.0017275, 0.000651814, 0.00002373599))
    if y < 2050:
        t = y - 2000
        return 62.92 + 0.32217 * t + 0.005589 * t * t
    u = (y - 1820) / 100
    return -20 + 32 * u * u - 0.5628 * (2150 - y)


def jde_from_jd_ut(jd_ut: float) -> float:
    """세계시 율리우스일 → 역학시 율리우스일."""
    return jd_ut + delta_t_seconds(decimal_year(jd_ut)) / SECONDS_PER_DAY


def jd_ut_from_jde(jde: float) -> float:
    """역학시 율리우스일 → 세계시 율리우스일(ΔT 는 천천히 변하므로 한 번 고쳐 쓰면 충분)."""
    first = jde - delta_t_seconds(decimal_year(jde)) / SECONDS_PER_DAY
    return jde - delta_t_seconds(decimal_year(first)) / SECONDS_PER_DAY


# ---------------------------------------------------------------- 지구·태양


@dataclass(frozen=True, slots=True)
class EarthSeries:
    """지구 일심 황경·거리의 VSOP87D 급수. 계수에 ``scale`` 을 곱하면 라디안·AU 가 됩니다."""

    longitude: tuple[tuple[Term, ...], ...]
    radius: tuple[tuple[Term, ...], ...]
    scale: float


#: 런타임 기본값 — Meeus 부록 III 의 축약판(전체판 대비 황경 최대 약 0.7″, 1800~2300년 절입으로 최대 17초 남짓).
#: 1799~2301년 절입은 생성기가 전체 급수(``data/vsop87/VSOP87D.ear``)로 계산해 표로 고정합니다.
TRUNCATED: Final = EarthSeries(LONGITUDE_SERIES, RADIUS_SERIES, 1e-8)


def _series(series: tuple[tuple[Term, ...], ...], tau: float, scale: float) -> float:
    total = 0.0
    power = 1.0
    for terms in series:
        total += power * sum(a * math.cos(b + c * tau) for a, b, c in terms)
        power *= tau
    return total * scale


def earth_heliocentric(jde: float, series: EarthSeries = TRUNCATED) -> tuple[float, float]:
    """지구의 일심 황경(라디안, 그 시점의 평균 춘분점·황도 기준)과 태양까지 거리(AU)."""
    tau = (jde - J2000) / 365250
    return _series(series.longitude, tau, series.scale), _series(series.radius, tau, series.scale)


#: IAU 1980 장동 — (D, M, M′, F, Ω 의 계수, Δψ 사인 계수, Δψ 의 T 계수, Δε 코사인 계수, Δε 의 T 계수),
#: 단위 0.0001". 진폭 0.003" 이상의 항만 둡니다.
_NUTATION: Final = (
    (0, 0, 0, 0, 1, -171996, -174.2, 92025, 8.9),
    (-2, 0, 0, 2, 2, -13187, -1.6, 5736, -3.1),
    (0, 0, 0, 2, 2, -2274, -0.2, 977, -0.5),
    (0, 0, 0, 0, 2, 2062, 0.2, -895, 0.5),
    (0, 1, 0, 0, 0, 1426, -3.4, 54, -0.1),
    (0, 0, 1, 0, 0, 712, 0.1, -7, 0),
    (-2, 1, 0, 2, 2, -517, 1.2, 224, -0.6),
    (0, 0, 0, 2, 1, -386, -0.4, 200, 0),
    (0, 0, 1, 2, 2, -301, 0, 129, -0.1),
    (-2, -1, 0, 2, 2, 217, -0.5, -95, 0.3),
    (-2, 0, 1, 0, 0, -158, 0, 0, 0),
    (-2, 0, 0, 2, 1, 129, 0.1, -70, 0),
    (0, 0, -1, 2, 2, 123, 0, -53, 0),
    (2, 0, 0, 0, 0, 63, 0, 0, 0),
    (0, 0, 1, 0, 1, 63, 0.1, -33, 0),
    (2, 0, -1, 2, 2, -59, 0, 26, 0),
    (0, 0, -1, 0, 1, -58, -0.1, 32, 0),
    (0, 0, 1, 2, 1, -51, 0, 27, 0),
    (-2, 0, 2, 0, 0, 48, 0, 0, 0),
    (0, 0, -2, 2, 1, 46, 0, -24, 0),
    (2, 0, 0, 2, 2, -38, 0, 16, 0),
    (0, 0, 2, 2, 2, -31, 0, 13, 0),
    (0, 0, 2, 0, 0, 29, 0, 0, 0),
    (-2, 0, 1, 2, 2, 29, 0, -12, 0),
    (0, 0, 0, 2, 0, 26, 0, 0, 0),
    (-2, 0, 0, 2, 0, -22, 0, 0, 0),
    (0, 0, -1, 2, 1, 21, 0, -10, 0),
    (0, 2, 0, 0, 0, 17, -0.1, 0, 0),
    (2, 0, -1, 0, 1, 16, 0, -8, 0),
    (-2, 2, 0, 2, 2, -16, 0.1, 7, 0),
    (0, 1, 0, 0, 1, -15, 0, 9, 0),
    (-2, 0, 1, 0, 1, -13, 0, 7, 0),
    (0, -1, 0, 0, 1, -12, 0, 6, 0),
)


def nutation_degrees(jde: float) -> tuple[float, float]:
    """황경 장동 Δψ 와 경사 장동 Δε (도)."""
    t = (jde - J2000) / 36525
    d = math.radians(297.85036 + 445267.111480 * t - 0.0019142 * t * t + t**3 / 189474)
    m = math.radians(357.52772 + 35999.050340 * t - 0.0001603 * t * t - t**3 / 300000)
    mp = math.radians(134.96298 + 477198.867398 * t + 0.0086972 * t * t + t**3 / 56250)
    f = math.radians(93.27191 + 483202.017538 * t - 0.0036825 * t * t + t**3 / 327270)
    om = math.radians(125.04452 - 1934.136261 * t + 0.0020708 * t * t + t**3 / 450000)
    dpsi = 0.0
    deps = 0.0
    for cd, cm, cmp, cf, co, s0, s1, c0, c1 in _NUTATION:
        arg = cd * d + cm * m + cmp * mp + cf * f + co * om
        dpsi += (s0 + s1 * t) * math.sin(arg)
        deps += (c0 + c1 * t) * math.cos(arg)
    return dpsi * 0.0001 * ARCSEC, deps * 0.0001 * ARCSEC


def mean_obliquity_degrees(jde: float) -> float:
    """평균 황도 경사(도, IAU 1980)."""
    t = (jde - J2000) / 36525
    return 23.43929111 - (46.8150 * t + 0.00059 * t * t - 0.001813 * t**3) * ARCSEC


def apparent_sun_longitude_jde(jde: float, series: EarthSeries = TRUNCATED) -> float:
    """역학시 ``jde`` 순간 태양의 겉보기 지심 황경(도, 0 이상 360 미만)."""
    longitude, radius = earth_heliocentric(jde, series)
    geometric = math.degrees(longitude) + 180.0
    # VSOP87 의 동적 춘분점에서 FK5 기준으로 옮기는 보정(Meeus 25.9)
    geometric -= 0.09033 * ARCSEC
    geometric += precession_correction_degrees(jde)
    dpsi, _ = nutation_degrees(jde)
    aberration = -20.4898 * ARCSEC / radius
    return (geometric + dpsi + aberration) % 360.0


def precession_correction_degrees(jde: float) -> float:
    """IAU 1976 세차로 잡은 그날 춘분점을 IAU 2000 세차율로 옮기는 황경 보정(도)."""
    return PRECESSION_RATE_CORRECTION_ARCSEC * ARCSEC * (jde - J2000) / 36525


def apparent_sun_longitude(jd_ut: float, series: EarthSeries = TRUNCATED) -> float:
    """세계시 ``jd_ut`` 순간 태양의 겉보기 황경(도)."""
    return apparent_sun_longitude_jde(jde_from_jd_ut(jd_ut), series)


def equation_of_time_minutes(jd_ut: float) -> float:
    """세계시 ``jd_ut`` 순간의 균시차(분). 양수면 해시계가 평균 시계보다 앞섭니다."""
    jde = jde_from_jd_ut(jd_ut)
    tau = (jde - J2000) / 365250
    mean_longitude = (
        280.4664567 + 360007.6982779 * tau + 0.03032028 * tau * tau + tau**3 / 49931 - tau**4 / 15300 - tau**5 / 2000000
    )
    dpsi, deps = nutation_degrees(jde)
    epsilon = math.radians(mean_obliquity_degrees(jde) + deps)
    lam = math.radians(apparent_sun_longitude_jde(jde))
    right_ascension = math.degrees(math.atan2(math.cos(epsilon) * math.sin(lam), math.cos(lam)))
    # 겉보기 황경에 넣은 세차 보정을 평균 황경에도 넣어, 춘분점 정의가 바뀌어도 균시차가 거의 그대로이게 합니다
    # (적경에는 dα/dλ 배로 들어가 남는 차이는 J2000 에서 3세기 떨어져도 0.01초 미만)
    mean_longitude += precession_correction_degrees(jde)
    e = mean_longitude - 0.0057183 - right_ascension + dpsi * math.cos(epsilon)
    e = (e + 180.0) % 360.0 - 180.0
    return e * 4.0


def solve_sun_longitude(target_degrees: float, jd_ut_guess: float, series: EarthSeries = TRUNCATED) -> float:
    """태양 겉보기 황경이 ``target_degrees`` 가 되는 세계시 율리우스일.

    ``jd_ut_guess`` 는 답에서 열흘 안쪽이면 충분합니다. 황경 차이가 1e-9° (태양 이동으로 0.1ms 쯤)
    아래로 줄 때까지 기울기 일정한 뉴턴 반복을 합니다.
    """
    jd = jd_ut_guess
    for _ in range(30):
        diff = (apparent_sun_longitude(jd, series) - target_degrees + 180.0) % 360.0 - 180.0
        if abs(diff) < 1e-9:
            break
        jd -= diff / MEAN_SUN_RATE_DEG_PER_DAY
    return jd
