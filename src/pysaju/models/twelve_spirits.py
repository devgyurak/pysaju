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
        :class:`~pysaju.exceptions.InvalidInputError`(문자열이 아닌 값도) — 철자가 틀린 이름이 조용히 "없음" 으로
        읽히지 않게 합니다.
        """
        return _positions(spirit, (self.year, self.month, self.day, self.hour))


@dataclass(frozen=True, slots=True)
class ThreePillarTwelveSpiritChart:
    """생시를 모를 때 세 기둥 지지의 12신살 — 기준 지지의 삼합에서 연지·월지·일지를 본 이름."""

    year: TwelveSpirit
    month: TwelveSpirit
    day: TwelveSpirit

    def positions(self, spirit: TwelveSpirit) -> tuple[str, ...]:
        """``spirit`` 이 놓인 기둥의 이름(``"year"``·``"month"``·``"day"``)을 연→일 순서로.

        없으면 빈 튜플이고, 12신살 이름이 아니면 :class:`~pysaju.exceptions.InvalidInputError` 입니다
        (:meth:`TwelveSpiritChart.positions` 와 같은 규칙).
        """
        return _positions(spirit, (self.year, self.month, self.day))


def _positions(spirit: object, spirits: tuple[TwelveSpirit, ...]) -> tuple[str, ...]:
    wanted = require_twelve_spirit(spirit)
    return tuple(name for name, value in zip(PILLAR_POSITIONS[: len(spirits)], spirits, strict=True) if value == wanted)
