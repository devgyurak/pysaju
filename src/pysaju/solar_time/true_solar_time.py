"""출생 기록 시각 → 계산에 쓰는 두 시각.

사주의 네 기둥은 서로 다른 "시계" 를 봅니다. 절기는 지구 어디서나 같은 순간에 들어오지만, 하루와
시진은 그 자리에서 해가 어디 있느냐로 갈립니다. 그래서 한 번의 입력에서 둘을 만듭니다.

- ``instant`` — 전 세계 공통의 순간(UTC 초). 기록 시각을 그때 한국 시계의 규칙(서머타임,
  UTC+8:30 시절, 1908년 전 지방평균시)으로 읽어 구합니다.
- ``local`` — 날짜와 시진을 가를 시계를 UTC 처럼 읽은 초. 기본은 그 시대 한국의 표준시(기록 시각에서
  서머타임 한 시간만 뺀 시계 — 1908년 전 지방평균시, UTC+8:30 시절, 그 밖 UTC+9)이고, 진태양시 설정을
  주면 출생지 해시계입니다. 균시차가 섞이면 소수가 됩니다.
"""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.astro import ephemeris
from pysaju.models import TrueSolarTime
from pysaju.solar_time.civil import KST_SECONDS, korea_wall_to_utc, standard_offset_at, wall_seconds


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
    # 그 경도의 평균 태양시는 UTC 보다 경도 1° 마다 4분(240초) 앞섭니다.
    local = instant + options.longitude * 240.0
    if options.equation_of_time:
        local += ephemeris.equation_of_time_minutes(ephemeris.jd_from_unix_seconds(instant)) * 60.0
    return BirthMoment(instant=instant, local=local)
