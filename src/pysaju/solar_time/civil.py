"""한국에서 기록된 벽시계 시각 → UTC 순간."""

from __future__ import annotations

import bisect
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
