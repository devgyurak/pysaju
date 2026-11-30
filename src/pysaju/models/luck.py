"""대운(大運)."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.models.pillar import Pillar


@dataclass(frozen=True, slots=True)
class LuckPillar:
    """대운 한 칸 — 시작 나이와 간지."""

    age: int
    pillar: Pillar

    @property
    def korean(self) -> str:
        """간지 한글 표기(예: ``"갑자"``)."""
        return self.pillar.korean


@dataclass(frozen=True, slots=True)
class LuckPillarInfo:
    """대운 전체.

    - ``forward`` — 순행이면 참, 역행이면 거짓.
    - ``start_age`` — 대운수(첫 대운이 시작하는 나이, 반올림).
    - ``start_years``·``start_months``·``start_days`` — 반올림 전의 시작 시점을 3일=1년,
      1일=4개월, 1개월=30일로 환산한 연·월·일.
    """

    forward: bool
    start_age: int
    start_years: int
    start_months: int
    start_days: int
    pillars: tuple[LuckPillar, ...] = ()
