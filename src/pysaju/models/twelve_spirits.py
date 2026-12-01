"""12신살(十二神煞)."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju._validation import require_twelve_spirit
from pysaju.options import PILLAR_POSITIONS, TwelveSpirit


@dataclass(frozen=True, slots=True)
class TwelveSpiritChart:
    """네 기둥 지지의 12신살 — 기준 지지(연지 또는 일지)의 삼합에서 연지·월지·일지·시지를 본 이름.

    기준 기둥 자신의 칸도 비우지 않습니다. 자기 삼합의 글자라 늘 지살·장성·화개 가운데 하나입니다.
    """

    year: TwelveSpirit
    month: TwelveSpirit
    day: TwelveSpirit
    hour: TwelveSpirit

    def positions(self, spirit: TwelveSpirit) -> tuple[str, ...]:
        """``spirit`` 이 놓인 기둥의 이름(``"year"``·``"month"``·``"day"``·``"hour"``)을 연→시 순서로.

        없으면 빈 튜플입니다. 12신살 이름(:data:`pysaju.TWELVE_SPIRITS`)이 아니면
        :class:`~pysaju.exceptions.InvalidInputError`, 문자열이 아니면 ``TypeError`` — 철자가 틀린 이름이 조용히
        "없음" 으로 읽히지 않게 합니다.
        """
        wanted = require_twelve_spirit(spirit)
        spirits = (self.year, self.month, self.day, self.hour)
        return tuple(name for name, value in zip(PILLAR_POSITIONS, spirits, strict=True) if value == wanted)
