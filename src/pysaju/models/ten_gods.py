"""십신(十神) 차트."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.options import DayMasterLabel, TenGod


@dataclass(frozen=True, slots=True)
class TenGodPair:
    """한 기둥의 십신 — 천간 쪽과 지지 쪽."""

    stem: TenGod
    branch: TenGod


@dataclass(frozen=True, slots=True)
class DayTenGodPair:
    """일주의 십신. 일간은 기준 자신이므로 ``stem`` 이 언제나 ``"일간"`` 입니다."""

    stem: DayMasterLabel
    branch: TenGod


@dataclass(frozen=True, slots=True)
class TenGodChart:
    """사주 여덟 글자의 십신."""

    year: TenGodPair
    month: TenGodPair
    day: DayTenGodPair
    hour: TenGodPair


@dataclass(frozen=True, slots=True)
class ThreePillarTenGodChart:
    """생시를 모를 때 세 기둥(연·월·일) 여섯 글자의 십신. 시주 자리는 없습니다."""

    year: TenGodPair
    month: TenGodPair
    day: DayTenGodPair
