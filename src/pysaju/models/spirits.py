"""신살(神煞) — 일주·일간·월지를 기준으로 성립을 보는 신살."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.constants import SPIRITS, SPIRITS_HANJA
from pysaju.options import SpiritName


@dataclass(frozen=True, slots=True)
class Spirit:
    """성립한 신살 하나.

    - ``name`` — 신살 이름(``"괴강"``·``"천을귀인"``·``"양인"``·``"월덕"``·``"문창"``·``"천덕"``·``"월덕합"``·
      ``"천덕합"``·``"금여"``)
    - ``positions`` — 그 신살이 놓인 기둥의 이름(``"year"``·``"month"``·``"day"``·``"hour"``)을 연→시 순서로, 이어서
      :func:`~pysaju.find_spirits` 의 ``extra`` 에 준 운 기둥의 키를 넣은 순서로. 성립한 신살만 만들므로 비어 있지
      않습니다. 천을귀인·양인·문창·금여는 지지, 월덕·월덕합·천덕합은 천간, 천덕은 달에 따라 천간 또는
      지지, 괴강은 간지가 놓인 기둥입니다.
    """

    name: SpiritName
    positions: tuple[str, ...]

    @property
    def hanja(self) -> str:
        """신살 이름의 한자(魁罡·天乙貴人·羊刃·月德·文昌·天德·月德合·天德合·金輿)."""
        return SPIRITS_HANJA[SPIRITS.index(self.name)]
