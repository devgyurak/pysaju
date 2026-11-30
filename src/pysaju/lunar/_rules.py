"""천문 계산으로 음력 달을 정하는 규칙 — 표 생성기와 그 검증에서만 씁니다.

현행 한국 음력(정기법)의 규칙입니다.

1. 합삭이 든 날(그 지역 표준시 기준)이 그달 초하루입니다.
2. 동지(태양 황경 270°)가 든 달이 11월입니다.
3. 이번 11월부터 다음 11월 전까지 달이 13개면, 11월 다음 달부터 차례로 보아 중기(황경이
   30° 의 배수인 절기)가 하나도 들지 않는 첫 달이 윤달이고, 바로 앞 달의 번호를 이어받습니다.

날짜 경계를 정하는 표준시는 인자로 받습니다(한국은 1912년부터 대부분 UTC+9).
"""

from __future__ import annotations

import bisect
import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from pysaju.astro._moon import new_moon_index_near, new_moon_jd_ut
from pysaju.astro.ephemeris import TRUNCATED, EarthSeries, solve_sun_longitude

#: 율리우스일(소수) → 그 순간의 표준시 UTC 오프셋(시간)
OffsetHours = Callable[[float], float]


@dataclass(frozen=True, slots=True)
class LunarMonth:
    lunar_year: int
    month: int
    leap: bool
    start_jdn: int
    days: int


def local_jdn(jd_ut: float, offset_hours: float) -> int:
    """세계시 율리우스일 → 그 표준시로 본 날짜의 율리우스 적일(정오 기준 정수)."""
    return math.floor(jd_ut + offset_hours / 24 + 0.5)


def _jd_of_gregorian(year: int, month: int, day: int) -> float:
    # 0001-01-01 의 서수 1 은 율리우스일 1721425.5 (자정)
    return date(year, month, day).toordinal() + 1721424.5


def principal_term_jdns(
    first_year: int, last_year: int, offset: OffsetHours, series: EarthSeries = TRUNCATED
) -> list[int]:
    """그 기간의 모든 중기(황경 0°, 30°, …, 330°)가 든 날(율리우스 적일), 시간순."""
    days: list[int] = []
    for year in range(first_year, last_year + 1):
        for longitude in range(0, 360, 30):
            # 춘분(0°)이 3월 20일 무렵이고 30°마다 약 30.4일
            approx = _jd_of_gregorian(year, 3, 20) + ((longitude / 30) * 30.44)
            jd = solve_sun_longitude(longitude, approx, series)
            days.append(local_jdn(jd, offset(jd)))
    return sorted(days)


def winter_solstice_jdn(year: int, offset: OffsetHours, series: EarthSeries = TRUNCATED) -> int:
    jd = solve_sun_longitude(270, _jd_of_gregorian(year, 12, 21), series)
    return local_jdn(jd, offset(jd))


def month_start_jdns(first_jd: float, last_jd: float, offset: OffsetHours) -> list[int]:
    """기간 안 모든 합삭일(초하루)의 율리우스 적일, 시간순."""
    starts: list[int] = []
    k = new_moon_index_near(first_jd) - 1
    while True:
        jd = new_moon_jd_ut(k)
        if jd > last_jd:
            break
        if jd >= first_jd:
            starts.append(local_jdn(jd, offset(jd)))
        k += 1
    return starts


def compute_months(
    first_year: int, last_year: int, offset: OffsetHours, series: EarthSeries = TRUNCATED
) -> list[LunarMonth]:
    """음력 ``first_year`` 1월부터 ``last_year`` 12월(윤달 포함)까지의 달."""
    starts = month_start_jdns(_jd_of_gregorian(first_year - 1, 10, 1), _jd_of_gregorian(last_year + 2, 3, 1), offset)
    terms = principal_term_jdns(first_year - 1, last_year + 1, offset, series)

    def has_principal_term(i: int) -> bool:
        j = bisect.bisect_left(terms, starts[i])
        return j < len(terms) and terms[j] < starts[i + 1]

    def month_of(day: int) -> int:
        return bisect.bisect_right(starts, day) - 1

    months: list[LunarMonth] = []
    for solstice_year in range(first_year - 1, last_year + 1):
        begin = month_of(winter_solstice_jdn(solstice_year, offset, series))
        end = month_of(winter_solstice_jdn(solstice_year + 1, offset, series))
        count = end - begin
        if count not in (12, 13):
            msg = f"{solstice_year}년 동지 사이에 달이 {count}개입니다"
            raise ValueError(msg)
        leap_index = -1
        if count == 13:
            leap_index = next(i for i in range(begin + 1, end) if not has_principal_term(i))
        number = 10
        for i in range(begin, end):
            leap = i == leap_index
            if not leap:
                number = number % 12 + 1
            year = solstice_year if number >= 11 else solstice_year + 1
            if first_year <= year <= last_year:
                months.append(LunarMonth(year, number, leap, starts[i], starts[i + 1] - starts[i]))
    return months
