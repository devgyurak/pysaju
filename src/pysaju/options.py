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
TwelveSpirit: TypeAlias = Literal[
    "겁살", "재살", "천살", "지살", "연살", "월살", "망신", "장성", "반안", "역마", "육해", "화개"
]  # fmt: skip
#: 신살 이름 — 12신살(:data:`TwelveSpirit`)과 다른 묶음입니다.
SpiritName: TypeAlias = Literal["괴강", "천을귀인", "양인", "월덕", "문창", "천덕", "월덕합", "천덕합", "금여"]
#: 삼재의 세 해 — 들어오는 해·머무는 해·나가는 해
ThreeDisasterStage: TypeAlias = Literal["들삼재", "눌삼재", "날삼재"]
#: 납음오행의 이름 서른 — 해중금·노중화 …
NayinName: TypeAlias = Literal[
    "해중금", "노중화", "대림목", "노방토", "검봉금", "산두화", "간하수", "성두토", "백랍금", "양류목",
    "천중수", "옥상토", "벽력화", "송백목", "장류수", "사중금", "산하화", "평지목", "벽상토", "금박금",
    "복등화", "천하수", "대역토", "차천금", "상자목", "대계수", "사중토", "천상화", "석류목", "대해수",
]  # fmt: skip
#: 격국 이름 — 건록격·양인격·월겁격과 월령 지장간의 십신으로 정하는 여덟 격
GyeokgukName: TypeAlias = Literal[
    "건록격", "양인격", "월겁격", "식신격", "상관격", "편재격", "정재격", "편관격", "정관격", "편인격", "정인격"
]  # fmt: skip
#: 억부용신이 가리키는 십신 묶음 — 일간의 힘을 빼는 식상·재성·관성, 일간을 돕는 인성·비겁
YongsinGroup: TypeAlias = Literal["식상", "재성", "관성", "인성", "비겁"]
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

#: 신살을 어느 기둥을 기준으로 볼지 — 두 함수가 같은 값을 쓰지만 기준 글자와 기본값이 다릅니다.
#:
#: - 12신살(:func:`~pysaju.get_twelve_spirit_chart`) — 기준 **지지**. ``"year"``(연지, 「오행정기」 가 해나 태어난
#:   사람을 기준으로 적는 방식, 기본값)·``"day"``(일지, 현대 실무에서 함께 봄).
#: - 신살(:func:`~pysaju.find_spirits`) — 천을귀인·양인·문창·금여의 기준 **천간**. ``"day"``(일간, 기본값)·
#:   ``"year"``(연간, 연지는 자리로 세지 않음).
SpiritBase: TypeAlias = Literal["year", "day"]
SPIRIT_BASE_YEAR: Final = "year"
SPIRIT_BASE_DAY: Final = "day"
SPIRIT_BASES: Final = (SPIRIT_BASE_YEAR, SPIRIT_BASE_DAY)

#: 천을귀인에서 경(庚) 일간의 귀인을 어디에 둘지.
#:
#: - ``"ox_goat"`` — 축·미(소·양). 「甲戊庚牛羊」 — 「삼명통회」·「오행정기」·「성학대성」 이 같고 기본값입니다.
#: - ``"horse_tiger"`` — 인·오(말·범). 「庚辛逢馬虎」 — 신(辛)과 같은 자리로 읽는 이문입니다.
NobleGeng: TypeAlias = Literal["ox_goat", "horse_tiger"]
NOBLE_GENG_OX_GOAT: Final = "ox_goat"
NOBLE_GENG_HORSE_TIGER: Final = "horse_tiger"
NOBLE_GENG_RULES: Final = (NOBLE_GENG_OX_GOAT, NOBLE_GENG_HORSE_TIGER)

