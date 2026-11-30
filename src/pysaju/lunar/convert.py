"""양력 ↔ 음력."""

from __future__ import annotations

from datetime import date
from typing import TypeGuard

from pysaju._validation import require_bool, require_int, require_int_between
from pysaju.exceptions import InvalidInputError
from pysaju.lunar.calendar_table import (
    END_JDN,
    FIRST_JDN,
    LUNAR_MAX_YEAR,
    LUNAR_MIN_YEAR,
    month_containing,
    months_of,
)
from pysaju.models import LunarDate, SolarDate

#: ``date.toordinal()`` 에 더하면 율리우스 적일이 되는 수 (0001-01-01 = 1721426)
ORDINAL_TO_JDN = 1721425


def jdn_of(day: date) -> int:
    """양력 날짜 → 율리우스 적일."""
    return day.toordinal() + ORDINAL_TO_JDN


def date_of(jdn: int) -> date:
    """율리우스 적일 → 양력 날짜."""
    return date.fromordinal(jdn - ORDINAL_TO_JDN)


def _plain_int(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def is_valid_solar_date(year: object, month: object, day: object) -> bool:
    """1~9999년 사이에 실제로 있는 양력(그레고리력) 날짜인지.

    ``int`` 가 아닌 인자(``bool``·``float`` 포함)는 예외 없이 ``False`` 입니다.
    """
    if not (_plain_int(year) and _plain_int(month) and _plain_int(day)):
        return False
    try:
        date(year, month, day)
    except (ValueError, OverflowError):  # 범위 밖 날짜 / C long 을 넘는 int
        return False
    return True


def solar_to_lunar(year: int, month: int, day: int) -> LunarDate:
    """양력 날짜를 음력으로 바꿉니다(양력 1391-02-13 ~ 음력 2100년 그믐)."""
    for value, name in ((year, "year"), (month, "month"), (day, "day")):
        require_int(value, name)
    if not is_valid_solar_date(year, month, day):
        msg = f"달력에 없는 양력 날짜입니다: {year}-{month}-{day}"
        raise InvalidInputError(msg)
    jdn = jdn_of(date(year, month, day))
    span = month_containing(jdn)
    if span is None:
        msg = f"{year}-{month}-{day} 는 음력 표 범위({date_of(FIRST_JDN)} ~ {date_of(END_JDN - 1)}) 밖입니다"
        raise InvalidInputError(msg)
    return LunarDate(year=span.year, month=span.month, day=jdn - span.first_jdn + 1, is_leap_month=span.leap)


def lunar_to_solar(year: int, month: int, day: int, leap_month: bool = False) -> SolarDate:
    """음력 날짜를 양력으로 바꿉니다. 윤달이면 ``leap_month=True``."""
    y = require_int_between(year, LUNAR_MIN_YEAR, LUNAR_MAX_YEAR, "year")
    m = require_int_between(month, 1, 12, "month")
    leap = require_bool(leap_month, "leap_month")
    span = next((s for s in months_of(y) if s.month == m and s.leap == leap), None)
    if span is None:
        msg = f"음력 {y}년에는 윤{m}월이 없습니다"
        raise InvalidInputError(msg)
    d = require_int_between(day, 1, span.days, f"day(음력 {y}년 {'윤' if leap else ''}{m}월)")
    solar = date_of(span.first_jdn + d - 1)
    return SolarDate(year=solar.year, month=solar.month, day=solar.day)
