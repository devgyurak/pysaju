"""사주 네 기둥.

- 연주 — 출생 순간 직전의 입춘이 든 해. 서기 4년(갑자년)부터 60년 주기입니다.
- 월주 — 직전 절(節)이 정하는 달. 월간은 연간에서 정해집니다(오호둔: 갑·기년 인월이 병인).
- 일주 — 출생지 기준 날짜의 율리우스 적일에서 바로 셉니다. 율리우스 적일 0 이 계해 다음날 쪽으로
  49 칸 어긋나 있어 ``(JDN + 49) mod 60`` 이 60갑자 번호입니다. (KASI 일진 8,162개로 확인)
- 시주 — 시지는 출생지 시각의 시진(자시 23:00~00:59 부터 두 시간씩), 시간은 일간에서 정해집니다
  (오자둔: 갑·기일 자시가 갑자).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Final

from pysaju.astro.solar_terms import saju_month_at, saju_year_at
from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS
from pysaju.ganji import pillar_at
from pysaju.models import FourPillars, Pillar
from pysaju.options import JASI, SPLIT_JASI, DayBoundary
from pysaju.solar_time.true_solar_time import BirthMoment

JDN_TO_SEXAGENARY: Final = 49
_ORDINAL_TO_JDN: Final = 1721425
_ORDINAL_OF_EPOCH: Final = date(1970, 1, 1).toordinal()


def year_pillar(saju_year: int) -> Pillar:
    """사주 연도 → 연주."""
    return pillar_at(saju_year - 4)


def month_pillar(saju_year: int, month_number: int) -> Pillar:
    """사주 연도와 절기 달 번호(1 = 인월 … 12 = 축월) → 월주."""
    year_stem = (saju_year - 4) % 10
    first_stem = (year_stem % 5) * 2 + 2  # 그해 인월의 천간: 갑기→병, 을경→무, 병신→경, 정임→임, 무계→갑
    stem = (first_stem + month_number - 1) % 10
    branch = (month_number + 1) % 12  # 인월(1)의 지지는 인(2)
    return _pillar(stem, branch)


def _pillar(stem: int, branch: int) -> Pillar:
    return Pillar(HEAVENLY_STEMS[stem], EARTHLY_BRANCHES[branch])


@dataclass(frozen=True, slots=True)
class LocalClock:
    """출생지 시계로 본 날짜(율리우스 적일)와 하루 중 분."""

    jdn: int
    minute_of_day: int


def local_clock(local_seconds: float) -> LocalClock:
    whole = math.floor(local_seconds)  # 시계가 가리키는 초 — 소수는 버림
    days, seconds = divmod(whole, 86400)
    return LocalClock(jdn=days + _ORDINAL_OF_EPOCH + _ORDINAL_TO_JDN, minute_of_day=seconds // 60)


def shichen(minute_of_day: int) -> int:
    """하루 중 분 → 시진 번호(0 = 자 … 11 = 해). 자시는 23:00 에 시작합니다."""
    return (minute_of_day // 60 + 1) // 2 % 12


def day_and_hour_pillars(clock: LocalClock, day_boundary: DayBoundary) -> tuple[Pillar, Pillar]:
    """일주와 시주. 23시대는 관법에 따라 일주·시간의 기준일이 다음 날로 넘어갑니다."""
    late_zi = clock.minute_of_day >= 23 * 60
    day_jdn = clock.jdn + (1 if late_zi and day_boundary == JASI else 0)
    stem_day_jdn = clock.jdn + (1 if late_zi and day_boundary in (JASI, SPLIT_JASI) else 0)
    branch = shichen(clock.minute_of_day)
    day_stem = (stem_day_jdn + JDN_TO_SEXAGENARY) % 10
    hour_stem = ((day_stem % 5) * 2 + branch) % 10
    return pillar_at(day_jdn + JDN_TO_SEXAGENARY), _pillar(hour_stem, branch)


def four_pillars(moment: BirthMoment, day_boundary: DayBoundary) -> FourPillars:
    """출생 시각 → 네 기둥."""
    saju_year = saju_year_at(moment.instant)
    day, hour = day_and_hour_pillars(local_clock(moment.local), day_boundary)
    return FourPillars(
        year=year_pillar(saju_year),
        month=month_pillar(saju_year, saju_month_at(moment.instant)),
        day=day,
        hour=hour,
    )