#: 문창에서 신(辛) 일간의 문창을 어디에 둘지.
#:
#: - ``"dog"`` — 술(개). 「성학대성」 論文昌 의 「庚猪辛戌」 와 주의 「獨辛不以生而以戌為文昌」 — 기본값입니다.
#: - ``"rat"`` — 자(쥐). 널리 쓰이는 통용 표의 자리이고, 읽은 문헌에서 근거를 찾지 못한 통설입니다(같은 주는
#:   「子丑地下」 라며 자를 뺍니다). 다른 만세력과 맞춰 볼 때 씁니다.
LiteraryXin: TypeAlias = Literal["dog", "rat"]
LITERARY_XIN_DOG: Final = "dog"
LITERARY_XIN_RAT: Final = "rat"
LITERARY_XIN_RULES: Final = (LITERARY_XIN_DOG, LITERARY_XIN_RAT)

#: 양인을 어느 천간에 둘지.
#:
#: - ``"yang"`` — 양간(갑·병·무·경·임)만. 「연해자평」 의 「甲丙戊庚壬五阳有刃，乙丁己辛癸五阴无刃」 이고 기본값입니다.
#: - ``"all"`` — 음간도 건록 앞 한 칸(을 진, 정·기 미, 신 술, 계 축). 「삼명통회」 의 「祿前一辰」 을 열 간에 씁니다.
BladeRule: TypeAlias = Literal["yang", "all"]
BLADE_YANG: Final = "yang"
BLADE_ALL: Final = "all"
BLADE_RULES: Final = (BLADE_YANG, BLADE_ALL)

DAY_MASTER_LABEL: Final = "일간"

#: 격국을 월령 지장간의 어느 천간에서 고를지.
#:
#: - ``"revealed"`` — 천간에 드러난 지장간(투출)이 있으면 그것을, 없으면 정기를 씁니다. 기본값입니다.
#: - ``"main"`` — 투출을 보지 않고 늘 정기를 씁니다.
GyeokgukSource: TypeAlias = Literal["revealed", "main"]
GYEOKGUK_REVEALED: Final = "revealed"
GYEOKGUK_MAIN: Final = "main"
GYEOKGUK_SOURCES: Final = (GYEOKGUK_REVEALED, GYEOKGUK_MAIN)
#: 격국을 무엇으로 정했는지 — 월지가 일간의 건록 자리(``"prosperity"``)·양인 자리(``"blade"``)이거나, 월령 지장간의
#: 투출(``"revealed"``)·정기(``"main"``)입니다.
GyeokgukReason: TypeAlias = Literal["prosperity", "blade", "revealed", "main"]

#: 오행을 몇 글자로 셀지.
#:
#: - ``"characters"`` — 여덟 글자(천간 넷의 오행, 지지 넷의 오행)를 한 글자씩. 기본값입니다.
#: - ``"hidden_stems"`` — 천간 넷과 네 지지의 지장간 천간 전부(여기·중기·정기)를 한 글자씩.
ElementBasis: TypeAlias = Literal["characters", "hidden_stems"]
ELEMENT_BASIS_CHARACTERS: Final = "characters"
ELEMENT_BASIS_HIDDEN_STEMS: Final = "hidden_stems"
ELEMENT_BASES: Final = (ELEMENT_BASIS_CHARACTERS, ELEMENT_BASIS_HIDDEN_STEMS)

#: 일간의 강약(신강·신약)을 어떻게 가를지.
#:
#: - ``"gains"`` — 득령·득지·득세 가운데 둘 이상 얻으면 신강. 기본값입니다.
#: - ``"majority"`` — 일간을 뺀 일곱 글자(천간 셋·지지 넷) 가운데 일간을 돕는 글자가 넷 이상이면 신강.
StrengthMethod: TypeAlias = Literal["gains", "majority"]
STRENGTH_GAINS: Final = "gains"
STRENGTH_MAJORITY: Final = "majority"
STRENGTH_METHODS: Final = (STRENGTH_GAINS, STRENGTH_MAJORITY)
#: 소운(小運)을 어디서 시작할지 — 「삼명통회」 권2 論小運 이 함께 적은 두 법.
#:
#: - ``"hour"`` — 시주에서 시작해 대운과 같은 방향으로 한 해 한 칸(醉醒子 의 법). 1세가 시주의 다음(순행) 또는
#:   앞(역행) 간지입니다. 기본값입니다(이 라이브러리의 정책).
#: - ``"fixed"`` — 남자는 병인에서 순행, 여자는 임신에서 역행(「男起丙寅順行女起壬申逆行」). 1세가 병인·임신입니다. 책이
#:   「一定而不可易」 로 주로 세우는 법입니다.
SmallLuckMethod: TypeAlias = Literal["hour", "fixed"]
SMALL_LUCK_HOUR: Final = "hour"
SMALL_LUCK_FIXED: Final = "fixed"
SMALL_LUCK_METHODS: Final = (SMALL_LUCK_HOUR, SMALL_LUCK_FIXED)
#: 일간의 강약 — 신강(身強)·신약(身弱)
DayMasterLevel: TypeAlias = Literal["신강", "신약"]
#: 지장간이 놓인 자리 — 정기(본기)·중기·여기
HiddenSlot: TypeAlias = Literal["main", "middle", "initial"]

