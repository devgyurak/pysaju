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
TwelveStage: TypeAlias = Literal["장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양"]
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

#: 12운성에서 음간을 어느 방향으로 셀지.
#:
#: - ``"reverse"`` — 양생음사(陽生陰死). 음간은 자기 장생지에서 지지를 거꾸로 셉니다.
#: - ``"same"`` — 음양동생(陰陽同生). 음간도 짝 양간(을→갑, 정→병 …)의 장생지에서 순서대로 셉니다.
YinDirection: TypeAlias = Literal["reverse", "same"]
YIN_REVERSE: Final = "reverse"
YIN_SAME: Final = "same"
YIN_DIRECTIONS: Final = (YIN_REVERSE, YIN_SAME)

#: 12운성에서 토(무·기)를 어느 오행에 붙여 셀지.
#:
#: - ``"fire"`` — 화토동법(火土同法). 무는 병, 기는 정의 장생지를 씁니다.
#: - ``"water"`` — 수토동법(水土同法). 무는 임, 기는 계의 장생지를 씁니다.
EarthFollows: TypeAlias = Literal["fire", "water"]
EARTH_FOLLOWS_FIRE: Final = "fire"
EARTH_FOLLOWS_WATER: Final = "water"
EARTH_FOLLOWS_RULES: Final = (EARTH_FOLLOWS_FIRE, EARTH_FOLLOWS_WATER)

DAY_MASTER_LABEL: Final = "일간"
