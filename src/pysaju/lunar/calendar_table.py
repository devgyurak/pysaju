"""생성된 음력 표(:mod:`pysaju.lunar._table`)를 달 단위로 펼쳐 조회합니다."""

from __future__ import annotations

import bisect
from dataclasses import dataclass
from functools import cache
from typing import Final

from pysaju.lunar import _table

#: 음력 변환이 지원하는 첫 해와 마지막 해
LUNAR_MIN_YEAR: Final = _table.FIRST_YEAR
LUNAR_MAX_YEAR: Final = _table.FIRST_YEAR + len(_table.YEARS) - 1


@dataclass(frozen=True, slots=True)
class MonthSpan:
    """음력 한 달 — 초하루의 율리우스 적일과 날수."""

    year: int
    month: int
    leap: bool
    first_jdn: int
    days: int

    @property
    def end_jdn(self) -> int:
        """다음 달 초하루의 율리우스 적일."""
        return self.first_jdn + self.days


@cache
def months_of(year: int) -> tuple[MonthSpan, ...]:
    """검증된 음력 ``year`` 년의 달(윤달은 제 번호 평달 바로 뒤)."""
    first_jdn, leap_month, bits = _table.YEARS[year - LUNAR_MIN_YEAR]
    labels = [(m, False) for m in range(1, 13)]
    if leap_month:
        labels.insert(leap_month, (leap_month, True))
    spans: list[MonthSpan] = []
    start = first_jdn
    for i, (month, leap) in enumerate(labels):
        days = 30 if bits >> i & 1 else 29
        spans.append(MonthSpan(year, month, leap, start, days))
        start += days
    return tuple(spans)


_YEAR_STARTS: Final = tuple(row[0] for row in _table.YEARS)
#: 표가 덮는 양력 범위 — [첫 해 1월 1일, 마지막 해 마지막 달 그믐 다음 날)
FIRST_JDN: Final = _YEAR_STARTS[0]
END_JDN: Final = months_of(LUNAR_MAX_YEAR)[-1].end_jdn


def month_containing(jdn: int) -> MonthSpan | None:
    """율리우스 적일이 든 음력 달. 표 범위 밖이면 ``None``."""
    if not FIRST_JDN <= jdn < END_JDN:
        return None
    year = LUNAR_MIN_YEAR + bisect.bisect_right(_YEAR_STARTS, jdn) - 1
    for span in months_of(year):
        if jdn < span.end_jdn:
            return span
    return None  # pragma: no cover — 연도 경계가 이어져 있어 닿지 않습니다
