"""24절기 절입 시각.

절기 번호는 소한 0 부터 동지 23 까지이고, 번호 ``i`` 의 절기는 태양 겉보기 황경이
``285° + 15°·i`` 가 되는 순간입니다. 짝수 번호가 사주의 달을 여는 절(節)이고 그중 입춘(2)이
사주의 해를 엽니다.

1800~2300년은 미리 계산해 둔 표(:mod:`pysaju.astro._terms_table`)를 읽고, 그 밖의 해(1~9999년)는
같은 천문 계산을 그 자리에서 합니다. 어느 쪽이든 결과는 가장 가까운 분(UTC)입니다.
"""

from __future__ import annotations

import bisect
from datetime import UTC, date, datetime, timedelta
from functools import cache
from itertools import accumulate
from typing import Final

from pysaju._validation import require_int_between
from pysaju.astro import _terms_table
from pysaju.astro.ephemeris import solve_sun_longitude, unix_seconds_from_jd
from pysaju.models import SolarTerm

SOLAR_TERM_NAMES: Final = (
    "소한", "대한", "입춘", "우수", "경칩", "춘분", "청명", "곡우", "입하", "소만", "망종", "하지",
    "소서", "대서", "입추", "처서", "백로", "추분", "한로", "상강", "입동", "소설", "대설", "동지",
)  # fmt: skip
SOLAR_TERM_NAMES_HANJA: Final = (
    "小寒", "大寒", "立春", "雨水", "驚蟄", "春分", "淸明", "穀雨", "立夏", "小滿", "芒種", "夏至",
    "小暑", "大暑", "立秋", "處暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至",
)  # fmt: skip

#: 정밀 표가 있는 범위
TABLE_FIRST_YEAR: Final = _terms_table.FIRST_YEAR
TABLE_LAST_YEAR: Final = _terms_table.LAST_YEAR
#: 절기를 구할 수 있는 범위(``datetime`` 이 표현하는 해)
MIN_YEAR: Final = 1
MAX_YEAR: Final = 9999
LICHUN: Final = 2

_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
_TABLE_MINUTES: Final = tuple(accumulate(_terms_table.DELTAS, initial=_terms_table.FIRST_MINUTE))
#: 표의 절입 시각(초). 해와 번호 순서가 곧 시간 순서라, 위치 ``p`` 의 절기는 ``(첫 해 + p // 24)`` 년
#: ``p % 24`` 번입니다 — 순간 조회를 이 한 줄에 대한 이분 탐색으로 끝냅니다.
_TABLE_SECONDS: Final = tuple(minute * 60 for minute in _TABLE_MINUTES)
#: 이분 탐색을 쓰는 순간의 범위 — 표 둘째 해 소한부터 마지막 해 소한 전까지. 그 안에서는 앞뒤 절과
#: 직전 입춘이 모두 표에 있고, 바깥(표의 첫·마지막 해 언저리와 표 밖)은 앞뒤 해를 모아 찾습니다.
_FAST_START: Final = _TABLE_SECONDS[24]
_FAST_END: Final = _TABLE_SECONDS[-24]


@cache
def _computed_minute(year: int, index: int) -> int:
    # 소한은 1월 5일 무렵, 절기 사이는 평균 15.22일 — 반복 해법의 출발점으로 충분합니다.
    guess = date(year, 1, 5).toordinal() + 1721424.5 + index * 15.2184
    seconds = unix_seconds_from_jd(solve_sun_longitude((285 + 15 * index) % 360, guess))
    return round(seconds / 60)


def term_minute(year: int, index: int) -> int:
    """검증된 ``year``·``index`` 의 절입 시각(1970-01-01T00:00Z 부터의 분)."""
    if TABLE_FIRST_YEAR <= year <= TABLE_LAST_YEAR:
        return _TABLE_MINUTES[(year - TABLE_FIRST_YEAR) * 24 + index]
    return _computed_minute(year, index)


def term_seconds(year: int, index: int) -> int:
    """절입 시각(1970-01-01T00:00Z 부터의 초)."""
    return term_minute(year, index) * 60


