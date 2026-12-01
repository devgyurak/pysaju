"""신살(神煞) — 괴강·천을귀인·양인·월덕·문창.

12신살(:mod:`pysaju.features.twelve_spirits`)이 지지마다 이름 하나를 붙이는 것과 달리, 여기서는 기준 기둥 하나에서
신살이 **성립하는지**와 놓인 기둥을 냅니다. 해석·길흉은 다루지 않습니다.

| 신살 | 기준 | 보는 곳 |
| --- | --- | --- |
| 괴강 | 일주 | 일주가 경진·임진·무술·경술이면 성립. 같은 네 간지인 다른 기둥도 자리로 냅니다(괴강의 겹침) |
| 천을귀인 | 일간 | 네 지지 |
| 양인 | 일간 | 네 지지 — 건록 앞 한 칸 |
| 월덕 | 월지 | 네 천간 — 월지 삼합 오행의 양간 |
| 문창 | 일간 | 네 지지 |

기준 기둥 자신도 셉니다 — 일지가 일간의 귀인·양인·문창이거나(일귀·일인) 월간이 월덕이면 그 기둥이 자리에 듭니다.
표는 :mod:`pysaju.constants` 에 있고, 근거 문헌과 이문은 docs/four-pillars.md 의 "신살" 절에 있습니다.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Final

from pysaju._validation import require_blade_rule, require_literary_xin, require_noble_geng
from pysaju.constants import (
    GENG_NOBLE_HORSE_TIGER_BRANCH_INDEX,
    KUIGANG_DAY_PILLARS,
    SPIRITS,
    STEM_LITERARY_BRANCH_INDEX,
    STEM_NOBLE_BRANCH_INDEX,
    STEM_PROSPERITY_BRANCH_INDEX,
    THREE_COMBINATIONS,
    XIN_LITERARY_RAT_BRANCH_INDEX,
)
from pysaju.models import FourPillars, Pillar, Spirit
from pysaju.options import (
    BLADE_YANG,
    LITERARY_XIN_DOG,
    LITERARY_XIN_RAT,
    NOBLE_GENG_HORSE_TIGER,
    NOBLE_GENG_OX_GOAT,
    PILLAR_POSITIONS,
    BladeRule,
    LiteraryXin,
    NobleGeng,
    SpiritName,
)

#: 경(庚)·신(辛)의 천간 번호
_GENG: Final = 6
_XIN: Final = 7
#: 지지마다 그 지지가 속한 삼합의 오행 번호 — 월덕은 월지 삼합 오행의 양간(목 갑, 화 병, 금 경, 수 임)입니다.
_TRIAD_ELEMENT_OF: Final = tuple(
    next(element for birth, cardinal, tomb, element in THREE_COMBINATIONS if branch in (birth, cardinal, tomb))
    for branch in range(12)
)


def _positions(pillars: FourPillars, hit: Callable[[Pillar], bool]) -> tuple[str, ...]:
    return tuple(name for name, pillar in zip(PILLAR_POSITIONS, pillars.pillars, strict=True) if hit(pillar))


def _kuigang(pillars: FourPillars) -> tuple[str, ...]:
    def is_kuigang(p: Pillar) -> bool:
        return (p.stem_index, p.branch_index) in KUIGANG_DAY_PILLARS

    # 괴강은 일주의 격입니다 — 일주가 괴강일 때만 성립하고, 다른 기둥의 괴강 간지는 그때의 겹침으로만 셉니다.
    return _positions(pillars, is_kuigang) if is_kuigang(pillars.day) else ()


def _noble(pillars: FourPillars, noble_geng: NobleGeng) -> tuple[str, ...]:
    stem = pillars.day.stem_index
    branches = (
        GENG_NOBLE_HORSE_TIGER_BRANCH_INDEX
        if stem == _GENG and noble_geng == NOBLE_GENG_HORSE_TIGER
        else STEM_NOBLE_BRANCH_INDEX[stem]
    )
    return _positions(pillars, lambda p: p.branch_index in branches)


def _blade(pillars: FourPillars, blade: BladeRule) -> tuple[str, ...]:
    stem = pillars.day.stem_index
    if blade == BLADE_YANG and stem % 2:
        return ()
    branch = (STEM_PROSPERITY_BRANCH_INDEX[stem] + 1) % 12
    return _positions(pillars, lambda p: p.branch_index == branch)


def _month_virtue(pillars: FourPillars) -> tuple[str, ...]:
    # 오행 번호 × 2 가 그 오행의 양간 번호입니다(목 0 → 갑 0, 화 1 → 병 2, 금 3 → 경 6, 수 4 → 임 8).
    stem = _TRIAD_ELEMENT_OF[pillars.month.branch_index] * 2
    return _positions(pillars, lambda p: p.stem_index == stem)


def _literary(pillars: FourPillars, literary_xin: LiteraryXin) -> tuple[str, ...]:
    stem = pillars.day.stem_index
    branch = (
        XIN_LITERARY_RAT_BRANCH_INDEX
        if stem == _XIN and literary_xin == LITERARY_XIN_RAT
        else STEM_LITERARY_BRANCH_INDEX[stem]
    )
    return _positions(pillars, lambda p: p.branch_index == branch)


def find_spirits(
    pillars: FourPillars,
    *,
    noble_geng: NobleGeng = NOBLE_GENG_OX_GOAT,
    blade: BladeRule = BLADE_YANG,
    literary_xin: LiteraryXin = LITERARY_XIN_DOG,
) -> tuple[Spirit, ...]:
    """네 기둥에서 성립한 신살을 :data:`pysaju.SPIRITS` 순서(괴강·천을귀인·양인·월덕·문창)로.

    성립하지 않은 신살은 넣지 않습니다. :class:`~pysaju.models.SajuResult` 도 :class:`~pysaju.models.FourPillars`
    이므로 그대로 넘길 수 있습니다.

    - ``noble_geng`` — 경 일간의 천을귀인 자리. ``"ox_goat"``(축·미, 기본)·``"horse_tiger"``(인·오).
    - ``blade`` — 양인을 낼 천간. ``"yang"``(양간만, 기본)·``"all"``(음간도 건록 앞 한 칸).
    - ``literary_xin`` — 신 일간의 문창 자리. ``"dog"``(술, 기본)·``"rat"``(자, 문헌 근거를 찾지 못한 통설).
    """
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    geng = require_noble_geng(noble_geng)
    blade_rule = require_blade_rule(blade)
    xin = require_literary_xin(literary_xin)
    found: dict[SpiritName, tuple[str, ...]] = {
        "괴강": _kuigang(pillars),
        "천을귀인": _noble(pillars, geng),
        "양인": _blade(pillars, blade_rule),
        "월덕": _month_virtue(pillars),
        "문창": _literary(pillars, xin),
    }
    return tuple(Spirit(name, found[name]) for name in SPIRITS if found[name])
