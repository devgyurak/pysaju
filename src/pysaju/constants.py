"""간지·오행·십신의 기본 표.

모든 표는 순서가 곧 의미입니다. 천간은 갑(0)부터 계(9), 지지는 자(0)부터 해(11)이고, 오행은
상생 순서(목→화→토→금→수)로 둡니다. 다른 모듈은 이 순서를 이용해 인덱스 산술로 관계를 구합니다.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

#: 천간(한글)
HEAVENLY_STEMS: Final = ("갑", "을", "병", "정", "무", "기", "경", "신", "임", "계")
#: 천간(한자)
HEAVENLY_STEMS_HANJA: Final = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
#: 지지(한글)
EARTHLY_BRANCHES: Final = ("자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해")
#: 지지(한자)
EARTHLY_BRANCHES_HANJA: Final = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")

#: 음양. 천간·지지 모두 짝수 번째(0부터 셈)가 양입니다.
YIN_YANG: Final = ("양", "음")

#: 오행 — 상생 순서라서 ``(i + 1) % 5`` 가 i 가 생하는 오행, ``(i + 2) % 5`` 가 i 가 극하는 오행입니다.
FIVE_ELEMENTS: Final = ("목", "화", "토", "금", "수")

#: 천간마다 오행 번호(FIVE_ELEMENTS 의 인덱스). 두 천간씩 같은 오행입니다.
STEM_ELEMENT_INDEX: Final = (0, 0, 1, 1, 2, 2, 3, 3, 4, 4)
#: 지지마다 오행 번호. 진·술·축·미가 토입니다.
BRANCH_ELEMENT_INDEX: Final = (4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4)

#: 지지마다 지장간의 본기(정기) 천간 번호 — 지지의 십신을 이 천간으로 셉니다.
BRANCH_MAIN_STEM_INDEX: Final = (9, 5, 0, 1, 4, 2, 3, 5, 6, 7, 4, 8)

#: 십신 이름과 한자
TEN_GODS: Final = ("비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인")
TEN_GOD_HANJA: Final[Mapping[str, str]] = MappingProxyType(
    dict(
        zip(
            TEN_GODS,
            ("比肩", "劫財", "食神", "傷官", "偏財", "正財", "偏官", "正官", "偏印", "正印"),
            strict=True,
        )
    )
)

#: 진태양시 보정의 기본 출생 경도 — 동경 127.5°(한반도 가운데쯤을 지나는 자오선)
DEFAULT_LONGITUDE: Final = 127.5
