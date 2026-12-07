"""태원(胎元)과 명궁(命宮) — 네 기둥에서 산술로 얻는 보조 기둥 둘.

- 태원 — 월주의 천간을 한 칸, 지지를 세 칸 앞으로 옮긴 간지(갑인월 → 을사). 「삼명통회」 권2 論胎元 이
  「今人多以法取胎元 … 戊子生甲寅月往往便以一巳為胎 葢言乙巳是生月前十日」 로 당대에 널리 쓰던 법이라 적은 것이고,
  같은 대목이 바른 법으로 소개하되 절 끝에서 「受胎定在三百日又豈可據乎」 로 다시 의문을 단 「생일 앞 삼백 일」 법은
  달의 경계와 태가 그날인지 그 달인지가 원문으로 정해지지 않아 다루지 않습니다. 책이 원국에 붙인 태 열두 개(권6 열한 개·
  권2 하나, 저자 자신의 계산이 확실한 것은 「余命」 하나)는 모두 월주 공식과 같습니다.
- 명궁 — 「삼명통회」 권2 論坐命宫 의 절차입니다. 정월을 자(子)에 두고 이월 해·삼월 술 … 십이월 축으로 거꾸로
  놓은 뒤, 난 시진을 난 달 자리에 얹어 순행하다 묘(卯)가 닿는 자리가 명궁 지지입니다. 천간은 「起月之法」(오호둔)으로
  연간에서 셉니다. 달은 사주의 달(절입으로 바뀌는 월지)로 읽습니다 — 원문은 절·중기를 가르지 않고, 권6 의
  「太陽躔度 … 正月生每日得子時」 는 같은 정월 = 子 배치를 절로 센 정월 앞부분의 해의 자리로 적어 달 번호를 중기에서
  바꾸는 읽기와 어긋나며, 중기 규칙인 권6 월장은 명궁이 아니라 중기 기준은 두지 않습니다.

근거와 이문은 docs/four-pillars.md 의 "태원과 명궁" 절에 있습니다.
"""

from __future__ import annotations

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS
from pysaju.ganji import pillar_at, sexagenary_index
from pysaju.models import Pillar
from pysaju.models.palaces import myeonggung_of, taiwon_of


def get_taiwon(stem: str, branch: str) -> Pillar:
    """월주 ``stem``·``branch`` → 태원(월간 다음 천간, 월지에서 셋째 뒤 지지).

    60갑자에 없는 짝이면 ``InvalidInputError`` 입니다.
    """
    index = sexagenary_index(
        HEAVENLY_STEMS.index(require_heavenly_stem(stem)), EARTHLY_BRANCHES.index(require_earthly_branch(branch))
    )
    return taiwon_of(pillar_at(index))


def get_myeonggung(year_stem: str, month_branch: str, hour_branch: str) -> Pillar:
    """연간·월지·시지 → 명궁(「삼명통회」 論坐命宫).

    난 달의 자리(정월 = 자에서 거꾸로 한 달 한 칸)에 난 시진을 얹어 순행해 묘가 닿는 지지를 고르고, 천간은 연간의
    오호둔(갑·기년 인 = 병)으로 붙입니다.
    """
    return myeonggung_of(
        HEAVENLY_STEMS.index(require_heavenly_stem(year_stem, "year_stem")),
        EARTHLY_BRANCHES.index(require_earthly_branch(month_branch, "month_branch")),
        EARTHLY_BRANCHES.index(require_earthly_branch(hour_branch, "hour_branch")),
    )
