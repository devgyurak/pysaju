"""사주팔자 계산의 진입점."""

from __future__ import annotations

from typing import Final

from pysaju._validation import require_bool, require_day_boundary, require_gender, require_int, require_int_between
from pysaju.astro.solar_terms import TABLE_FIRST_YEAR, TABLE_LAST_YEAR
from pysaju.constants import HEAVENLY_STEMS
from pysaju.exceptions import InvalidInputError
from pysaju.features.gyeokguk import get_gyeokguk
from pysaju.features.hidden_stems import hidden_stem_chart, hidden_stem_ten_god_chart
from pysaju.features.luck_pillars import luck_pillars_from_instant
from pysaju.features.nayin import get_nayin_chart
from pysaju.features.relations import find_relations
from pysaju.features.spirits import find_spirits
from pysaju.features.strength import get_day_master_strength, get_element_counts
from pysaju.features.ten_gods import get_ten_god_chart
from pysaju.features.twelve_spirits import get_twelve_spirit_chart
from pysaju.features.twelve_stages import get_twelve_stage_chart
from pysaju.features.void_branches import get_void_branches
from pysaju.features.yongsin import get_yongsin
from pysaju.lunar.calendar_table import LUNAR_MAX_YEAR
from pysaju.lunar.convert import is_valid_solar_date, lunar_to_solar
from pysaju.models import FourPillars, SajuResult, TrueSolarTime
from pysaju.options import MIDNIGHT, DayBoundary, Gender
from pysaju.pillars import four_pillars
from pysaju.solar_time.true_solar_time import resolve_birth_moment

#: 사주를 받는 양력 연도 — 절기 표가 분 단위로 정확한 범위
SOLAR_YEARS: Final = (TABLE_FIRST_YEAR, TABLE_LAST_YEAR)
#: 사주를 받는 음력 연도 — 시작은 절기 표, 끝은 음력 표에 맞춥니다
LUNAR_YEARS: Final = (TABLE_FIRST_YEAR, LUNAR_MAX_YEAR)


def calculate_four_pillars(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    *,
    lunar: bool = False,
    leap_month: bool = False,
    true_solar_time: TrueSolarTime | None = None,
    day_boundary: DayBoundary = MIDNIGHT,
    gender: Gender | None = None,
) -> SajuResult:
    """한국에서 기록된 생년월일시로 사주팔자를 계산합니다.

    - ``year``·``month``·``day``·``hour``·``minute`` — 양력은 1800~2300년, 음력(``lunar=True``)은
      1800~2100년.
    - ``lunar``·``leap_month`` — 음력 입력과 윤달 여부.
    - ``true_solar_time`` — 기본(``None``)은 기록 시각을 그때 한국 시계의 규칙(서머타임, UTC+8:30
      시절, 1908년 전 서울 지방평균시)으로 읽어 절입과 비교할 실제 순간을 구하고, 날짜와 시진은 그 시대의
      표준시(기록 시각에서 서머타임 한 시간만 뺀 시계)로 정합니다. :class:`TrueSolarTime` 을 넘기면 날짜와
      시진을 출생지 해시계로 정합니다.
    - ``day_boundary`` — 23시대 출생의 날짜 기준(``"midnight"``·``"jasi"``·``"splitJasi"``).
    - ``gender`` — ``"male"``·``"female"`` 을 넘기면 대운도 계산합니다.

    값이 범위를 벗어나면 :class:`~pysaju.exceptions.InvalidInputError`, 타입이 틀리면 ``TypeError``.
    """
    is_lunar = require_bool(lunar, "lunar")
    is_leap = require_bool(leap_month, "leap_month")
    boundary = require_day_boundary(day_boundary)
    sex = None if gender is None else require_gender(gender)
    if true_solar_time is not None and not isinstance(true_solar_time, TrueSolarTime):
        msg = (
            f"true_solar_time: TrueSolarTime 또는 None 이 와야 하는데 {type(true_solar_time).__name__} 이(가) 왔습니다"
        )
        raise TypeError(msg)
    for value, name in ((year, "year"), (month, "month"), (day, "day")):
        require_int(value, name)
    h = require_int_between(hour, 0, 23, "hour")
    mi = require_int_between(minute, 0, 59, "minute")

    if is_lunar:
        require_int_between(year, *LUNAR_YEARS, "year")
        solar = lunar_to_solar(year, month, day, leap_month=is_leap)
        y, m, d = solar.year, solar.month, solar.day
    else:
        y = require_int_between(year, *SOLAR_YEARS, "year")
        if not is_valid_solar_date(year, month, day):
            msg = f"달력에 없는 양력 날짜입니다: {year}-{month}-{day}"
            raise InvalidInputError(msg)
        m, d = month, day

    moment = resolve_birth_moment(y, m, d, h, mi, options=true_solar_time)
    pillars = four_pillars(moment, boundary)
    luck = (
        None
        if sex is None
        else luck_pillars_from_instant(
            moment.instant,
            month_pillar=pillars.month,
            year_stem_index=HEAVENLY_STEMS.index(pillars.year.heavenly_stem),
            gender=sex,
        )
    )
    return SajuResult(
        year=pillars.year,
        month=pillars.month,
        day=pillars.day,
        hour=pillars.hour,
        ten_gods=get_ten_god_chart(pillars),
        void_branches=get_void_branches(pillars.day.heavenly_stem, pillars.day.earthly_branch),
        hidden_stems=hidden_stem_chart(pillars),
        hidden_stem_ten_gods=hidden_stem_ten_god_chart(pillars),
        twelve_stages=get_twelve_stage_chart(pillars),
        relations=find_relations(pillars),
        twelve_spirits=get_twelve_spirit_chart(pillars),
        spirits=find_spirits(pillars),
        nayin=get_nayin_chart(pillars),
        element_counts=get_element_counts(pillars),
        strength=get_day_master_strength(pillars),
        gyeokguk=get_gyeokguk(pillars),
        yongsin=get_yongsin(pillars),
        luck_pillars=luck,
    )


def four_pillars_to_string(pillars: FourPillars) -> str:
    """네 기둥을 ``"경진연주, 무인월주, 갑자일주, 갑자시주"`` 형식의 문자열로."""
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return FourPillars.__str__(pillars)
