"""납음오행(納音五行)."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.options import FiveElement, NayinName


@dataclass(frozen=True, slots=True)
class Nayin:
    """간지 하나의 납음 — 이름(해중금 …)과 그 이름이 가리키는 오행.

    60갑자를 두 개씩 묶은 서른 쌍이 이름 하나를 나눠 가집니다(갑자·을축은 둘 다 해중금).
    """

    name: NayinName
    hanja: str
    element: FiveElement


@dataclass(frozen=True, slots=True)
class NayinChart:
    """네 기둥의 납음오행."""

    year: Nayin
    month: Nayin
    day: Nayin
    hour: Nayin


@dataclass(frozen=True, slots=True)
class ThreePillarNayinChart:
    """생시를 모를 때 세 기둥(연·월·일)의 납음오행."""

    year: Nayin
    month: Nayin
    day: Nayin
