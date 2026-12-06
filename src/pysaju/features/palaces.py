"""태원(胎元)과 명궁(命宮) — 네 기둥에서 산술로 얻는 보조 기둥 둘.

- 태원 — 월주의 천간을 한 칸, 지지를 세 칸 앞으로 옮긴 간지(갑인월 → 을사). 「삼명통회」 권2 論胎元 이
  「今人多以法取胎元 … 戊子生甲寅月往往便以一巳為胎 葢言乙巳是生月前十日」 로 당대에 널리 쓰던 법이라 적은 것이고,
  같은 대목이 더 낫다고 한 「생일 앞 삼백 일」 법은 다루지 않습니다.
- 명궁 — 「삼명통회」 권2 論坐命宫 의 절차입니다. 정월을 자(子)에 두고 이월 해·삼월 술 … 십이월 축으로 거꾸로
  놓은 뒤, 난 시진을 난 달 자리에 얹어 순행하다 묘(卯)가 닿는 자리가 명궁 지지입니다. 천간은 「起月之法」(오호둔)으로
  연간에서 셉니다. 달은 사주의 달(절입으로 바뀌는 월지)로 읽습니다.

근거와 이문은 docs/four-pillars.md 의 "태원과 명궁" 절에 있습니다.
"""

from __future__ import annotations

from typing import Final

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS
from pysaju.ganji import pillar_at, sexagenary_index
from pysaju.models import Pillar

#: 태원 — 월주에서 천간 +1·지지 +3. 60갑자 번호로는 +51(= −9): 천간 +1 과 지지 +3 을 함께 만족하는 유일한 칸.
_TAIWON_STEP: Final = 51
#: 지지 번호(자 = 0 … 해 = 11) 가운데 인(寅)과 묘(卯) — 정월의 월지와 명궁을 찾는 표지
_YIN: Final = 2
_MAO: Final = 3


def get_taiwon(stem: str, branch: str) -> Pillar:
    """월주 ``stem``·``branch`` → 태원(월간 다음 천간, 월지에서 셋째 뒤 지지).

    60갑자에 없는 짝이면 ``InvalidInputError`` 입니다.
    """
    index = sexagenary_index(
        HEAVENLY_STEMS.index(require_heavenly_stem(stem)), EARTHLY_BRANCHES.index(require_earthly_branch(branch))
    )
    return pillar_at(index + _TAIWON_STEP)


def get_myeonggung(year_stem: str, month_branch: str, hour_branch: str) -> Pillar:
    """연간·월지·시지 → 명궁(「삼명통회」 論坐命宫).

    난 달의 자리(정월 = 자에서 거꾸로 한 달 한 칸)에 난 시진을 얹어 순행해 묘가 닿는 지지를 고르고, 천간은 연간의
    오호둔(갑·기년 인 = 병)으로 붙입니다.
    """
    year = HEAVENLY_STEMS.index(require_heavenly_stem(year_stem, "year_stem"))
    month = EARTHLY_BRANCHES.index(require_earthly_branch(month_branch, "month_branch"))
    hour = EARTHLY_BRANCHES.index(require_earthly_branch(hour_branch, "hour_branch"))
    month_place = (_YIN - month) % 12  # 인월(정월) → 자, 묘월 → 해, 진월 → 술 … 축월 → 축
    branch = (month_place + _MAO - hour) % 12  # 시진 h 를 month_place 에 얹으면 묘는 (묘 − h) 칸 뒤
    first_stem = (year % 5) * 2 + 2  # 그해 인(寅)의 천간: 갑기→병, 을경→무, 병신→경, 정임→임, 무계→갑
    stem = (first_stem + (branch - _YIN) % 12) % 10
    return pillar_at(sexagenary_index(stem, branch))
