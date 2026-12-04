"""십신(十神).

일간과 상대 천간의 관계를 두 가지로 봅니다.

- 오행의 거리 ``(상대 − 일간) mod 5`` (상생 순서 목→화→토→금→수 기준): 0 이면 같은 오행(비겁),
  1 이면 내가 생함(식상), 2 면 내가 극함(재성), 3 이면 나를 극함(관성), 4 면 나를 생함(인성).
- 음양이 같으면 각 갈래의 앞 이름(비견·식신·편재·편관·편인), 다르면 뒤 이름.

지지는 지장간의 본기 천간으로 바꿔 같은 방법으로 셉니다.
"""

from __future__ import annotations

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import (
    BRANCH_MAIN_STEM_INDEX,
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    STEM_ELEMENT_INDEX,
    TEN_GODS,
)
from pysaju.models import (
    DayTenGodPair,
    FourPillars,
    Pillar,
    TenGodChart,
    TenGodPair,
    ThreePillars,
    ThreePillarTenGodChart,
)
from pysaju.options import DAY_MASTER_LABEL, TenGod


def _ten_god(day_stem: int, other_stem: int) -> TenGod:
    distance = (STEM_ELEMENT_INDEX[other_stem] - STEM_ELEMENT_INDEX[day_stem]) % 5
    different_polarity = (day_stem - other_stem) % 2
    return TEN_GODS[distance * 2 + different_polarity]


def ten_god_pair(day_stem: int, pillar: Pillar) -> TenGodPair:
    """일간 번호 ``day_stem`` 에서 본 기둥 하나의 십신(천간, 지지 본기)."""
    return TenGodPair(
        _ten_god(day_stem, pillar.stem_index), _ten_god(day_stem, BRANCH_MAIN_STEM_INDEX[pillar.branch_index])
    )


def get_ten_god(day_master: str, target: str) -> TenGod:
    """일간 ``day_master`` 에서 본 천간 ``target`` 의 십신."""
    day = HEAVENLY_STEMS.index(require_heavenly_stem(day_master, "day_master"))
    other = HEAVENLY_STEMS.index(require_heavenly_stem(target, "target"))
    return _ten_god(day, other)


def get_branch_ten_god(day_master: str, branch: str) -> TenGod:
    """일간 ``day_master`` 에서 본 지지 ``branch`` 의 십신(본기 기준)."""
    day = HEAVENLY_STEMS.index(require_heavenly_stem(day_master, "day_master"))
    main_stem = BRANCH_MAIN_STEM_INDEX[EARTHLY_BRANCHES.index(require_earthly_branch(branch))]
    return _ten_god(day, main_stem)


def get_ten_god_chart(pillars: FourPillars) -> TenGodChart:
    """사주 여덟 글자의 십신. 일간 자리는 ``"일간"`` 입니다."""
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    day = pillars.day.stem_index
    return TenGodChart(
        year=ten_god_pair(day, pillars.year),
        month=ten_god_pair(day, pillars.month),
        day=_day_pair(pillars.day),
        hour=ten_god_pair(day, pillars.hour),
    )


def _day_pair(pillar: Pillar) -> DayTenGodPair:
    return DayTenGodPair(DAY_MASTER_LABEL, _ten_god(pillar.stem_index, BRANCH_MAIN_STEM_INDEX[pillar.branch_index]))


def three_pillar_ten_god_chart(pillars: ThreePillars) -> ThreePillarTenGodChart:
    """세 기둥 여섯 글자의 십신 — :class:`~pysaju.models.ThreePillarsResult` 를 채우는 데 씁니다."""
    day = pillars.day.stem_index
    return ThreePillarTenGodChart(
        year=ten_god_pair(day, pillars.year), month=ten_god_pair(day, pillars.month), day=_day_pair(pillars.day)
    )
