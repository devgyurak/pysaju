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

#: 지지마다 지장간(支藏干)의 천간 번호 — (여기, 중기, 정기) 순이고 없는 자리는 ``None`` 입니다.
#:
#: 고전마다 구성이 조금씩 다릅니다. 이 표는 왕지(자·묘·오·유)에도 여기를 두고 해에 무토를 넣는 구성을
#: 기본으로 삼습니다 — 근거 문헌과 다른 구성은 docs/four-pillars.md 의 "지장간" 절.
BRANCH_HIDDEN_STEM_INDEX: Final[tuple[tuple[int | None, int | None, int], ...]] = (
    (8, None, 9),  # 자: 임 · 계
    (9, 7, 5),  # 축: 계 · 신 · 기
    (4, 2, 0),  # 인: 무 · 병 · 갑
    (0, None, 1),  # 묘: 갑 · 을
    (1, 9, 4),  # 진: 을 · 계 · 무
    (4, 6, 2),  # 사: 무 · 경 · 병
    (2, 5, 3),  # 오: 병 · 기 · 정
    (3, 1, 5),  # 미: 정 · 을 · 기
    (4, 8, 6),  # 신: 무 · 임 · 경
    (6, None, 7),  # 유: 경 · 신
    (7, 3, 4),  # 술: 신 · 정 · 무
    (4, 0, 8),  # 해: 무 · 갑 · 임
)

#: 지지마다 지장간의 본기(정기) 천간 번호 — 지지의 십신을 이 천간으로 셉니다. 위 표의 정기에서 유도해
#: 출처를 하나로 둡니다.
BRANCH_MAIN_STEM_INDEX: Final = tuple(main for _, _, main in BRANCH_HIDDEN_STEM_INDEX)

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
