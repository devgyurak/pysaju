"""한국에서 기록된 벽시계 시각 → UTC 순간."""

from __future__ import annotations

import bisect
from dataclasses import dataclass
from datetime import date
from typing import Final

from pysaju.solar_time import _kst_table

KST_SECONDS: Final = 9 * 3600
_DAY: Final = 86400
_ORDINAL_OF_EPOCH: Final = date(1970, 1, 1).toordinal()

_STARTS: Final = tuple(t[0] for t in _kst_table.TRANSITIONS)
_OFFSETS: Final = (_kst_table.INITIAL_OFFSET_SECONDS, *(t[1] for t in _kst_table.TRANSITIONS))
_DST: Final = (False, *(t[2] for t in _kst_table.TRANSITIONS))
_DST_SECONDS: Final = 3600
#: 첫 전이 앞·마지막 전이 뒤의 끝 — 1800~2300년의 어느 순간보다도 멀리 둡니다.
_BEFORE_ALL: Final = -(1 << 62)
_AFTER_ALL: Final = 1 << 62


def wall_seconds(year: int, month: int, day: int, hour: int, minute: int) -> int:
    """벽시계 시각을 "UTC 로 읽은" 초로 — 오프셋을 빼기 전의 값."""
    days = date(year, month, day).toordinal() - _ORDINAL_OF_EPOCH
    return days * _DAY + hour * 3600 + minute * 60


def offset_at(instant: int) -> int:
    """그 UTC 순간 한국 시계의 오프셋(초)."""
    return _OFFSETS[bisect.bisect_right(_STARTS, instant)]


def standard_offset_at(instant: int) -> int:
    """그 UTC 순간 한국 시계의 표준 오프셋(초) — 서머타임 한 시간만 뺀 값.

    1908년 4월 전은 서울 지방평균시(UTC+8:27:52), 1908~1911·1954~1961년은 UTC+8:30, 그 밖은 UTC+9 입니다.
    """
    position = bisect.bisect_right(_STARTS, instant)
    return _OFFSETS[position] - (_DST_SECONDS if _DST[position] else 0)


def korea_wall_to_utc(wall: int) -> int:
    """그때의 한국 시계 규칙으로 읽은 벽시계 → UTC 초.

    서머타임이 끝나며 같은 벽시계 시각이 두 번 나오면 앞의 것(서머타임 쪽)을, 서머타임이 시작하며
    건너뛴 시각이면 전이 전의 오프셋으로 읽은 순간을 씁니다(파이썬 ``datetime`` 의 ``fold=0`` 과 같음).
    """
    candidates = [wall - offset for offset in set(_OFFSETS) if offset_at(wall - offset) == offset]
    if candidates:
        return min(candidates)
    # 건너뛴 시각: 시계가 앞으로 뛴 전이에서, 전이 전 오프셋으로 읽으면 전이 뒤이고 전이 뒤 오프셋으로
    # 읽으면 전이 전이 되는 구간입니다. 전이 전 오프셋으로 읽습니다.
    for start, before, after in zip(_STARTS, _OFFSETS, _OFFSETS[1:], strict=True):
        if wall - after < start <= wall - before:
            return wall - before
    return wall - KST_SECONDS  # pragma: no cover — 모든 벽시계 시각은 위 둘 중 하나에 걸립니다


@dataclass(frozen=True, slots=True)
class WallDaySpan:
    """한국 시계가 한 날짜를 가리킨 UTC 구간 하나(내부용) — 그 구간 안에서는 오프셋이 하나입니다.

    - ``first``·``last`` — 구간의 첫 초와 마지막 초(UTC, 둘 다 포함)
    - ``standard_offset`` — 그 구간의 표준 오프셋(서머타임 한 시간을 뺀 값, 초)
    """

    first: int
    last: int
    standard_offset: int


def korea_day_spans(year: int, month: int, day: int) -> tuple[WallDaySpan, ...]:
    """검증된 양력 날짜에 한국 시계가 그 날짜를 가리킨 UTC 구간들을 시간순으로.

    서머타임이 시작하며 건너뛴 벽시계 시각은 어느 구간에도 들지 않고, 서머타임이 끝나며 두 번 나온 시각은 두 순간이
    모두 듭니다. 오프셋이 바뀌는 날은 전이 앞뒤가 따로 나옵니다 — 1948년 9월 12일은 서머타임이 13일 0시(서머타임
    시계)에 끝나 23시대가 두 번 나오므로 두 구간입니다. 구간 사이가 떨어질 수도 있으니(자정을 넘긴 시각으로 되돌아가는
    전이) 이어져 있다고 가정하지 마세요.
    """
    midnight = wall_seconds(year, month, day, 0, 0)
    bounds = (_BEFORE_ALL, *_STARTS, _AFTER_ALL)
    spans: list[WallDaySpan] = []
    for position, offset in enumerate(_OFFSETS):
        # 오프셋 ``offset`` 은 ``bounds[position]`` 부터 다음 전이 전까지의 순간에 걸립니다. 그 가운데 벽시계(순간 +
        # 오프셋)가 그날 0시 이상 다음 날 0시 미만인 부분을 잘라 냅니다.
        first = max(bounds[position], midnight - offset)
        end = min(bounds[position + 1], midnight + _DAY - offset)
        if first < end:
            standard = offset - (_DST_SECONDS if _DST[position] else 0)
            spans.append(WallDaySpan(first=first, last=end - 1, standard_offset=standard))
    return tuple(spans)
