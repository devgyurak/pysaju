"""오행 분포와 일간의 강약(신강·신약), 통근·투출.

- :func:`get_element_counts` — 오행마다 글자 수. 여덟 글자를 한 글자씩 세는 것이 기본이고
  지장간으로 풀어 셀 수도 있습니다.
- :func:`find_roots` — 천간이 같은 오행의 지장간에 뿌리를 둔 곳(통근).
- :func:`find_revealed_stems` — 지지에 숨은 천간이 같은 천간으로 드러난 곳(투출).
- :func:`get_day_master_strength` — 득령·득지·득세로 가른 일간의 강약.

일간을 돕는 오행은 일간과 같은 오행(비겁)과 일간을 생하는 오행(인성)이고, 나머지 셋(식상·재성·관성)은 일간의 힘을
빼는 쪽입니다. 지지는 지장간 본기의 오행으로 읽는데 지지 자신의 오행과 늘 같습니다. 월률분야(절입 뒤 며칠이냐에 따른
지장간의 힘)와 합·충으로 오행이 바뀌는 것은 다루지 않습니다. 득령·득지·득세의 정의는 현대 국내 문헌(이영은 2026,
김만태 2022 인용)과 같고, ``"gains"`` 의 「둘 이상」 은 삼심법과 분류 비율만 같으며, ``"majority"`` 의 「일곱 중 넷」 은
이 라이브러리가 정한 휴리스틱입니다. 오행 개수는 세력이 아니고 통근의 경중·합충은 반영하지 않습니다 —
docs/four-pillars.md 의 "오행 분포와 강약" 절.
"""

from __future__ import annotations

from typing import Final

from pysaju._validation import require_element_basis, require_strength_method
from pysaju.constants import BRANCH_ELEMENT_INDEX, BRANCH_HIDDEN_STEM_INDEX, HEAVENLY_STEMS, STEM_ELEMENT_INDEX
from pysaju.models import DayMasterStrength, ElementCounts, FourPillars, Reveal, Root
from pysaju.options import (
    ELEMENT_BASIS_HIDDEN_STEMS,
    PILLAR_POSITIONS,
    STRENGTH_MAJORITY,
    DayMasterLevel,
    ElementBasis,
    HiddenSlot,
    StrengthMethod,
)

#: 지장간의 자리 이름을 정기부터 부르는 순서 — 지장간 표는 여기·중기·정기 순이지만 통근·투출은 정기부터 냅니다.
_SLOTS: Final[tuple[HiddenSlot, HiddenSlot, HiddenSlot]] = ("main", "middle", "initial")
#: 득세로 보려면 다섯 글자 가운데 일간을 돕는 글자가 이만큼 있어야 합니다(과반).
_SUPPORT_MAJORITY_OF_FIVE: Final = 3
#: ``"majority"`` 방법에서 일곱 글자 가운데 신강이 되는 최소 글자 수(과반).
_SUPPORT_MAJORITY_OF_SEVEN: Final = 4
#: 득령·득지 말고 이만큼 얻으면 신강
_GAINS_FOR_STRONG: Final = 2


def _require(pillars: object) -> FourPillars:
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return pillars


def _hidden_in_order(branch_index: int) -> tuple[tuple[HiddenSlot, int], ...]:
    """지지의 지장간을 정기 → 중기 → 여기 순으로 ``(자리, 천간 번호)`` 로. 없는 자리는 뺍니다."""
    initial, middle, main = BRANCH_HIDDEN_STEM_INDEX[branch_index]
    return tuple((slot, stem) for slot, stem in zip(_SLOTS, (main, middle, initial), strict=True) if stem is not None)


def get_element_counts(pillars: FourPillars, *, basis: ElementBasis = "characters") -> ElementCounts:
    """네 기둥에서 오행마다 글자 수를 셉니다.

    ``basis`` 가 ``"characters"``(기본)이면 천간 넷과 지지 넷, 모두 여덟 글자를 한 글자씩 세고, ``"hidden_stems"`` 이면
    천간 넷과 네 지지의 지장간 천간 전부(지지마다 둘 또는 셋)를 한 글자씩 셉니다. 일간도 센 글자에 듭니다.
    """
    four = _require(pillars)
    use_hidden = require_element_basis(basis) == ELEMENT_BASIS_HIDDEN_STEMS
    elements = [STEM_ELEMENT_INDEX[p.stem_index] for p in four.pillars]
    if use_hidden:
        elements += [STEM_ELEMENT_INDEX[stem] for p in four.pillars for _, stem in _hidden_in_order(p.branch_index)]
    else:
        elements += [BRANCH_ELEMENT_INDEX[p.branch_index] for p in four.pillars]
    return ElementCounts(*(elements.count(i) for i in range(5)))


