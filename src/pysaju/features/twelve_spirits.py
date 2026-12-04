"""12신살(十二神煞).

기준 지지가 속한 삼합의 절지(絶地)에 겁살을 두고, 지지 순서대로 겁살·재살·천살·지살·연살·월살·망신·장성·반안·
역마·육해·화개를 붙입니다. 절지는 삼합 생지의 세 칸 앞이므로 규칙은 산술 하나입니다.

    자리 = (지지 − 기준 삼합의 생지 + 3) mod 12

생지는 :data:`pysaju.constants.THREE_COMBINATIONS` 에서 찾습니다 — 4×12 표를 따로 두지 않습니다. 열두 자리는
삼합 오행의 양간이 그 지지에서 놓이는 12운성(절·태·양·장생 … 묘)과 나란합니다.

이름은 현대 한국에서 통용되는 체계입니다. 지살·연살·월살을 포함한 열두 이름의 순서는 「격치총서」 의 「馬前神殺」
(신·자·진생은 인에서 역마를 시작해 순행)과 같지만, 「오행정기」 는 地殺 을 겁살 앞 5진(우리 월살 자리)에 두어 고전
사이에서 갈립니다. 육해는 지지의 해(害) 관계와 다른 개념입니다. 자리마다의 근거와 출처 수준은
docs/four-pillars.md 의 "12신살" 절에 있습니다.
"""

from __future__ import annotations

from typing import Final

from pysaju._validation import require_earthly_branch, require_spirit_base
from pysaju.constants import EARTHLY_BRANCHES, THREE_COMBINATIONS, TWELVE_SPIRITS
from pysaju.models import FourPillars, ThreePillars, ThreePillarTwelveSpiritChart, TwelveSpiritChart
from pysaju.options import SPIRIT_BASE_DAY, SPIRIT_BASE_YEAR, SpiritBase, TwelveSpirit

#: 지지마다 그 지지가 속한 삼합의 생지 번호 — 삼합 표에서 유도해 출처를 하나로 둡니다.
_LONG_LIFE_OF: Final = tuple(
    next(birth for birth, cardinal, tomb, _ in THREE_COMBINATIONS if branch in (birth, cardinal, tomb))
    for branch in range(12)
)
#: 겁살(절지)이 생지보다 앞서는 칸 수 — 장생 앞의 절·태·양
_BEFORE_LONG_LIFE: Final = 3


def _spirit(branch: int, base: int) -> TwelveSpirit:
    return TWELVE_SPIRITS[(branch - _LONG_LIFE_OF[base] + _BEFORE_LONG_LIFE) % 12]


def get_twelve_spirit(branch: str, *, base_branch: str) -> TwelveSpirit:
    """기준 지지 ``base_branch`` 의 삼합에서 본 지지 ``branch`` 의 12신살.

    대운·세운의 지지도 이 함수에 연지(또는 일지)를 기준으로 넘겨 봅니다.
    """
    b = EARTHLY_BRANCHES.index(require_earthly_branch(branch))
    base = EARTHLY_BRANCHES.index(require_earthly_branch(base_branch, "base_branch"))
    return _spirit(b, base)


def get_twelve_spirit_chart(pillars: FourPillars, *, base: SpiritBase = SPIRIT_BASE_YEAR) -> TwelveSpiritChart:
    """네 기둥 지지(연지·월지·일지·시지)의 12신살.

    ``base`` 는 ``"year"``(연지 기준, 기본)·``"day"``(일지 기준) 입니다. :class:`~pysaju.models.SajuResult` 도
    :class:`~pysaju.models.FourPillars` 이므로 그대로 넘길 수 있습니다.
    """
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    chosen = require_spirit_base(base)
    origin = (pillars.day if chosen == SPIRIT_BASE_DAY else pillars.year).branch_index
    year, month, day, hour = (_spirit(p.branch_index, origin) for p in pillars.pillars)
    return TwelveSpiritChart(year=year, month=month, day=day, hour=hour)


def three_pillar_twelve_spirit_chart(pillars: ThreePillars) -> ThreePillarTwelveSpiritChart:
    """세 기둥 지지의 12신살(연지 기준) — :class:`~pysaju.models.ThreePillarsResult` 를 채우는 데 씁니다."""
    origin = pillars.year.branch_index
    year, month, day = (_spirit(p.branch_index, origin) for p in pillars.pillars)
    return ThreePillarTwelveSpiritChart(year=year, month=month, day=day)
