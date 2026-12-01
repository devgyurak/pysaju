"""60갑자 산술."""

from __future__ import annotations

from typing import Final

from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS
from pysaju.exceptions import InvalidInputError
from pysaju.models import Pillar

#: (천간 번호, 지지 번호) → 60갑자 번호. 천간과 지지는 함께 한 칸씩 돌므로 i 번째 간지는
#: (i % 10, i % 12) 이고, 짝이 맞지 않는 나머지 60개 조합은 표에 없습니다.
_INDEX: Final = {(i % 10, i % 12): i for i in range(60)}
#: 60갑자 기둥(0 = 갑자 … 59 = 계해). 기둥은 불변이라 한 번 만들어 나눠 씁니다 — 사주마다, 대운마다 같은
#: 기둥을 새로 만들어 천간·지지를 다시 검증하지 않습니다.
_PILLARS: Final = tuple(Pillar(HEAVENLY_STEMS[i % 10], EARTHLY_BRANCHES[i % 12]) for i in range(60))


def sexagenary_index(stem_index: int, branch_index: int) -> int:
    """천간·지지 번호 → 60갑자 번호(0 = 갑자 … 59 = 계해)."""
    try:
        return _INDEX[stem_index, branch_index]
    except KeyError:
        pair = f"{HEAVENLY_STEMS[stem_index % 10]}{EARTHLY_BRANCHES[branch_index % 12]}"
        msg = f"{pair}: 60갑자에 나오지 않는 짝입니다(천간과 지지의 홀짝이 다름)"
        raise InvalidInputError(msg) from None


def pillar_at(index: int) -> Pillar:
    """60갑자 번호(아무 정수, 60 으로 나눈 나머지를 씀) → 기둥."""
    return _PILLARS[index % 60]
