"""삼재(三災).

태어난 해의 지지(띠)가 속한 삼합에 따라 삼재가 드는 세 해가 정해집니다(「동국세시기」 정월 원일 조의 삼재법).

    사유축생 → 해·자·축년    신자진생 → 인·묘·진년
    해묘미생 → 사·오·미년    인오술생 → 신·유·술년

세 해는 삼합 생지와 충하는 지지에서 시작해 지지 순서로 이어지는 한 계절(방합)이고, 첫해부터 들삼재·눌삼재·
날삼재라 부릅니다. 그래서 규칙은 산술 하나입니다.

    첫해 지지 = 생지 + 6 (mod 12)

생지는 :data:`pysaju.constants.THREE_COMBINATIONS` 에서 찾습니다 — 4×3 표를 따로 두지 않습니다. 세 해는 연지를
기준으로 본 12신살의 역마·육해·화개 자리와 같습니다. 근거 문헌은 docs/four-pillars.md 의 "삼재" 절.
"""

from __future__ import annotations

from datetime import MAXYEAR, MINYEAR
from typing import Final

from pysaju._validation import require_earthly_branch, require_int_between
from pysaju.constants import EARTHLY_BRANCHES, THREE_COMBINATIONS, THREE_DISASTER_STAGES
from pysaju.options import EarthlyBranch, ThreeDisasterStage

#: 지지마다 삼재 첫해(들삼재)의 지지 번호 — 그 지지가 속한 삼합의 생지와 충하는 자리. 삼합 표에서 유도해 출처를
#: 하나로 둡니다.
_FIRST_YEAR_OF: Final = tuple(
    (next(birth for birth, cardinal, tomb, _ in THREE_COMBINATIONS if branch in (birth, cardinal, tomb)) + 6) % 12
    for branch in range(12)
)
#: 받는 연도 — 연도의 간지는 산술이라 파이썬 ``date`` 범위 전체를 받습니다.
FIRST_YEAR: Final = MINYEAR
LAST_YEAR: Final = MAXYEAR


def get_three_disaster_branches(year_branch: str) -> tuple[EarthlyBranch, EarthlyBranch, EarthlyBranch]:
    """연지(띠) ``year_branch`` 로 태어난 사람에게 삼재가 드는 세 해의 지지(들삼재·눌삼재·날삼재 순)."""
    first = _FIRST_YEAR_OF[EARTHLY_BRANCHES.index(require_earthly_branch(year_branch, "year_branch"))]
    return EARTHLY_BRANCHES[first], EARTHLY_BRANCHES[(first + 1) % 12], EARTHLY_BRANCHES[(first + 2) % 12]


def get_three_disaster(year_branch: str, year: int) -> ThreeDisasterStage | None:
    """연지(띠) ``year_branch`` 로 태어난 사람에게 ``year`` 년(1~9999)이 삼재 몇째 해인지. 아니면 ``None``.

    ``year`` 의 지지는 그해의 간지(서기 4년 갑자년부터 60년 주기)로 셉니다. 해가 바뀌는 때(입춘·설날)는 고르지
    않습니다 — 그해 간지를 쓰는 기간이면 어느 쪽으로 세든 같은 답입니다.
    """
    first = _FIRST_YEAR_OF[EARTHLY_BRANCHES.index(require_earthly_branch(year_branch, "year_branch"))]
    offset = (require_int_between(year, FIRST_YEAR, LAST_YEAR, "year") - 4 - first) % 12
    return THREE_DISASTER_STAGES[offset] if offset < len(THREE_DISASTER_STAGES) else None
