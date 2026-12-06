"""출생 기록 시각 → 계산에 쓰는 두 시각.

사주의 네 기둥은 서로 다른 "시계" 를 봅니다. 절기는 지구 어디서나 같은 순간에 들어오지만, 하루와
시진은 그 자리에서 해가 어디 있느냐로 갈립니다. 그래서 한 번의 입력에서 둘을 만듭니다.

- ``instant`` — 전 세계 공통의 순간(UTC 초). 한국 기록(:func:`resolve_birth_moment`)은 기록 시각을 그때 한국
  시계의 규칙(서머타임, UTC+8:30 시절, 1908년 전 지방평균시)으로 읽어 구하고, 시간대가 붙은 ``datetime``
  (:func:`resolve_aware_birth_moment`)은 그 ``tzinfo`` 가 가리키는 순간을 그대로 씁니다.
- ``local`` — 날짜와 시진을 가를 시계를 UTC 처럼 읽은 초. 기본은 그 기록 시계의 표준시(서머타임만 뺀 시계 —
  한국 기록이면 1908년 전 지방평균시, UTC+8:30 시절, 그 밖 UTC+9)이고, 진태양시 설정을 주면 출생지
  해시계입니다. 균시차가 섞이면 소수가 됩니다.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, tzinfo
from itertools import pairwise
from typing import Final

from pysaju.astro import ephemeris
from pysaju.models import TrueSolarTime
from pysaju.solar_time.civil import KST_SECONDS, WallDaySpan, korea_wall_to_utc, standard_offset_at, wall_seconds

_SECOND: Final = timedelta(seconds=1)
_EPOCH_UTC: Final = datetime(1970, 1, 1, tzinfo=UTC)
#: 벽시계를 "UTC 로 읽은" 초를 셀 기준 — 벽시계와 빼야 하므로 시간대가 없습니다.
_NAIVE_EPOCH: Final = datetime(1970, 1, 1)
_DAY: Final = 86400
#: 시간대의 (오프셋, 서머타임) 조합이 바뀌는 자리를 찾을 때 표본을 뜨는 간격(초). IANA tz database(tzdata 2026f)에서
#: 전이가 둘 이상인 시간대들의 1800~2300년 사이 (UTC 오프셋, 서머타임 여부)가 바뀌는 연속한 두 전이는 가장 가까운 것도
#: 166시간(America/Cambridge_Bay, 2000-10-29 → 11-05) 떨어져 있어, 한 시간 안에 두 번 바뀌어 원래대로 돌아오는 일은
#: 없습니다. 한 간격 안에서 두 번 바뀌어도 원래 값으로 돌아오지 않으면 :func:`_change_points` 가 둘 다 찾습니다.
_SCAN_STEP: Final = 3600


@dataclass(frozen=True, slots=True)
class BirthMoment:
    """환산 결과(내부용)."""

    instant: int
    local: float


def resolve_birth_moment(
    year: int, month: int, day: int, hour: int, minute: int, *, options: TrueSolarTime | None
) -> BirthMoment:
    """검증된 양력 벽시계 시각(한국)을 두 시각으로."""
    wall = wall_seconds(year, month, day, hour, minute)
    if options is None:
        # 기본: 절입 비교용 순간은 시계 이력으로 구하고, 날짜·시진은 그 시대의 표준시로 봅니다.
        # UTC+8:30 시절과 지방평균시를 지금의 UTC+9 로 옮기면 해시계에서 오히려 멀어지고, 1908년 전에는
        # 옮길 표준시도 없었습니다. 서머타임은 표준시가 아니므로 한 시간을 걷어 냅니다.
        instant = korea_wall_to_utc(wall)
        return BirthMoment(instant=instant, local=float(instant + standard_offset_at(instant)))
    instant = korea_wall_to_utc(wall) if options.historical_dst else wall - KST_SECONDS
    return BirthMoment(instant=instant, local=_solar_local(instant, options))


def resolve_aware_birth_moment(birth: datetime, *, options: TrueSolarTime | None) -> BirthMoment:
    """검증된 시간대 있는 ``datetime``(출생지의 벽시계와 그 오프셋)을 두 시각으로.

    순간은 ``datetime`` 이 가리키는 그대로이고 초 아래는 버립니다. 기본(``options`` 가 ``None``)의 날짜·시진은 한국
    기록과 같은 원칙으로 **그 순간** 출생지 시계에서 서머타임만 걷어 낸 표준시입니다.

    - 벽시계는 순간에서 다시 읽습니다(UTC 로 갔다가 같은 시간대로 돌아옴). 시계가 앞으로 뛰어 그 지역에 없던
      시각(사모아의 2011-12-30 전체, 서머타임이 시작하는 밤)이 들어와도 같은 순간의 실제 벽시계로 날짜·시진을
      정하므로, 같은 순간이 입력 모양에 따라 다른 일주를 받지 않습니다. 두 번 나온 시각은 ``fold`` 가 고른 순간을
      그대로 따릅니다.
    - 그 벽시계에서 ``dst()`` 가 양수일 때만 그만큼 뺍니다. 음수 ``dst()``(겨울에 시계를 표준보다 늦춘다고 적는
      자료)는 앞당긴 시계가 아니므로 걷어 내지 않습니다. 이 값은 시간대 자료가 정하므로, 같은 지역도 자료의 빌드에
      따라 결과가 다를 수 있습니다(아일랜드처럼 여름 시각을 표준으로 적는 자료와 서머타임으로 적는 자료).
    - 고정 오프셋(``datetime.timezone``)처럼 ``dst()`` 가 ``None`` 인 시간대는 서머타임을 알 수 없어 벽시계를 그대로
      씁니다. 다시 읽을 것도 없습니다.
    """
    instant = (birth - _EPOCH_UTC) // _SECOND
    if options is not None:
        return BirthMoment(instant=instant, local=_solar_local(instant, options))
    if birth.dst() is None:
        return BirthMoment(instant=instant, local=float((birth.replace(tzinfo=None) - _NAIVE_EPOCH) // _SECOND))
    actual = birth.astimezone(UTC).astimezone(birth.tzinfo)
    advance = actual.dst() or timedelta(0)
    standard_wall = actual.replace(tzinfo=None) - max(advance, timedelta(0))
    return BirthMoment(instant=instant, local=float((standard_wall - _NAIVE_EPOCH) // _SECOND))


def _solar_local(instant: int, options: TrueSolarTime) -> float:
    """UTC 순간 → 출생지 해시계를 UTC 처럼 읽은 초."""
    # 그 경도의 평균 태양시는 UTC 보다 경도 1° 마다 4분(240초) 앞섭니다.
    local = instant + options.longitude * 240.0
    if options.equation_of_time:
        local += ephemeris.equation_of_time_minutes(ephemeris.jd_from_unix_seconds(instant)) * 60.0
    return local


def _change_points(key: Callable[[int], Hashable], start: int, end: int) -> list[int]:
    """``[start, end)`` 의 정수 초에서 ``key`` 가 바뀌는 초(바뀐 뒤 첫 초)들을 시간순으로.

    :data:`_SCAN_STEP` 간격으로 표본을 뜨고, 이웃한 두 표본의 값이 다르면 그 사이를 이분 탐색해 바뀌는 초를 정확히
    찾습니다. 찾은 자리부터 그 간격의 끝까지 값이 또 다르면 다시 찾으므로, 한 간격 안에서 여러 번 바뀌어도(예: 30분
    사이에 두 번) 원래 값으로 돌아오지만 않으면 모두 찾습니다. 원래 값으로 돌아오면 놓치므로, 간격은 실제 전이 간격보다
    충분히 짧아야 합니다(위 상수의 근거).
    """
    samples = [*range(start, end, _SCAN_STEP), end - 1]
    points: list[int] = []
    for low, high in pairwise(samples):
        cursor = low
        while key(cursor) != key(high):
            cursor = _first_change(key, cursor, high)
            points.append(cursor)
    return points


def _first_change(key: Callable[[int], Hashable], low: int, high: int) -> int:
    """``key(low) != key(high)`` 인 두 초 사이에서 값이 처음 바뀌는 초(이분 탐색)."""
    before = key(low)
    # 불변식: key(low) == before, key(high) != before. 값이 before 로 돌아오지 않는 한 before 인 초는 처음 바뀐 자리
    # 앞에만 있으므로, 좁혀진 high 가 처음 바뀐 초입니다.
    while high - low > 1:
        middle = (low + high) // 2
        if key(middle) == before:
            low = middle
        else:
            high = middle
    return high


def aware_day_spans(year: int, month: int, day: int, zone: tzinfo) -> tuple[WallDaySpan, ...]:
    """검증된 양력 날짜에 출생지 시계(``zone``)가 그 날짜를 가리킨 UTC 구간들을 시간순으로.

    :func:`~pysaju.solar_time.civil.korea_day_spans` 의 시간대판입니다. 구간마다 표준 오프셋은
    :func:`resolve_aware_birth_moment` 의 기본 규칙과 같습니다 — 그 순간 출생지 시계의 오프셋에서 양수 ``dst()`` 만
    뺍니다. 그래서 같은 순간을 ``calculate_four_pillars_from_datetime`` 에 넣은 일주와 어긋나지 않습니다.

    - ``dst()`` 를 아는 시간대(``zoneinfo`` 등): **순간**을 훑습니다. 시계의 오프셋은 ±24시간 미만이므로 그날을 가리킬
      수 있는 순간은 그날 0시(UTC 로 읽음) 하루 앞부터 이틀 뒤 사이에 있습니다. 그 사흘에서 (오프셋, 서머타임) 조합이
      바뀌는 초를 :func:`_change_points` 로 찾고, 조합이 같은 구간마다 벽시계가 그날에 드는 부분만 남깁니다.
      서머타임으로 건너뛴 시각은 어느 구간에도 들지 않고, 두 번 나온 시각은 두 순간이 모두 들며, 시계가 그날을 통째로
      건너뛰었으면(사모아 2011-12-30) 빈 튜플입니다.
    - ``dst()`` 가 ``None`` 인 시간대(``datetime.timezone`` 등): 서머타임을 모르므로 그날의 **벽시계**를 훑어 오프셋이
      같은 구간마다 순간으로 옮기고, 표준 오프셋은 그 오프셋 그대로입니다(시간대가 붙은 ``datetime`` 입구와 같음).
    """
    midnight = wall_seconds(year, month, day, 0, 0)
    if datetime(year, month, day, 12, tzinfo=zone).dst() is None:

        def offset_at_wall(wall: int) -> int:
            offset = (_NAIVE_EPOCH + timedelta(seconds=wall)).replace(tzinfo=zone).utcoffset()
            return (offset or timedelta(0)) // _SECOND

        bounds = [midnight, *_change_points(offset_at_wall, midnight, midnight + _DAY), midnight + _DAY]
        return tuple(
            WallDaySpan(first=start - offset, last=stop - 1 - offset, standard_offset=offset)
            for start, stop in pairwise(bounds)
            for offset in (offset_at_wall(start),)
        )

    def clock_at(instant: int) -> tuple[int, int]:
        local = (_EPOCH_UTC + timedelta(seconds=instant)).astimezone(zone)
        advance = max(local.dst() or timedelta(0), timedelta(0))
        return (local.utcoffset() or timedelta(0)) // _SECOND, advance // _SECOND

    window = (midnight - _DAY, midnight + 2 * _DAY)
    bounds = [window[0], *_change_points(clock_at, *window), window[1]]
    spans: list[WallDaySpan] = []
    for start, stop in pairwise(bounds):
        offset, advance = clock_at(start)
        first = max(start, midnight - offset)
        end = min(stop, midnight + _DAY - offset)
        if first < end:
            spans.append(WallDaySpan(first=first, last=end - 1, standard_offset=offset - advance))
    return tuple(spans)


def aware_wall_text(instant: int, zone: tzinfo) -> str:
    """UTC 초 → 그때 출생지 시계가 가리킨 ``HH:MM``(초가 남으면 ``HH:MM:SS``)과 그 시계의 이름(``tzname()``).

    이름을 붙이는 것은 서머타임이 끝나며 두 번 나오는 시각(시카고 2038-11-07 의 01:51 CDT·CST)을 가르기 위해서입니다.
    """
    utc = _EPOCH_UTC + timedelta(seconds=instant)
    try:
        local = utc.astimezone(zone)
    except ValueError:
        # dst() 가 None 인 사용자 시간대는 기본 fromutc 를 쓸 수 없습니다. 오프셋은 벽시계로 정해지므로, UTC 시각을
        # 벽시계로 읽은 오프셋을 더해 보고, 그 벽시계에서 오프셋이 달라지면 한 번 더 고쳐 읽습니다(그 순간 오프셋이 바뀐
        # 시계: 23:30 에 UTC+9 → +10 이면 14:59Z 는 23:59 가 아니라 00:59).
        naive = utc.replace(tzinfo=None)
        wall = naive + (naive.replace(tzinfo=zone).utcoffset() or timedelta(0))
        wall = naive + (wall.replace(tzinfo=zone).utcoffset() or timedelta(0))
        local = wall.replace(tzinfo=zone)
    text = local.strftime("%H:%M:%S" if local.second else "%H:%M")
    name = local.tzname()
    return f"{text} {name}" if name else text
