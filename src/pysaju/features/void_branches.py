"""공망(空亡)."""

from __future__ import annotations

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS
from pysaju.ganji import sexagenary_index
from pysaju.options import EarthlyBranch


def get_void_branches(day_stem: str, day_branch: str) -> tuple[EarthlyBranch, EarthlyBranch]:
    """일주 기준 공망 지지 두 개.

    60갑자를 갑으로 시작하는 열 개씩(순, 旬) 묶으면 한 순에는 지지 열 개만 쓰이고 두 개가 남습니다.
    일주가 든 순에서 남는 그 두 지지가 공망입니다. 60갑자에 없는 짝이면
    :class:`~pysaju.exceptions.InvalidInputError` 입니다.
    """
    stem = HEAVENLY_STEMS.index(require_heavenly_stem(day_stem, "day_stem"))
    branch = EARTHLY_BRANCHES.index(require_earthly_branch(day_branch, "day_branch"))
    decade_start = sexagenary_index(stem, branch) - stem  # 그 순의 첫 간지(갑○)의 60갑자 번호
    # 순은 decade_start 부터 지지 열 개를 연달아 쓰므로, 그다음 두 지지가 남습니다.
    return EARTHLY_BRANCHES[(decade_start + 10) % 12], EARTHLY_BRANCHES[(decade_start + 11) % 12]
