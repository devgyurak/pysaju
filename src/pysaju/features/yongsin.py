"""용신(用神) 후보 — 억부용신과 조후용신.

용신은 해석의 영역이라 하나를 정해 주지 않고 **후보와 근거**를 냅니다. 두 가지를 따로 구합니다.

- **억부용신**(:func:`get_balance_yongsin`) — 일간의 강약(:func:`~pysaju.get_day_master_strength`)에서 유도합니다.
  신강이면 일간의 힘을 빼는 식상·재성·관성, 신약이면 일간을 돕는 인성·비겁이 후보입니다. 상생(목→화→토→금→수)에서 일간
  오행 번호를 ``d`` 라 하면 ``(d+1) 식상 · (d+2) 재성 · (d+3) 관성 · (d+4) 인성 · d 비겁`` 입니다.
- **조후용신**(:func:`get_climate_yongsin`) — 「궁통보감」 의 일간·월별 표(:data:`pysaju.constants.CLIMATE_YONGSIN`)에서
  찾습니다. 월은 월지로 봅니다.

두 후보가 다를 수 있고 그것이 정상입니다. 어느 쪽을 우선할지, 격국과 어떻게 어울리는지는 풀이하지 않습니다 —
docs/four-pillars.md 의 "용신" 절.
"""

from __future__ import annotations

from typing import Final

from pysaju._validation import require_strength_method
from pysaju.constants import (
    CLIMATE_SEASON_LEAD_CELLS,
    CLIMATE_YONGSIN,
    FIVE_ELEMENTS,
    HEAVENLY_STEMS,
    HEAVENLY_STEMS_HANJA,
    STEM_ELEMENT_INDEX,
)
from pysaju.elements import get_heavenly_stem_element
from pysaju.features.strength import get_day_master_strength
from pysaju.models import BalanceYongsin, ClimateYongsin, FourPillars, ThreePillars, Yongsin, require_pillars
from pysaju.options import FiveElement, StrengthMethod, YongsinGroup

#: 일간 오행에서 오행 번호를 더하는 거리 — 상생 순서로 식상은 한 칸 뒤, 재성은 두 칸, 관성은 세 칸, 인성은 네 칸
#: (곧 한 칸 앞)
_GROUP_DISTANCE: Final[dict[YongsinGroup, int]] = {"식상": 1, "재성": 2, "관성": 3, "인성": 4, "비겁": 0}
_STRONG_GROUPS: Final[tuple[YongsinGroup, ...]] = ("식상", "재성", "관성")
_WEAK_GROUPS: Final[tuple[YongsinGroup, ...]] = ("인성", "비겁")


def _require(pillars: object) -> FourPillars:
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return pillars


def get_balance_yongsin(pillars: FourPillars, *, method: StrengthMethod = "gains") -> BalanceYongsin:
    """억부용신 후보 — 일간이 신강이면 식상·재성·관성, 신약이면 인성·비겁과 그 오행.

    ``method`` 는 강약을 가르는 방법(:func:`~pysaju.get_day_master_strength` 의 ``method``)입니다.
    """
    four = _require(pillars)
    strength = get_day_master_strength(four, method=require_strength_method(method))
    day_element = STEM_ELEMENT_INDEX[four.day.stem_index]
    groups = _STRONG_GROUPS if strength.level == "신강" else _WEAK_GROUPS
    return BalanceYongsin(
        level=strength.level,
        groups=groups,
        elements=tuple(FIVE_ELEMENTS[(day_element + _GROUP_DISTANCE[g]) % 5] for g in groups),
        method=strength.method,
    )


def get_climate_yongsin(pillars: FourPillars | ThreePillars) -> ClimateYongsin:
    """조후용신 후보 — 「궁통보감」 의 일간·월지 칸이 용신으로 든 천간(보조·조건부 제외)과 오행, 원국에 드러난 것.

    생시를 모르는 세 기둥(:class:`~pysaju.models.ThreePillars`)도 받습니다. 후보는 일간·월지로 정하므로 같고,
    ``revealed`` 는 알려진 세 천간에서만 찾습니다.
    """
    four = require_pillars(pillars)
    row = CLIMATE_YONGSIN[four.day.stem_index]
    stems = tuple(HEAVENLY_STEMS[HEAVENLY_STEMS_HANJA.index(ch)] for ch in row[(four.month.branch_index - 2) % 12])
    surface = {p.heavenly_stem for p in four.pillars}
    elements: list[FiveElement] = []
    for stem in stems:
        element = get_heavenly_stem_element(stem)
        if element not in elements:
            elements.append(element)
    return ClimateYongsin(
        stems=stems,
        elements=tuple(elements),
        revealed=tuple(stem for stem in stems if stem in surface),
        from_season_lead=(four.day.stem_index, four.month.branch_index) in CLIMATE_SEASON_LEAD_CELLS,
    )


def get_yongsin(pillars: FourPillars, *, method: StrengthMethod = "gains") -> Yongsin:
    """억부용신과 조후용신 후보를 함께 — ``method`` 는 억부용신의 강약을 가르는 방법입니다."""
    four = _require(pillars)
    return Yongsin(balance=get_balance_yongsin(four, method=method), climate=get_climate_yongsin(four))
