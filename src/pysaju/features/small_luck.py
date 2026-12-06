"""소운(小運) — 한 해에 한 칸씩 가는 운.

「삼명통회」 권2 論小運(위키문헌 사고전서본, 판 761691)이 함께 적은 두 법을 둡니다. 근거와 해석은
docs/four-pillars.md 의 "소운" 절에 있습니다.

- ``"hour"``(기본) — 醉醒子 의 법. 「男女小運皆由時生而行之 逆順亦以年定 如陽命陽年甲子時生 堕地即行乙丑
  二嵗丙寅 一位一年週而復始 隂命陽年逆行亦然」. 시주에서 시작해 1세가 시주의 다음 간지, 한 해에 한 칸입니다.
  방향은 「亦以年定」 이라 대운과 같이 연간의 음양과 남녀로 정합니다(양간 남·음간 여 순행). 책은 양년 두 예만
  들었고 음년은 대운과 같은 규칙으로 읽었습니다(해석).
- ``"fixed"`` — 「男起丙寅順行 女起壬申逆行 一定而不可易也」. 남자는 1세 병인에서 순행, 여자는 1세 임신에서
  역행합니다. 1세가 시작 간지인 것은 풀이의 「十月至丙寅」·「十月至壬申」(열 달을 채워 태어날 때 병인·임신에 닿음)에
  따른 것입니다. 책이 주로 세우는 법은 이쪽(「一定而不可易」)이고, 기본값을 시주법으로 둔 것은 이 라이브러리의
  정책입니다.

나이는 세는나이(태어난 해 1세)입니다. 어느 날 나이가 바뀌는지(설·입춘·생일)는 관습마다 달라 이 모듈은 나이만
받습니다. 책은 시주법을 「亦要與大運及柱中用神日主較量吉凶 童限未交大運專用此法」(대운과 원국의 용신·일주와도 견주어
길흉을 따지되, 아직 대운에 들지 않은 어린 시절에는 이 법만 쓴다)이라 하고 소운을 「補大運之不足」(대운이 못 미치는
것을 채움)이라 하므로, 대운이 든 뒤에도 소운을 대운과 함께 봅니다 — 그래서 나이를 대운수에서 끊지 않습니다(문헌).
"""

from __future__ import annotations

from typing import Final

from pysaju._validation import require_int, require_small_luck_method
from pysaju.exceptions import InvalidInputError
from pysaju.features.ten_gods import ten_god_pair
from pysaju.ganji import pillar_at, sexagenary_index
from pysaju.models import SajuResult, SmallLuck, ThreePillarsResult, require_saju_or_three_pillars
from pysaju.options import SMALL_LUCK_FIXED, SMALL_LUCK_HOUR, SmallLuckMethod

#: 소운을 받는 나이(세는나이)
FIRST_AGE: Final = 1
LAST_AGE: Final = 120
#: 고정 시작의 60갑자 번호 — 병인(2)·임신(8)
_BYEONGIN: Final = 2
_IMSIN: Final = 8


def _forward(saju: SajuResult | ThreePillarsResult) -> bool:
    """대운의 순역 — 성별 없이 만든 사주는 방향을 알 수 없습니다.

    결과 모델에는 성별이 없으므로, 고정 시작의 남녀는 이 방향과 연간의 음양에서 되짚습니다(양간에서 순행이면 남자).
    그래서 ``saju`` 는 이 라이브러리가 계산한 결과여야 합니다 — ``dataclasses.replace`` 등으로 연주만 바꾸면 대운
    방향과 연간이 어긋나 남녀를 거꾸로 읽습니다.
    """
    if saju.luck_pillars is None:
        msg = "saju: 성별(gender)을 넘겨 계산한 사주가 필요합니다 — 소운의 방향이 남녀로 갈립니다"
        raise InvalidInputError(msg)
    return saju.luck_pillars.forward


def get_small_luck(
    saju: SajuResult | ThreePillarsResult, age: int, *, method: SmallLuckMethod = SMALL_LUCK_HOUR
) -> SmallLuck:
    """사주 ``saju`` 의 ``age`` 세(세는나이) 소운.

    - ``age`` — 1~120. 태어난 해가 1세입니다.
    - ``method`` — ``"hour"``(기본, 시주에서 대운과 같은 방향) 또는 ``"fixed"``(남 병인 순행·여 임신 역행).

    ``saju`` 는 ``gender`` 를 넘겨 이 라이브러리가 계산한 것이어야 합니다(방향이 남녀로 갈림 — 성별이 없으면
    :class:`~pysaju.exceptions.InvalidInputError`. 고정 시작의 남녀는 대운 방향과 연간에서 되짚으므로 연주를 손으로
    바꾼 결과는 받지 마세요). 생시를 모르는 사주는 시주가 없어 ``"hour"`` 로는 정할 수 없고
    (``InvalidInputError``), ``"fixed"`` 는 됩니다.
    """
    s = require_saju_or_three_pillars(saju)
    n = require_int(age, "age")
    if not FIRST_AGE <= n <= LAST_AGE:
        msg = f"age: 소운의 나이는 세는나이(태어난 해가 1세)로 {FIRST_AGE}~{LAST_AGE} 여야 합니다 (받은 값 {n})"
        raise InvalidInputError(msg)
    how = require_small_luck_method(method)
    forward = _forward(s)
    if how == SMALL_LUCK_FIXED:
        # 순역은 연간의 음양과 남녀로 정해지므로, 대운 방향과 연간에서 남녀를 되짚습니다(양간에서 순행이면 남자).
        male = forward == (s.year.stem_index % 2 == 0)
        index = _BYEONGIN + (n - 1) if male else _IMSIN - (n - 1)
    else:
        if not isinstance(s, SajuResult):
            msg = 'method: 생시를 모르는 사주는 시주가 없어 "hour" 소운을 정할 수 없습니다 — "fixed" 를 쓰세요'
            raise InvalidInputError(msg)
        hour = sexagenary_index(s.hour.stem_index, s.hour.branch_index)
        index = hour + n if forward else hour - n
    pillar = pillar_at(index)
    return SmallLuck(age=n, pillar=pillar, ten_gods=ten_god_pair(s.day.stem_index, pillar), method=how)
