"""태원(胎元)과 명궁(命宮)의 산술 — 결과 모델의 프로퍼티와 :mod:`pysaju.features.palaces` 가 함께 씁니다.

모델이 생성자 인자 없이 네 기둥에서 바로 계산하도록 모델 계층에 둡니다(모델은 ``features``·``ganji`` 를 import 할 수
없습니다). 입력은 검증된 기둥·번호라고 봅니다 — 공개 함수의 입력 검증은 :mod:`pysaju.features.palaces` 가 합니다.
근거와 이문은 docs/four-pillars.md 의 "태원과 명궁" 절에 있습니다.
"""

from __future__ import annotations

from typing import Final

from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS
from pysaju.models.pillar import Pillar

#: 지지 번호(자 = 0 … 해 = 11) 가운데 인(寅)과 묘(卯) — 정월의 월지와 명궁을 찾는 표지
_YIN: Final = 2
_MAO: Final = 3


def taiwon_of(month: Pillar) -> Pillar:
    """월주 → 태원: 월간의 다음 천간, 월지에서 세 칸 뒤 지지(갑인월 → 을사).

    천간 +1 과 지지 +3 은 홀짝을 함께 바꾸므로 60갑자의 짝은 60갑자의 짝으로 갑니다.
    """
    return Pillar(HEAVENLY_STEMS[(month.stem_index + 1) % 10], EARTHLY_BRANCHES[(month.branch_index + 3) % 12])


def myeonggung_of(year_stem_index: int, month_branch_index: int, hour_branch_index: int) -> Pillar:
    """연간·월지·시지 번호 → 명궁(「삼명통회」 論坐命宫).

    난 달의 자리(정월 = 자에서 거꾸로 한 달 한 칸)에 난 시진을 얹어 순행해 묘가 닿는 지지를 고르고, 천간은 연간의
    오호둔(갑·기년 인 = 병)으로 붙입니다.
    """
    month_place = (_YIN - month_branch_index) % 12  # 인월(정월) → 자, 묘월 → 해, 진월 → 술 … 축월 → 축
    branch = (month_place + _MAO - hour_branch_index) % 12  # 시진 h 를 month_place 에 얹으면 묘는 (묘 − h) 칸 뒤
    first_stem = (year_stem_index % 5) * 2 + 2  # 그해 인(寅)의 천간: 갑기→병, 을경→무, 병신→경, 정임→임, 무계→갑
    stem = (first_stem + (branch - _YIN) % 12) % 10
    return Pillar(HEAVENLY_STEMS[stem], EARTHLY_BRANCHES[branch])
