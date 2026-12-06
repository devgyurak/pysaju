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

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

from pysaju.astro import ephemeris
from pysaju.models import TrueSolarTime
from pysaju.solar_time.civil import KST_SECONDS, korea_wall_to_utc, standard_offset_at, wall_seconds

_SECOND: Final = timedelta(seconds=1)
_EPOCH_UTC: Final = datetime(1970, 1, 1, tzinfo=UTC)
#: 벽시계를 "UTC 로 읽은" 초를 셀 기준 — 벽시계와 빼야 하므로 시간대가 없습니다.
_NAIVE_EPOCH: Final = datetime(1970, 1, 1)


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
