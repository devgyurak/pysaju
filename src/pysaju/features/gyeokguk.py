"""격국(格局) — 월령(월지)으로 정하는 격.

「자평진전」 은 「八字用神，專求月令」 이라며 일간과 월지의 관계로 격을 가릅니다. 이 모듈은 그 틀을 아래 순서로
읽습니다.

1. 월지가 일간의 건록 자리면 **건록격**.
2. 양간이고 월지가 일간의 양인 자리(건록 앞 한 칸)면 **양인격**.
3. 월령 지장간 가운데 천간에 드러난 것(투출)이 있으면 그 십신의 격. 여럿이면 정기 → 중기 → 여기 순으로 먼저 드러난 것.
   비견·겁재는 격이 되지 못해 건너뛰지만, 진·술·축·미월(잡기)에서는 「透乙則用月刦」 대로 월겁격입니다.
   ``source="main"`` 이면 이 단계를 건너뜁니다.
4. 그 밖에는 정기의 십신으로 격을 정합니다. 정기가 비견·겁재(건록·양인 자리가 아닌 월지)면 **월겁격**.

건록·양인 자리는 :data:`pysaju.constants.STEM_PROSPERITY_BRANCH_INDEX` 의 표입니다(12운성의 건록·제왕과 같은 자리,
무·기는 화토동법). 이 틀은 통용되는 관법이고 3 의 우선순위와 월률분야를 쓰지 않는 점은 원문 대목으로
확인하지 못했습니다 — docs/four-pillars.md 의 "격국" 절. 격의 성패(成敗)와 구응(救應), 종격·화격 같은 외격은
다루지 않습니다.
"""

from __future__ import annotations

from typing import Final

from pysaju._validation import require_gyeokguk_source
from pysaju.constants import HEAVENLY_STEMS, STEM_PROSPERITY_BRANCH_INDEX
from pysaju.features.hidden_stems import hidden_stem_names
from pysaju.features.ten_gods import get_ten_god
from pysaju.models import FourPillars, Gyeokguk, GyeokgukCandidate, ThreePillars
from pysaju.options import GYEOKGUK_MAIN, PILLAR_POSITIONS, GyeokgukName, GyeokgukSource, HeavenlyStem, TenGod

#: 진(4)·미(7)·술(10)·축(1)월 — 「자평진전」 이 잡기(雜氣)라 하여 지장간 가운데 투출한 것을 취한다고 한 달
_MISCELLANEOUS_BRANCHES: Final = frozenset({1, 4, 7, 10})
#: 월령 지장간의 십신 → 격국 이름. 비견·겁재는 격이 되지 못하고(월겁격은 정기가 비겁일 때의 이름)
#: 여덟 십신만 격이 됩니다.
_GOD_GYEOKGUK: Final[dict[TenGod, GyeokgukName]] = {
    "식신": "식신격",
    "상관": "상관격",
    "편재": "편재격",
    "정재": "정재격",
    "편관": "편관격",
    "정관": "정관격",
    "편인": "편인격",
    "정인": "정인격",
}


def _revealed_candidates(
    pillars: FourPillars, day_stem: HeavenlyStem, month_branch: int
) -> tuple[GyeokgukCandidate, ...]:
    """월령 지장간 가운데 천간에 드러난 것을 정기 → 중기 → 여기 순으로 모두 모읍니다(구조적 탐색)."""
    found: list[GyeokgukCandidate] = []
    for slot, stem in hidden_stem_names(month_branch):
        god = get_ten_god(day_stem, stem)
        # 일간 자신은 투출로 세지 않습니다(일간과 같은 천간은 언제나 비견)
        positions = tuple(
            pos
            for pos, p in zip(PILLAR_POSITIONS, pillars.pillars, strict=True)
            if pos != "day" and p.heavenly_stem == stem
        )
        if not positions:
            continue
        if god in _GOD_GYEOKGUK:
            found.append(GyeokgukCandidate(_GOD_GYEOKGUK[god], god, stem, slot, positions))
        elif month_branch in _MISCELLANEOUS_BRANCHES:
            # 「論雜氣如何取用」: 진·술·축·미월은 투출한 것을 쓰고 「透乙則用月刦」 — 비겁이 드러나도 월겁입니다
            found.append(GyeokgukCandidate("월겁격", god, stem, slot, positions))
    return tuple(found)


def _position_gyeokguk(day: int, month_branch: int) -> Gyeokguk | None:
    """월지가 일간의 건록·양인 자리면 그 격, 아니면 ``None`` — 일간과 월지만 보는 단계(1·2)."""
    prosperity = STEM_PROSPERITY_BRANCH_INDEX[day]
    if month_branch == prosperity:
        return Gyeokguk("건록격", "prosperity", None, None, None, ())
    if day % 2 == 0 and month_branch == (prosperity + 1) % 12:
        return Gyeokguk("양인격", "blade", None, None, None, ())
    return None


def three_pillar_gyeokguk(pillars: ThreePillars) -> Gyeokguk | None:
    """생시를 모를 때의 격국 — 일간·월지만으로 정해지는 건록격·양인격, 그 밖은 ``None``(판정 보류).

    투출을 보는 단계(3)는 시간(時干)이 드러났는지에 따라 격이 바뀔 수 있어 세 기둥만으로는 정하지 않습니다.
    """
    return _position_gyeokguk(pillars.day.stem_index, pillars.month.branch_index)


def get_gyeokguk(pillars: FourPillars, *, source: GyeokgukSource = "revealed") -> Gyeokguk:
    """월령으로 격국을 정합니다.

    ``source`` 가 ``"revealed"``(기본)이면 월령 지장간 가운데 천간에 드러난 것을 우선하고, ``"main"`` 이면 늘 정기로
    정합니다. 건록격·양인격은 월지의 자리로 정하므로 ``source`` 와 상관없습니다.
    """
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    chosen = require_gyeokguk_source(source)
    day = pillars.day.stem_index
    month_branch = pillars.month.branch_index
    by_position = _position_gyeokguk(day, month_branch)
    if by_position is not None:
        return by_position

    day_stem = HEAVENLY_STEMS[day]
    candidates = _revealed_candidates(pillars, day_stem, month_branch)
    if chosen != GYEOKGUK_MAIN and candidates:
        first = candidates[0]
        return Gyeokguk(
            first.name, "revealed", first.ten_god, first.stem, first.slot, first.revealed_positions, candidates
        )
    slot, stem = hidden_stem_names(month_branch)[0]
    god = get_ten_god(day_stem, stem)
    return Gyeokguk(_GOD_GYEOKGUK.get(god, "월겁격"), "main", god, stem, slot, (), candidates)
