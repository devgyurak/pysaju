"""문자열 선택지와 그 ``Literal`` 별칭.

``Enum`` 대신 ``Final`` 문자열 상수를 씁니다 — ``str`` 을 섞은 ``Enum`` 은 파이썬 버전마다
``str()`` 결과가 달라 출력 문자열이 조용히 바뀔 수 있습니다(AGENTS.md §3).
"""

from __future__ import annotations

from typing import Final, Literal, TypeAlias

HeavenlyStem: TypeAlias = Literal["갑", "을", "병", "정", "무", "기", "경", "신", "임", "계"]
EarthlyBranch: TypeAlias = Literal["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]
YinYang: TypeAlias = Literal["양", "음"]
FiveElement: TypeAlias = Literal["목", "화", "토", "금", "수"]
TenGod: TypeAlias = Literal["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]
#: 십신 차트에서 일간 자리 표기
DayMasterLabel: TypeAlias = Literal["일간"]

Gender: TypeAlias = Literal["male", "female"]
MALE: Final = "male"
FEMALE: Final = "female"
GENDERS: Final = (MALE, FEMALE)

#: 23:00~23:59(자시 전반) 출생을 어느 날로 볼지.
#:
#: - ``"midnight"`` — 자정에 날이 바뀝니다. 일주·시주 모두 그날 기준.
#: - ``"jasi"`` — 23시부터 다음 날입니다. 일주·시주 모두 다음 날 기준.
#: - ``"splitJasi"`` — 일주는 그날, 시주의 천간만 다음 날 일간으로 셉니다.
DayBoundary: TypeAlias = Literal["midnight", "jasi", "splitJasi"]
MIDNIGHT: Final = "midnight"
JASI: Final = "jasi"
SPLIT_JASI: Final = "splitJasi"
DAY_BOUNDARIES: Final = (MIDNIGHT, JASI, SPLIT_JASI)

DAY_MASTER_LABEL: Final = "일간"