def find_roots(pillars: FourPillars) -> tuple[Root, ...]:
    """천간 넷의 통근(通根) — 같은 오행의 천간이 지장간에 있는 지지를 전부 찾습니다.

    천간 연→시 순서, 그 안에서 지지 연→시 순서, 그 안에서 정기·중기·여기 순서입니다. 음양은 보지 않고 오행만
    맞춥니다(목 천간은 갑이든 을이든 갑·을이 숨은 인·묘·진·미·해 어디에나 뿌리를 둡니다). 뿌리가 없는 천간은 결과에
    나오지 않습니다. 자기 기둥의 지지도 셉니다.
    """
    four = _require(pillars)
    return tuple(
        Root(stem_position, branch_position, slot, HEAVENLY_STEMS[hidden])
        for stem_position, stem_pillar in zip(PILLAR_POSITIONS, four.pillars, strict=True)
        for branch_position, branch_pillar in zip(PILLAR_POSITIONS, four.pillars, strict=True)
        for slot, hidden in _hidden_in_order(branch_pillar.branch_index)
        if STEM_ELEMENT_INDEX[hidden] == STEM_ELEMENT_INDEX[stem_pillar.stem_index]
    )


def find_revealed_stems(pillars: FourPillars) -> tuple[Reveal, ...]:
    """지장간의 투출(透出) — 지지에 숨은 천간과 같은 천간이 네 천간에 드러난 곳.

    지지 연→시 순서, 그 안에서 정기·중기·여기 순서입니다. 같은 천간이 천간에 없으면 나오지 않고, 일간 자리도 천간으로
    셉니다(구조적 탐색). 격국의 투출(:func:`pysaju.get_gyeokguk`)은 격이 될 수 없는 일간 자신을 뺍니다.
    """
    four = _require(pillars)
    stem_indices = [p.stem_index for p in four.pillars]
    reveals = (
        Reveal(
            branch_position,
            slot,
            HEAVENLY_STEMS[hidden],
            tuple(pos for pos, stem in zip(PILLAR_POSITIONS, stem_indices, strict=True) if stem == hidden),
        )
        for branch_position, branch_pillar in zip(PILLAR_POSITIONS, four.pillars, strict=True)
        for slot, hidden in _hidden_in_order(branch_pillar.branch_index)
    )
    return tuple(reveal for reveal in reveals if reveal.stem_positions)


def _supports(day_element: int, element: int) -> bool:
    """오행 ``element`` 가 일간 오행 ``day_element`` 를 돕는지 — 같은 오행(비겁) 또는 일간을 생하는 오행(인성)."""
    return element in (day_element, (day_element - 1) % 5)


def get_day_master_strength(pillars: FourPillars, *, method: StrengthMethod = "gains") -> DayMasterStrength:
    """일간 강약(신강·신약)을 가릅니다.

    ``method`` 가 ``"gains"``(기본)이면 득령(월지)·득지(일지)·득세(나머지 다섯 글자의 과반) 가운데 둘 이상을 얻으면
    신강입니다. ``"majority"`` 이면 일간을 뺀 일곱 글자 가운데 일간을 돕는 글자가 넷 이상일 때 신강입니다. 두 방법 다
    ``in_season``·``on_day_branch``·``with_support``·``supporters`` 는 같게 채워집니다.
    """
    four = _require(pillars)
    chosen = require_strength_method(method)
    day_element = STEM_ELEMENT_INDEX[four.day.stem_index]
    characters = [
        (position, part, STEM_ELEMENT_INDEX[p.stem_index] if part == "stem" else BRANCH_ELEMENT_INDEX[p.branch_index])
        for position, p in zip(PILLAR_POSITIONS, four.pillars, strict=True)
        for part in ("stem", "branch")
        if (position, part) != ("day", "stem")
    ]
    supporters = tuple((pos, part) for pos, part, element in characters if _supports(day_element, element))
    in_season = ("month", "branch") in supporters
    on_day_branch = ("day", "branch") in supporters
    others = [pair for pair in supporters if pair not in (("month", "branch"), ("day", "branch"))]
    with_support = len(others) >= _SUPPORT_MAJORITY_OF_FIVE
    strong = (
        len(supporters) >= _SUPPORT_MAJORITY_OF_SEVEN
        if chosen == STRENGTH_MAJORITY
        else int(in_season) + int(on_day_branch) + int(with_support) >= _GAINS_FOR_STRONG
    )
    level: DayMasterLevel = "신강" if strong else "신약"
    return DayMasterStrength(
        day_master=four.day.heavenly_stem,
        in_season=in_season,
        on_day_branch=on_day_branch,
        with_support=with_support,
        supporters=supporters,
        level=level,
        method=chosen,
    )