#: 합·충·형·파·해 관계의 종류. :data:`RELATION_KINDS` 의 순서가 :func:`~pysaju.find_relations` 의 출력 순서입니다.
RelationKind: TypeAlias = Literal["천간합", "천간충", "육합", "삼합", "반합", "방합", "충", "형", "파", "해"]
RELATION_STEM_COMBINATION: Final = "천간합"
RELATION_STEM_CLASH: Final = "천간충"
RELATION_SIX_COMBINATION: Final = "육합"
RELATION_THREE_COMBINATION: Final = "삼합"
RELATION_HALF_COMBINATION: Final = "반합"
RELATION_DIRECTIONAL_COMBINATION: Final = "방합"
RELATION_CLASH: Final = "충"
RELATION_PUNISHMENT: Final = "형"
RELATION_BREAK: Final = "파"
RELATION_HARM: Final = "해"
RELATION_KINDS: Final = (
    RELATION_STEM_COMBINATION,
    RELATION_STEM_CLASH,
    RELATION_SIX_COMBINATION,
    RELATION_THREE_COMBINATION,
    RELATION_HALF_COMBINATION,
    RELATION_DIRECTIONAL_COMBINATION,
    RELATION_CLASH,
    RELATION_PUNISHMENT,
    RELATION_BREAK,
    RELATION_HARM,
)

#: 삼합의 두 글자(반합)를 어디까지 낼지.
#:
#: - ``"cardinal"`` — 왕지(자·오·묘·유)가 낀 두 글자만(신자·자진·해묘·묘미 …).
#: - ``"any"`` — 생지와 묘지만 있는 두 글자(신진·해미·인술·사축)까지.
#: - ``"off"`` — 반합을 내지 않습니다.
HalfCombinationRule: TypeAlias = Literal["cardinal", "any", "off"]
HALF_CARDINAL: Final = "cardinal"
HALF_ANY: Final = "any"
HALF_OFF: Final = "off"
HALF_COMBINATION_RULES: Final = (HALF_CARDINAL, HALF_ANY, HALF_OFF)

#: 인사신·축술미의 형을 언제 낼지.
#:
#: - ``"pair"`` — 두 글자만 있어도 형이고, 세 글자가 다 모이면 세 글자 형을 하나 더 냅니다.
#: - ``"triple"`` — 세 글자가 다 모였을 때만 세 글자 형을 냅니다(두 글자 형은 내지 않음).
#:
#: 자묘 상형과 자형(진진·오오·유유·해해)은 본래 두 글자라 이 값과 상관없습니다.
PunishmentRule: TypeAlias = Literal["pair", "triple"]
PUNISHMENT_PAIR: Final = "pair"
PUNISHMENT_TRIPLE: Final = "triple"
PUNISHMENT_RULES: Final = (PUNISHMENT_PAIR, PUNISHMENT_TRIPLE)

#: 네 기둥의 위치 표기 — :func:`~pysaju.find_relations` 의 ``members`` 에 이 이름으로 나옵니다. 내부용이라 공개
#: API(``__all__``)에는 두지 않습니다 — 사용자 문서는 네 이름을 글로 적습니다.
PILLAR_POSITIONS: Final = ("year", "month", "day", "hour")
