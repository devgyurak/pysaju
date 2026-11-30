"""양력·음력 날짜."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SolarDate:
    """양력(그레고리력) 날짜."""

    year: int
    month: int
    day: int


@dataclass(frozen=True, slots=True)
class LunarDate:
    """음력 날짜. 윤달이면 ``is_leap_month`` 가 참입니다."""

    year: int
    month: int
    day: int
    is_leap_month: bool
