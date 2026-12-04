"""지장간(支藏干).

지지마다 숨은 천간을 여기(餘氣)·중기(中氣)·정기(正氣)로 나눠 돌려주고, 그 천간 각각의 십신을 일간
기준으로 셉니다. 구성은 :data:`pysaju.constants.BRANCH_HIDDEN_STEM_INDEX` 의 표 하나이고, 월률분야(여기·중기·
정기의 일수 배분)는 다루지 않습니다.
"""

from __future__ import annotations

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import BRANCH_HIDDEN_STEM_INDEX, EARTHLY_BRANCHES, HEAVENLY_STEMS
from pysaju.features.ten_gods import get_ten_god
from pysaju.models import (
    FourPillars,
    HiddenStemChart,
    HiddenStems,
    HiddenStemTenGodChart,
    HiddenStemTenGods,
    ThreePillarHiddenStemChart,
    ThreePillarHiddenStemTenGodChart,
    ThreePillars,
)
from pysaju.options import HeavenlyStem, HiddenSlot, TenGod

#: 지장간의 자리 이름을 정기부터 부르는 순서 — 지장간 표는 여기·중기·정기 순이지만 통근·투출·격국은 정기부터 봅니다.
_SLOTS_MAIN_FIRST: tuple[HiddenSlot, HiddenSlot, HiddenSlot] = ("main", "middle", "initial")


def hidden_stem_slots(branch_index: int) -> tuple[tuple[HiddenSlot, int], ...]:
    """지지 번호의 지장간을 정기 → 중기 → 여기 순으로 ``(자리, 천간 번호)`` 로. 없는 자리는 뺍니다."""
    initial, middle, main = BRANCH_HIDDEN_STEM_INDEX[branch_index]
    return tuple(
        (slot, stem) for slot, stem in zip(_SLOTS_MAIN_FIRST, (main, middle, initial), strict=True) if stem is not None
    )


def hidden_stem_names(branch_index: int) -> tuple[tuple[HiddenSlot, HeavenlyStem], ...]:
    """:func:`hidden_stem_slots` 의 천간을 번호 대신 이름으로."""
    return tuple((slot, HEAVENLY_STEMS[stem]) for slot, stem in hidden_stem_slots(branch_index))


def _stem(index: int | None) -> HeavenlyStem | None:
    return None if index is None else HEAVENLY_STEMS[index]


def get_hidden_stems(branch: str) -> HiddenStems:
    """지지 ``branch`` 의 지장간(여기·중기·정기). 없는 자리는 ``None`` 입니다."""
    initial, middle, main = BRANCH_HIDDEN_STEM_INDEX[EARTHLY_BRANCHES.index(require_earthly_branch(branch))]
    return HiddenStems(initial=_stem(initial), middle=_stem(middle), main=HEAVENLY_STEMS[main])


def get_hidden_stem_ten_gods(day_master: str, branch: str) -> HiddenStemTenGods:
    """일간 ``day_master`` 에서 본 지지 ``branch`` 의 지장간 각각의 십신. 천간이 없는 자리는 ``None`` 입니다."""
    day = require_heavenly_stem(day_master, "day_master")
    hidden = get_hidden_stems(branch)

    def god(stem: HeavenlyStem | None) -> TenGod | None:
        return None if stem is None else get_ten_god(day, stem)

    return HiddenStemTenGods(initial=god(hidden.initial), middle=god(hidden.middle), main=get_ten_god(day, hidden.main))


def _require_four_pillars(pillars: object) -> FourPillars:
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return pillars


def hidden_stem_chart(pillars: FourPillars) -> HiddenStemChart:
    """네 기둥 지지의 지장간 — :class:`~pysaju.models.SajuResult` 를 채우는 데 씁니다."""
    four = _require_four_pillars(pillars)
    return HiddenStemChart(*(get_hidden_stems(p.earthly_branch) for p in four.pillars))


def hidden_stem_ten_god_chart(pillars: FourPillars) -> HiddenStemTenGodChart:
    """네 기둥 지장간의 십신(일간 기준) — :class:`~pysaju.models.SajuResult` 를 채우는 데 씁니다."""
    four = _require_four_pillars(pillars)
    day = four.day.heavenly_stem
    return HiddenStemTenGodChart(*(get_hidden_stem_ten_gods(day, p.earthly_branch) for p in four.pillars))


def three_pillar_hidden_stem_chart(pillars: ThreePillars) -> ThreePillarHiddenStemChart:
    """세 기둥 지지의 지장간 — :class:`~pysaju.models.ThreePillarsResult` 를 채우는 데 씁니다."""
    return ThreePillarHiddenStemChart(*(get_hidden_stems(p.earthly_branch) for p in pillars.pillars))


def three_pillar_hidden_stem_ten_god_chart(pillars: ThreePillars) -> ThreePillarHiddenStemTenGodChart:
    """세 기둥 지장간의 십신(일간 기준) — :class:`~pysaju.models.ThreePillarsResult` 를 채우는 데 씁니다."""
    day = pillars.day.heavenly_stem
    return ThreePillarHiddenStemTenGodChart(*(get_hidden_stem_ten_gods(day, p.earthly_branch) for p in pillars.pillars))
