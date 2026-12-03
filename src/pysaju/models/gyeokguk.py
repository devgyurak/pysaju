"""격국(格局)."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.constants import GYEOKGUK, GYEOKGUK_HANJA
from pysaju.options import GyeokgukName, GyeokgukReason, HeavenlyStem, HiddenSlot, TenGod


@dataclass(frozen=True, slots=True)
class GyeokgukCandidate:
    """월령 지장간 가운데 천간에 드러난 것 하나와 그것이 가리키는 격국 이름 — 구조적 탐색의 결과입니다.

    - ``name`` — 그 천간의 십신으로 부르는 격국 이름. 비견·겁재는 진·술·축·미월에서만 후보가 되고 ``"월겁격"`` 입니다
    - ``ten_god``·``stem``·``slot`` — 십신, 지장간의 천간과 자리(``"main"``·``"middle"``·``"initial"``)
    - ``revealed_positions`` — 그 천간이 드러난 기둥을 연→시 순서로(일간 자리는 뺍니다). 비어 있지 않습니다

    후보가 여럿이라고 겸격이 성립했다는 뜻은 아닙니다 — 성패와 겸용 여부는 판정하지 않습니다.
    """

    name: GyeokgukName
    ten_god: TenGod
    stem: HeavenlyStem
    slot: HiddenSlot
    revealed_positions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Gyeokguk:
    """월령으로 정한 격국 하나.

    - ``name`` — 격국 이름(``"건록격"``·``"양인격"``·``"월겁격"``·``"식신격"`` … ``"정인격"``)
    - ``reason`` — 무엇으로 정했는지: ``"prosperity"``(월지가 일간의 건록 자리)·``"blade"``(양간의 양인 자리)·
      ``"revealed"``(월령 지장간이 천간에 드러남)·``"main"``(월령 정기)
    - ``ten_god`` — 격의 바탕이 된 지장간의 십신(일간 기준). 건록격·양인격은 지장간이 아니라 월지의 자리로 정하므로
      ``None`` 이고, 월겁격은 비견 또는 겁재입니다
    - ``stem``·``slot`` — 격의 바탕이 된 월령 지장간의 천간과 자리(``"main"``·``"middle"``·``"initial"``).
      건록격·양인격은 ``None``
    - ``revealed_positions`` — 그 천간이 드러난 기둥(``"year"``·``"month"``·``"hour"``)을 연→시 순서로.
      ``reason`` 이 ``"revealed"`` 일 때만 비어 있지 않습니다
    - ``candidates`` — 월령 지장간 가운데 천간에 드러난 것을 모두, 정기 → 중기 → 여기 순서로
      (:class:`GyeokgukCandidate`). ``name`` 은 이 가운데 **대표 하나**(먼저 드러난 것)이고, 그 순서는 구현 정책입니다.
      ``source="main"`` 이어도 채워지며, 건록격·양인격은 월지의 자리로 정해 투출을 보지 않으므로 비어 있습니다
    """

    name: GyeokgukName
    reason: GyeokgukReason
    ten_god: TenGod | None
    stem: HeavenlyStem | None
    slot: HiddenSlot | None
    revealed_positions: tuple[str, ...]
    candidates: tuple[GyeokgukCandidate, ...] = ()

    @property
    def hanja(self) -> str:
        """격국 이름의 한자(建祿格 … 正印格)."""
        return GYEOKGUK_HANJA[GYEOKGUK.index(self.name)]
