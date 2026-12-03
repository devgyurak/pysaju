"""오행 분포·통근·투출·일간의 강약."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju._validation import require_int
from pysaju.constants import FIVE_ELEMENTS
from pysaju.exceptions import InvalidInputError
from pysaju.options import DayMasterLevel, FiveElement, HeavenlyStem, HiddenSlot, StrengthMethod


@dataclass(frozen=True, slots=True)
class ElementCounts:
    """오행마다 센 글자 수 — 목(``wood``)·화(``fire``)·토(``earth``)·금(``metal``)·수(``water``).

    무엇을 한 글자로 셌는지는 :func:`~pysaju.get_element_counts` 의 ``basis`` 에 따릅니다.
    """

    wood: int
    fire: int
    earth: int
    metal: int
    water: int

    def __post_init__(self) -> None:
        for name in ("wood", "fire", "earth", "metal", "water"):
            require_int(getattr(self, name), name)

    def get(self, element: FiveElement) -> int:
        """오행 ``element``(``"목"``·``"화"``·``"토"``·``"금"``·``"수"``)의 글자 수."""
        if element not in FIVE_ELEMENTS:
            msg = f"element: 지원하는 값은 {FIVE_ELEMENTS!r} 입니다 (받은 값 {element!r})"
            raise InvalidInputError(msg)
        return (self.wood, self.fire, self.earth, self.metal, self.water)[FIVE_ELEMENTS.index(element)]

    @property
    def total(self) -> int:
        """센 글자 수의 합."""
        return self.wood + self.fire + self.earth + self.metal + self.water


@dataclass(frozen=True, slots=True)
class Root:
    """천간 하나의 통근(通根) — 그 천간과 같은 오행의 천간이 어느 지지의 지장간에 있는지.

    - ``stem_position`` — 뿌리를 찾는 천간이 놓인 기둥(``"year"``·``"month"``·``"day"``·``"hour"``)
    - ``branch_position`` — 뿌리가 있는 지지가 놓인 기둥
    - ``slot`` — 지장간의 어느 자리인지(``"main"`` 정기·``"middle"`` 중기·``"initial"`` 여기)
    - ``hidden_stem`` — 그 자리의 천간
    """

    stem_position: str
    branch_position: str
    slot: HiddenSlot
    hidden_stem: HeavenlyStem


@dataclass(frozen=True, slots=True)
class Reveal:
    """지장간 하나의 투출(透出) — 지지에 숨은 천간과 같은 천간이 천간에 드러난 것.

    - ``branch_position`` — 지장간이 숨은 지지의 기둥
    - ``slot`` — 지장간의 자리(``"main"``·``"middle"``·``"initial"``)
    - ``stem`` — 그 천간
    - ``stem_positions`` — 같은 천간이 놓인 기둥들을 연→시 순서로. 비어 있지 않습니다
    """

    branch_position: str
    slot: HiddenSlot
    stem: HeavenlyStem
    stem_positions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DayMasterStrength:
    """일간의 강약.

    일간을 돕는 오행은 일간과 같은 오행(비겁)과 일간을 생하는 오행(인성)입니다. 지지는 오행으로 셉니다.

    - ``day_master`` — 일간
    - ``in_season`` — 득령(得令): 월지가 일간을 돕는지
    - ``on_day_branch`` — 득지(得地): 일지가 일간을 돕는지
    - ``with_support`` — 득세(得勢): 일간·월지·일지를 뺀 다섯 글자 가운데 일간을 돕는 글자가 셋 이상인지
    - ``supporters`` — 일간을 뺀 일곱 글자 가운데 일간을 돕는 글자를 ``(기둥, "stem" | "branch")`` 로, 연→시
      순서에 각 기둥은 천간 다음 지지 순서로
    - ``level`` — ``"신강"`` 또는 ``"신약"``
    - ``method`` — 가른 방법(``"gains"``·``"majority"``)
    """

    day_master: HeavenlyStem
    in_season: bool
    on_day_branch: bool
    with_support: bool
    supporters: tuple[tuple[str, str], ...]
    level: DayMasterLevel
    method: StrengthMethod

    @property
    def gains(self) -> int:
        """얻은 것의 수 — 득령·득지·득세 가운데 몇 가지(0~3)."""
        return int(self.in_season) + int(self.on_day_branch) + int(self.with_support)

    @property
    def support_count(self) -> int:
        """일간을 뺀 일곱 글자 가운데 일간을 돕는 글자 수."""
        return len(self.supporters)
