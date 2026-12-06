"""신살(神煞) — 괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여.

12신살(:mod:`pysaju.features.twelve_spirits`)이 지지마다 이름 하나를 붙이는 것과 달리, 여기서는 기준 기둥 하나에서
신살이 **성립하는지**와 놓인 기둥을 냅니다. 해석·길흉은 다루지 않습니다.

| 신살 | 기준 | 보는 곳 |
| --- | --- | --- |
| 괴강 | 일주 | 일주가 경진·임진·무술·경술이면 성립. 같은 네 간지인 다른 기둥도 자리로 냅니다(괴강의 겹침) |
| 천을귀인 | 일간(``base="year"`` 면 연간) | 네 지지(연간 기준이면 월·일·시 지지) |
| 양인 | 일간(``base="year"`` 면 연간) | 네 지지 — 건록 앞 한 칸(연간 기준이면 월·일·시 지지) |
| 월덕 | 월지 | 네 천간 — 월지 삼합 오행의 양간 |
| 문창 | 일간(``base="year"`` 면 연간) | 네 지지(연간 기준이면 월·일·시 지지) |
| 천덕 | 월지 | 천간인 달은 네 천간, 팔괘(坤·乾·艮·巽)인 달은 네 지지 |
| 월덕합 | 월지 | 네 천간 — 월덕과 천간합하는 천간 |
| 천덕합 | 월지 | 네 천간 — 천덕이 천간인 달만, 그 천간과 천간합하는 천간 |
| 금여 | 일간(``base="year"`` 면 연간) | 네 지지 — 건록 앞 두 칸(연간 기준이면 월·일·시 지지) |

일간 기준은 기준 기둥 자신도 셉니다 — 일지가 일간의 귀인·양인·문창이거나(일귀·일인) 월간이 월덕이면 그 기둥이 자리에
듭니다. 연간 기준은 연지를 세지 않습니다 — 「삼명통회」 의 연간 기준 대목(「丑未生人月日時得甲戊庚」·「凡生月日時遇天乙
貴人」, 論金轝 「甲子人 … 生日生時遇之」)이 모두 월·일·시만 보기 때문입니다.
대운·세운 같은 운의 기둥은 ``extra`` 로 넘기면 "보는 곳" 에만 더해집니다 — 기준(일주·일간·월지)은 언제나 원국입니다.
표는 :mod:`pysaju.constants` 에 있고, 근거 문헌과 이문은 docs/four-pillars.md 의 "신살" 절에 있습니다.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Final

from pysaju._validation import (
    require_blade_rule,
    require_labeled_items,
    require_literary_xin,
    require_noble_geng,
    require_spirit_base,
)
from pysaju.constants import (
    GENG_NOBLE_HORSE_TIGER_BRANCH_INDEX,
    HEAVENLY_VIRTUE_BRANCH_INDEX,
    HEAVENLY_VIRTUE_STEM_INDEX,
    KUIGANG_DAY_PILLARS,
    SPIRITS,
    STEM_LITERARY_BRANCH_INDEX,
    STEM_NOBLE_BRANCH_INDEX,
    STEM_PROSPERITY_BRANCH_INDEX,
    THREE_COMBINATIONS,
    XIN_LITERARY_RAT_BRANCH_INDEX,
)
from pysaju.models import FourPillars, Pillar, Spirit, ThreePillars, labeled_pillars, require_pillar, require_pillars
from pysaju.options import (
    BLADE_YANG,
    LITERARY_XIN_DOG,
    LITERARY_XIN_RAT,
    NOBLE_GENG_HORSE_TIGER,
    NOBLE_GENG_OX_GOAT,
    PILLAR_POSITIONS,
    SPIRIT_BASE_DAY,
    BladeRule,
    LiteraryXin,
    NobleGeng,
    SpiritBase,
    SpiritName,
)

#: 경(庚)·신(辛)의 천간 번호
_GENG: Final = 6
_XIN: Final = 7
#: 천간합의 짝은 다섯 칸 떨어져 있습니다(갑기·을경·병신·정임·무계).
_STEM_COMBINATION_STEP: Final = 5
#: 금여는 건록 앞 두 칸(「金轝常居祿前二辰」)입니다.
_GOLDEN_CARRIAGE_STEP: Final = 2
#: 지지마다 그 지지가 속한 삼합의 오행 번호 — 월덕은 월지 삼합 오행의 양간(목 갑, 화 병, 금 경, 수 임)입니다.
_TRIAD_ELEMENT_OF: Final = tuple(
    next(element for birth, cardinal, tomb, element in THREE_COMBINATIONS if branch in (birth, cardinal, tomb))
    for branch in range(12)
)


#: 신살을 찾을 자리 — ``(위치 이름, 기둥)``. 원국의 기둥 다음에 ``extra`` 의 기둥이 넣은 순서대로 옵니다.
_Slots = tuple[tuple[str, Pillar], ...]


def _positions(slots: _Slots, hit: Callable[[Pillar], bool]) -> tuple[str, ...]:
    return tuple(name for name, pillar in slots if hit(pillar))


def _kuigang(day: Pillar, slots: _Slots) -> tuple[str, ...]:
    def is_kuigang(p: Pillar) -> bool:
        return (p.stem_index, p.branch_index) in KUIGANG_DAY_PILLARS

    # 괴강은 일주의 격입니다 — 일주가 괴강일 때만 성립하고, 다른 기둥의 괴강 간지는 그때의 겹침으로만 셉니다.
    # 운의 기둥도 같습니다: 운이 괴강 간지여도 일주가 괴강이 아니면 괴강이 아닙니다.
    return _positions(slots, is_kuigang) if is_kuigang(day) else ()


def _noble(stem: int, slots: _Slots, noble_geng: NobleGeng) -> tuple[str, ...]:
    branches = (
        GENG_NOBLE_HORSE_TIGER_BRANCH_INDEX
        if stem == _GENG and noble_geng == NOBLE_GENG_HORSE_TIGER
        else STEM_NOBLE_BRANCH_INDEX[stem]
    )
    return _positions(slots, lambda p: p.branch_index in branches)


def _blade(stem: int, slots: _Slots, blade: BladeRule) -> tuple[str, ...]:
    if blade == BLADE_YANG and stem % 2:
        return ()
    branch = (STEM_PROSPERITY_BRANCH_INDEX[stem] + 1) % 12
    return _positions(slots, lambda p: p.branch_index == branch)


def _month_virtue(month: Pillar, slots: _Slots) -> tuple[str, ...]:
    # 오행 번호 × 2 가 그 오행의 양간 번호입니다(목 0 → 갑 0, 화 1 → 병 2, 금 3 → 경 6, 수 4 → 임 8).
    stem = _TRIAD_ELEMENT_OF[month.branch_index] * 2
    return _positions(slots, lambda p: p.stem_index == stem)


def _month_virtue_combination(month: Pillar, slots: _Slots) -> tuple[str, ...]:
    # 월덕(목 갑·화 병·금 경·수 임)과 천간합하는 천간 — 「月徳合如正月丙與辛合二月甲與己合三月壬與丁合四月庚與乙合」.
    stem = (_TRIAD_ELEMENT_OF[month.branch_index] * 2 + _STEM_COMBINATION_STEP) % 10
    return _positions(slots, lambda p: p.stem_index == stem)


def _heavenly_virtue(month: Pillar, slots: _Slots) -> tuple[str, ...]:
    stem = HEAVENLY_VIRTUE_STEM_INDEX[month.branch_index]
    if stem is not None:
        return _positions(slots, lambda p: p.stem_index == stem)
    branch = HEAVENLY_VIRTUE_BRANCH_INDEX[month.branch_index]
    return _positions(slots, lambda p: p.branch_index == branch)


def _heavenly_virtue_combination(month: Pillar, slots: _Slots) -> tuple[str, ...]:
    # 천덕이 천간인 달만 — 「三曆會同有天德合日正壬三丁四丙六己七戊九辛十庚十二乙」(「오행정기」). 팔괘인
    # 달(2·5·8·11월)은 그 목록에 없고 「삼명통회」 권3 만 「二月坤與巽合」 을 적어 문헌이 갈리므로 내지 않습니다.
    stem = HEAVENLY_VIRTUE_STEM_INDEX[month.branch_index]
    if stem is None:
        return ()
    combined = (stem + _STEM_COMBINATION_STEP) % 10
    return _positions(slots, lambda p: p.stem_index == combined)


def _golden_carriage(stem: int, slots: _Slots) -> tuple[str, ...]:
    branch = (STEM_PROSPERITY_BRANCH_INDEX[stem] + _GOLDEN_CARRIAGE_STEP) % 12
    return _positions(slots, lambda p: p.branch_index == branch)


def _literary(stem: int, slots: _Slots, literary_xin: LiteraryXin) -> tuple[str, ...]:
    branch = (
        XIN_LITERARY_RAT_BRANCH_INDEX
        if stem == _XIN and literary_xin == LITERARY_XIN_RAT
        else STEM_LITERARY_BRANCH_INDEX[stem]
    )
    return _positions(slots, lambda p: p.branch_index == branch)


def find_spirits(
    pillars: FourPillars | ThreePillars,
    *,
    extra: Mapping[str, Pillar] | None = None,
    base: SpiritBase = SPIRIT_BASE_DAY,
    noble_geng: NobleGeng = NOBLE_GENG_OX_GOAT,
    blade: BladeRule = BLADE_YANG,
    literary_xin: LiteraryXin = LITERARY_XIN_DOG,
) -> tuple[Spirit, ...]:
    """네 기둥에서 성립한 신살을 :data:`pysaju.SPIRITS` 순서(괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여)로.

    성립하지 않은 신살은 넣지 않습니다. :class:`~pysaju.models.SajuResult` 도 :class:`~pysaju.models.FourPillars`
    이므로 그대로 넘길 수 있습니다. 생시를 모르는 세 기둥(:class:`~pysaju.models.ThreePillars`)이면 연·월·일 기둥만
    봅니다 — 시주에 놓였을 신살은 나오지 않습니다.

    - ``extra`` — 함께 볼 운의 기둥들(:func:`~pysaju.find_relations` 의 ``extra`` 와 같은 모양). 키는 위치 이름(예:
      ``"luck"``·``"year_luck"``)이고 값은 :class:`~pysaju.models.Pillar` 입니다. 기준(일주·일간·월지)은 원국에서만
      정하고, ``extra`` 의 기둥은 신살이 **놓이는 자리**로만 더해집니다 — 대운 천간이 월덕이면 그 키가 월덕의 자리에
      들고, 일주가 괴강일 때 괴강 간지인 운은 괴강의 겹침으로 듭니다. ``positions`` 에는 원국 기둥 다음에 ``extra`` 를
      넣은 순서대로 놓입니다. 원국만으로 성립하지 않던 신살도 운의 자리에서 새로 성립할 수 있습니다(괴강 제외).
    - ``base`` — 천을귀인·양인·문창·금여를 셀 천간. ``"day"``(일간, 기본)·``"year"``(연간 — 「삼명통회」 의
      「甲午人見辛丑時」·「六甲生人逢乙卯丁卯為眞羊刃」 처럼 태어난 해의 천간으로 보는 관법). 괴강(일주)·월덕·천덕·
      월덕합·천덕합(월지)은 그대로입니다. 연간 기준이면 연지는 세지 않고 월·일·시 지지(와 ``extra``)만 봅니다 — 문헌의
      연간 기준 대목이 모두 월·일·시만 듭니다(論金轝 「如甲子人 … 生日生時遇之」 도 같음).
    - ``noble_geng`` — 기준 천간이 경일 때의 천을귀인 자리. ``"ox_goat"``(축·미, 기본)·``"horse_tiger"``(인·오).
    - ``blade`` — 양인을 낼 천간. ``"yang"``(양간만, 기본)·``"all"``(음간도 건록 앞 한 칸).
    - ``literary_xin`` — 기준 천간이 신일 때의 문창 자리. ``"dog"``(술, 기본)·``"rat"``(자, 문헌 근거를 찾지 못한 통설).
    """
    chart = require_pillars(pillars)
    added = (
        ()
        if extra is None
        else tuple(
            (key, require_pillar(value, f"extra[{key!r}]"))
            for key, value in require_labeled_items(extra, PILLAR_POSITIONS, "extra")
        )
    )
    stem_base = require_spirit_base(base)
    geng = require_noble_geng(noble_geng)
    blade_rule = require_blade_rule(blade)
    xin = require_literary_xin(literary_xin)
    slots = (*labeled_pillars(chart), *added)
    by_day = stem_base == SPIRIT_BASE_DAY
    stem = (chart.day if by_day else chart.year).stem_index
    # 연간 기준은 연지 자신을 세지 않습니다(문헌의 연간 기준 대목이 월·일·시만 봄).
    # 일간 기준은 일지도 셉니다(일귀·일인).
    stem_slots = slots if by_day else tuple((name, pillar) for name, pillar in slots if name != "year")
    found: dict[SpiritName, tuple[str, ...]] = {
        "괴강": _kuigang(chart.day, slots),
        "천을귀인": _noble(stem, stem_slots, geng),
        "양인": _blade(stem, stem_slots, blade_rule),
        "월덕": _month_virtue(chart.month, slots),
        "문창": _literary(stem, stem_slots, xin),
        "천덕": _heavenly_virtue(chart.month, slots),
        "월덕합": _month_virtue_combination(chart.month, slots),
        "천덕합": _heavenly_virtue_combination(chart.month, slots),
        "금여": _golden_carriage(stem, stem_slots),
    }
    return tuple(Spirit(name, found[name]) for name in SPIRITS if found[name])
