"""지장간(支藏干)과 그 십신."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.options import HeavenlyStem, TenGod


@dataclass(frozen=True, slots=True)
class HiddenStems:
    """지지 하나에 숨은 천간 — 여기(餘氣)·중기(中氣)·정기(正氣).

    정기는 언제나 있고, 여기·중기는 없으면 ``None`` 입니다(자·묘·유는 중기가 없습니다).
    """

    initial: HeavenlyStem | None
    middle: HeavenlyStem | None
    main: HeavenlyStem

    @property
    def stems(self) -> tuple[HeavenlyStem, ...]:
        """있는 천간만 여기 → 중기 → 정기 순으로."""
        return tuple(stem for stem in (self.initial, self.middle, self.main) if stem is not None)


@dataclass(frozen=True, slots=True)
class HiddenStemTenGods:
    """지장간 각각의 십신(일간 기준). 자리는 :class:`HiddenStems` 와 같고, 천간이 없는 자리는 ``None`` 입니다."""

    initial: TenGod | None
    middle: TenGod | None
    main: TenGod


@dataclass(frozen=True, slots=True)
class HiddenStemChart:
    """네 기둥 지지의 지장간."""

    year: HiddenStems
    month: HiddenStems
    day: HiddenStems
    hour: HiddenStems


@dataclass(frozen=True, slots=True)
class HiddenStemTenGodChart:
    """네 기둥 지장간의 십신(일간 기준)."""

    year: HiddenStemTenGods
    month: HiddenStemTenGods
    day: HiddenStemTenGods
    hour: HiddenStemTenGods


@dataclass(frozen=True, slots=True)
class ThreePillarHiddenStemChart:
    """생시를 모를 때 세 기둥(연·월·일) 지지의 지장간."""

    year: HiddenStems
    month: HiddenStems
    day: HiddenStems


@dataclass(frozen=True, slots=True)
class ThreePillarHiddenStemTenGodChart:
    """생시를 모를 때 세 기둥(연·월·일) 지장간의 십신(일간 기준)."""

    year: HiddenStemTenGods
    month: HiddenStemTenGods
    day: HiddenStemTenGods