def get_solar_term(year: int, index: int) -> SolarTerm:
    """``year`` 년의 ``index`` 번 절기(0 소한 … 23 동지).

    ``date`` 는 UTC 기준의 절입 순간입니다. 1800~2300년은 미리 계산한 표, 그 밖(1~9999년)은 즉석
    계산입니다. 먼 과거·미래일수록 지구 자전 감속(ΔT)의 불확실성 때문에 실제와 차이가 커집니다.
    """
    y = require_int_between(year, MIN_YEAR, MAX_YEAR, "year")
    i = require_int_between(index, 0, 23, "index")
    return SolarTerm(
        index=i,
        name=SOLAR_TERM_NAMES[i],
        hanja=SOLAR_TERM_NAMES_HANJA[i],
        date=_EPOCH + timedelta(minutes=term_minute(y, i)),
    )


def get_solar_terms_of_year(year: int) -> tuple[SolarTerm, ...]:
    """``year`` 년의 24절기를 시간순으로."""
    return tuple(get_solar_term(year, i) for i in range(24))


def _recent_terms(instant_seconds: float, indices: range | tuple[int, ...]) -> list[tuple[int, int, int]]:
    """순간 앞뒤 해의 해당 절기들 — ``(초, 연도, 번호)`` 시간순."""
    year = (_EPOCH + timedelta(seconds=instant_seconds)).year
    return sorted(
        (term_seconds(y, i), y, i) for y in range(max(MIN_YEAR, year - 1), min(MAX_YEAR, year + 1) + 1) for i in indices
    )


def _table_entry(position: int) -> tuple[int, int, int]:
    return _TABLE_SECONDS[position], TABLE_FIRST_YEAR + position // 24, position % 24


def jeol_at_or_before(instant_seconds: float) -> tuple[int, int, int]:
    """순간과 같거나 앞선 마지막 절(節) — ``(초, 연도, 번호)``."""
    if _FAST_START <= instant_seconds < _FAST_END:
        position = bisect.bisect_right(_TABLE_SECONDS, instant_seconds) - 1
        return _table_entry(position - position % 2)  # 절은 짝수 번호 — 중기면 바로 앞 절로
    terms = _recent_terms(instant_seconds, range(0, 24, 2))
    position = bisect.bisect_right(terms, (instant_seconds, MAX_YEAR + 1, 0)) - 1
    return terms[position]


def jeol_after(instant_seconds: float) -> tuple[int, int, int]:
    """순간보다 뒤인 첫 절(節) — ``(초, 연도, 번호)``."""
    if _FAST_START <= instant_seconds < _FAST_END:
        position = bisect.bisect_right(_TABLE_SECONDS, instant_seconds)
        return _table_entry(position + position % 2)  # 중기면 바로 뒤 절로
    terms = _recent_terms(instant_seconds, range(0, 24, 2))
    position = bisect.bisect_right(terms, (instant_seconds, MAX_YEAR + 1, 0))
    return terms[position]


def saju_year_at(instant_seconds: float) -> int:
    """순간이 속한 사주의 해 — 마지막으로 지난 입춘의 양력 연도."""
    if _FAST_START <= instant_seconds < _FAST_END:
        _, year, index = _table_entry(bisect.bisect_right(_TABLE_SECONDS, instant_seconds) - 1)
        return year if index >= LICHUN else year - 1  # 소한·대한은 아직 그해 입춘 전
    lichuns = _recent_terms(instant_seconds, (LICHUN,))
    position = bisect.bisect_right(lichuns, (instant_seconds, MAX_YEAR + 1, 0)) - 1
    return lichuns[position][1]


def saju_month_at(instant_seconds: float) -> int:
    """순간이 속한 절기 달의 번호(1 = 인월 … 12 = 축월)."""
    _, _, index = jeol_at_or_before(instant_seconds)
    # 입춘(2)이 1, 경칩(4)이 2 … 대설(22)이 11, 소한(0)이 12
    return (index // 2 + 11) % 12 + 1
