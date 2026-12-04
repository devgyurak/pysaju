"""세운(歲運)·월운(月運).

- 세운 — 사주 연도 하나(그해 입춘부터 다음 해 입춘 전까지). 간지는 그해의 연주와 같습니다.
- 월운 — 세운 안의 절기 달 열둘(인월~축월). 간지는 오호둔으로 정한 월주와 같고, 각 달은 절(節)의 절입
  순간에 시작합니다. 축월은 다음 양력 해의 소한에 시작합니다.
- 십신 — 사주의 일간 기준(지지는 본기). 사주 원국의 십신과 같은 규칙입니다.
- 걸린 대운 — 세운은 입춘 순간, 월운은 그 달 절입 순간에 시작해 있던 대운, 곧 교운 순간
  (:attr:`~pysaju.models.LuckPillar.start`)이 그 순간과 같거나 앞선 마지막 대운입니다. 성별 없이 만든 사주,
  첫 대운 전, 마지막 대운이 끝난 뒤(교운 + 10년)는 ``None`` 입니다. 생시를 모르는 사주
  (:class:`~pysaju.models.ThreePillarsResult`)는 교운 순간을 알 수 없어 늘 ``None`` 입니다.

새 천문 계산은 없습니다. 절입 순간은 절기 표에서 읽습니다.
"""

from __future__ import annotations

import bisect
from datetime import datetime, timedelta
from typing import Final

from pysaju._validation import require_int_between
from pysaju.astro.solar_terms import LICHUN, TABLE_FIRST_YEAR, TABLE_LAST_YEAR, get_solar_term
from pysaju.features.luck_pillars import DECADE_SECONDS
from pysaju.features.ten_gods import ten_god_pair
from pysaju.models import (
    LuckPillar,
    MonthlyLuck,
    SajuResult,
    SolarTerm,
    ThreePillarsResult,
    YearlyLuck,
    require_saju_or_three_pillars,
)
from pysaju.pillars import month_pillar, year_pillar

#: 세운·월운을 받는 사주 연도. 마지막 해의 끝(다음 해 입춘)과 축월(다음 해 소한)까지 절기 표 안에 있어야
#: 하므로 표의 마지막 해(2300)는 뺍니다 — 표 밖은 즉석 계산이라 플랫폼마다 마지막 비트가 다를 수 있습니다.
FIRST_YEAR: Final = TABLE_FIRST_YEAR
LAST_YEAR: Final = TABLE_LAST_YEAR - 1
_DECADE: Final = timedelta(seconds=DECADE_SECONDS)


def _luck_pillar_at(saju: SajuResult | ThreePillarsResult, moment: datetime) -> LuckPillar | None:
    """``moment`` 에 걸린 대운 — 교운 순간이 ``moment`` 와 같거나 앞선 마지막 대운."""
    if not isinstance(saju, SajuResult) or saju.luck_pillars is None:
        return None
    pillars = saju.luck_pillars.pillars
    position = bisect.bisect_right(pillars, moment, key=lambda p: p.start)
    if position == 0:
        return None
    current = pillars[position - 1]
    # 끝(교운 + 10년)을 더하지 않고 빼서 비교합니다 — 9999년 가까운 교운에 10년을 더하면 datetime 이 넘칩니다.
    return current if moment - current.start < _DECADE else None


def _opening_jeol(year: int, month: int) -> SolarTerm:
    """사주 연도 ``year`` 의 ``month`` 번째 절기 달을 여는 절. 13 은 다음 해 인월(입춘)입니다."""
    # 인월(1)은 그해 입춘(2), … 자월(11)은 대설(22), 축월(12)은 다음 해 소한(0), 13 은 다음 해 입춘(2)이 엽니다.
    return get_solar_term(year + month // 12, 2 * month % 24)


def _monthly(
    saju: SajuResult | ThreePillarsResult, year: int, month: int, term: SolarTerm, end: datetime
) -> MonthlyLuck:
    pillar = month_pillar(year, month)
    return MonthlyLuck(
        year=year,
        month=month,
        pillar=pillar,
        ten_gods=ten_god_pair(saju.day.stem_index, pillar),
        term=term,
        end=end,
        luck_pillar=_luck_pillar_at(saju, term.date),
    )


def get_yearly_luck(saju: SajuResult | ThreePillarsResult, year: int) -> YearlyLuck:
    """사주 ``saju`` 의 ``year`` 년 세운(입춘~다음 해 입춘).

    ``year`` 는 사주 연도(1800~2299)입니다. 입춘 전의 1~2월은 앞 해의 세운에 듭니다. 생시를 모르는 사주
    (:class:`~pysaju.models.ThreePillarsResult`)도 받고, 그때 ``luck_pillar`` 는 ``None`` 입니다.
    """
    s = require_saju_or_three_pillars(saju)
    y = require_int_between(year, FIRST_YEAR, LAST_YEAR, "year")
    start = get_solar_term(y, LICHUN).date
    pillar = year_pillar(y)
    return YearlyLuck(
        year=y,
        pillar=pillar,
        ten_gods=ten_god_pair(s.day.stem_index, pillar),
        start=start,
        end=get_solar_term(y + 1, LICHUN).date,
        luck_pillar=_luck_pillar_at(s, start),
    )


def get_monthly_luck(saju: SajuResult | ThreePillarsResult, year: int) -> tuple[MonthlyLuck, ...]:
    """사주 ``saju`` 의 ``year`` 년 세운 안 열두 달의 월운(인월~축월, 시간순).

    ``year`` 는 사주 연도(1800~2299)입니다. 마지막 축월은 ``year + 1`` 년 소한에 시작합니다. 생시를 모르는 사주도
    받고, 그때 ``luck_pillar`` 는 ``None`` 입니다.
    """
    s = require_saju_or_three_pillars(saju)
    y = require_int_between(year, FIRST_YEAR, LAST_YEAR, "year")
    jeols = [_opening_jeol(y, month) for month in range(1, 14)]
    return tuple(_monthly(s, y, month, jeols[month - 1], jeols[month].date) for month in range(1, 13))
