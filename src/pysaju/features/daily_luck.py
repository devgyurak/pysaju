"""일진(日辰)·일운(日運).

- 일진 — 양력 날짜 하루의 간지. 율리우스 적일에서 바로 셉니다(:mod:`pysaju.pillars` 의 일주와 같은 산술).
  간지는 역법이 바뀌어도 끊기지 않고 하루에 한 칸씩 돌므로, 날짜는 그레고리력을 1년까지 거슬러 늘린
  달력(proleptic)으로 받습니다.
- 일운 — 그날의 일진과, 사주의 일간 기준 십신(지지는 본기). 세운·월운과 같은 십신 규칙입니다.

하루는 달력의 자정에 시작합니다. 23시대 출생을 다음 날로 보는 관법(``day_boundary="jasi"``)과 서머타임을
걷어 내는 규칙은 출생 시각의 일주를 정하는 규칙이라 여기에는 들어오지 않습니다. 새 천문 계산은 없습니다.
"""

from __future__ import annotations

from datetime import date

from pysaju._validation import require_int
from pysaju.exceptions import InvalidInputError
from pysaju.features.ten_gods import ten_god_pair
from pysaju.lunar.convert import is_valid_solar_date, jdn_of
from pysaju.models import DailyLuck, Pillar, SajuResult, SolarDate, ThreePillarsResult, require_saju_or_three_pillars
from pysaju.pillars import day_pillar


def _require_solar_date(year: object, month: object, day: object) -> date:
    """1~9999년(파이썬 ``date`` 범위)에 실제로 있는 양력 날짜."""
    y, m, d = require_int(year, "year"), require_int(month, "month"), require_int(day, "day")
    if not is_valid_solar_date(y, m, d):
        msg = f"달력에 없는 양력 날짜입니다: {y}-{m}-{d}"
        raise InvalidInputError(msg)
    return date(y, m, d)


def get_day_pillar(year: int, month: int, day: int) -> Pillar:
    """양력 ``year``-``month``-``day`` 의 일진(1~9999년).

    하루는 달력의 자정에 시작합니다. 기본 관법 사주의 일주는 출생 날짜의 일진이지만, ``jasi`` 관법의 23시대 출생과
    서머타임 시기의 0시대 기록(표준시로는 전날)은 일주가 이 값과 다릅니다.
    """
    return day_pillar(jdn_of(_require_solar_date(year, month, day)))


def get_daily_luck(saju: SajuResult | ThreePillarsResult, year: int, month: int, day: int) -> DailyLuck:
    """사주 ``saju`` 의 양력 ``year``-``month``-``day`` 일운(1~9999년). 생시를 모르는 사주도 받습니다."""
    s = require_saju_or_three_pillars(saju)
    when = _require_solar_date(year, month, day)
    pillar = day_pillar(jdn_of(when))
    return DailyLuck(
        date=SolarDate(when.year, when.month, when.day),
        pillar=pillar,
        ten_gods=ten_god_pair(s.day.stem_index, pillar),
    )
