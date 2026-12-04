"""12운성(十二運星).

천간 하나가 지지 열둘을 지나며 거치는 장생·목욕·관대·건록·제왕·쇠·병·사·묘·절·태·양의 단계입니다. 규칙은
산술 하나입니다 — 천간의 장생지(:data:`pysaju.constants.STEM_LONG_LIFE_BRANCH_INDEX`)에서 시작해 양간은 지지
순서대로, 음간은 거꾸로 셉니다(양생음사). 관법 두 가지를 키워드 인자로 고릅니다.

- ``yin_direction`` — ``"reverse"``(양생음사, 기본) · ``"same"``(음양동생: 음간도 짝 양간처럼 셈)
- ``earth_follows`` — ``"fire"``(화토동법, 기본: 무·기가 병·정을 따름) · ``"water"``(수토동법: 임·계를 따름)

근거 문헌과 관법마다의 차이는 docs/four-pillars.md 의 "12운성" 절에 있습니다.
"""

from __future__ import annotations

from pysaju._validation import (
    require_earth_follows,
    require_earthly_branch,
    require_heavenly_stem,
    require_yin_direction,
)
from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS, STEM_LONG_LIFE_BRANCH_INDEX, TWELVE_STAGES
from pysaju.models import FourPillars, ThreePillars, ThreePillarTwelveStageChart, TwelveStageChart
from pysaju.options import (
    EARTH_FOLLOWS_FIRE,
    EARTH_FOLLOWS_WATER,
    YIN_REVERSE,
    YIN_SAME,
    EarthFollows,
    TwelveStage,
    YinDirection,
)

#: 무(4)·기(5)를 수토동법에서 임(8)·계(9)로 옮기는 거리
_EARTH_TO_WATER = 4


def _stage(stem: int, branch: int, yin_direction: YinDirection, earth_follows: EarthFollows) -> TwelveStage:
    # 관법은 "어느 천간의 장생지를 빌려 어느 방향으로 세는가" 만 바꿉니다. 먼저 토를 따를 오행으로 옮기고,
    # 음양동생이면 음간을 짝 양간(바로 앞 천간)으로 옮겨 순행시킵니다.
    source = stem + _EARTH_TO_WATER if earth_follows == EARTH_FOLLOWS_WATER and stem in (4, 5) else stem
    if yin_direction == YIN_SAME:
        source -= source % 2
    start = STEM_LONG_LIFE_BRANCH_INDEX[source]
    steps = branch - start if source % 2 == 0 else start - branch
    return TWELVE_STAGES[steps % 12]


def get_twelve_stage(
    stem: str,
    branch: str,
    *,
    yin_direction: YinDirection = YIN_REVERSE,
    earth_follows: EarthFollows = EARTH_FOLLOWS_FIRE,
) -> TwelveStage:
    """천간 ``stem`` 이 지지 ``branch`` 에서 놓이는 12운성 단계.

    ``yin_direction`` 은 ``"reverse"``(양생음사, 기본)·``"same"``(음양동생), ``earth_follows`` 는
    ``"fire"``(화토동법, 기본)·``"water"``(수토동법) 입니다.
    """
    s = HEAVENLY_STEMS.index(require_heavenly_stem(stem))
    b = EARTHLY_BRANCHES.index(require_earthly_branch(branch))
    return _stage(s, b, require_yin_direction(yin_direction), require_earth_follows(earth_follows))


def get_twelve_stage_chart(
    pillars: FourPillars,
    *,
    yin_direction: YinDirection = YIN_REVERSE,
    earth_follows: EarthFollows = EARTH_FOLLOWS_FIRE,
) -> TwelveStageChart:
    """일간을 기준으로 네 기둥 지지(연지·월지·일지·시지)의 12운성을 봅니다(봉법).

    :class:`~pysaju.models.SajuResult` 도 :class:`~pysaju.models.FourPillars` 이므로 그대로 넘길 수 있습니다.
    """
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    direction = require_yin_direction(yin_direction)
    earth = require_earth_follows(earth_follows)
    day = pillars.day.stem_index
    year, month, day_stage, hour = (_stage(day, p.branch_index, direction, earth) for p in pillars.pillars)
    return TwelveStageChart(year=year, month=month, day=day_stage, hour=hour)


def three_pillar_twelve_stage_chart(pillars: ThreePillars) -> ThreePillarTwelveStageChart:
    """세 기둥 지지의 12운성(기본 관법) — :class:`~pysaju.models.ThreePillarsResult` 를 채우는 데 씁니다."""
    day = pillars.day.stem_index
    year, month, day_stage = (_stage(day, p.branch_index, YIN_REVERSE, EARTH_FOLLOWS_FIRE) for p in pillars.pillars)
    return ThreePillarTwelveStageChart(year=year, month=month, day=day_stage)
