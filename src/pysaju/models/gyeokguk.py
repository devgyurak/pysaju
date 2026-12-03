"""격국(格局)."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.constants import GYEOKGUK, GYEOKGUK_HANJA
from pysaju.options import GyeokgukName, GyeokgukReason, HeavenlyStem, HiddenSlot, TenGod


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
    - ``revealed_positions`` — 그 천간이 드러난 기둥(``"year"``·``"month"``·``"day"``·``"hour"``)을 연→시 순서로.
      ``reason`` 이 ``"revealed"`` 일 때만 비어 있지 않습니다
    """

    name: GyeokgukName
    reason: GyeokgukReason
    ten_god: TenGod | None
    stem: HeavenlyStem | None
    slot: HiddenSlot | None
    revealed_positions: tuple[str, ...]

    @property
    def hanja(self) -> str:
        """격국 이름의 한자(建祿格 … 正印格)."""
        return GYEOKGUK_HANJA[GYEOKGUK.index(self.name)]
