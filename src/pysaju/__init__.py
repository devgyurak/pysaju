"""사주팔자·음양력 변환·24절기·십신·지장간·대운·공망 계산 라이브러리.

>>> from pysaju import calculate_four_pillars
>>> str(calculate_four_pillars(1992, 10, 24, 5, 30))
'임신연주, 경술월주, 계유일주, 을묘시주'
"""

from __future__ import annotations

from pysaju._compat import ensure_supported_python

ensure_supported_python()

# 버전 가드가 먼저 돌아야 하므로 아래 import 는 가드 뒤에 둡니다.
from pysaju._version import __version__
from pysaju.astro.solar_terms import (
    SOLAR_TERM_NAMES,
    SOLAR_TERM_NAMES_HANJA,
    get_solar_term,
    get_solar_terms_of_year,
)
from pysaju.astro.sun import apparent_solar_longitude, equation_of_time_minutes
from pysaju.constants import (
    DEFAULT_LONGITUDE,
    EARTHLY_BRANCHES,
    EARTHLY_BRANCHES_HANJA,
    FIVE_ELEMENTS,
    HEAVENLY_STEMS,
    HEAVENLY_STEMS_HANJA,
    TEN_GOD_HANJA,
    YIN_YANG,
)
from pysaju.elements import (
    get_earthly_branch_element,
    get_earthly_branch_yin_yang,
    get_heavenly_stem_element,
    get_heavenly_stem_yin_yang,
)
from pysaju.exceptions import InvalidInputError, PysajuError
from pysaju.features.hidden_stems import get_hidden_stem_ten_gods, get_hidden_stems
from pysaju.features.luck_pillars import get_luck_pillars
from pysaju.features.ten_gods import get_branch_ten_god, get_ten_god, get_ten_god_chart
from pysaju.features.void_branches import get_void_branches
from pysaju.lunar.calendar_table import LUNAR_MAX_YEAR, LUNAR_MIN_YEAR
from pysaju.lunar.convert import is_valid_solar_date, lunar_to_solar, solar_to_lunar
from pysaju.models import (
    DayTenGodPair,
    ElementPair,
    FourPillars,
    HiddenStemChart,
    HiddenStems,
    HiddenStemTenGodChart,
    HiddenStemTenGods,
    LuckPillar,
    LuckPillarInfo,
    LunarDate,
    Pillar,
    SajuResult,
    SolarDate,
    SolarTerm,
    TenGodChart,
    TenGodPair,
    TrueSolarTime,
    YinYangPair,
)
from pysaju.options import (
    FEMALE,
    JASI,
    MALE,
    MIDNIGHT,
    SPLIT_JASI,
    DayBoundary,
    EarthlyBranch,
    FiveElement,
    Gender,
    HeavenlyStem,
    TenGod,
    YinYang,
)
from pysaju.saju import calculate_four_pillars, four_pillars_to_string

__all__ = [
    "DEFAULT_LONGITUDE",
    "EARTHLY_BRANCHES",
    "EARTHLY_BRANCHES_HANJA",
    "FEMALE",
    "FIVE_ELEMENTS",
    "HEAVENLY_STEMS",
    "HEAVENLY_STEMS_HANJA",
    "JASI",
    "LUNAR_MAX_YEAR",
    "LUNAR_MIN_YEAR",
    "MALE",
    "MIDNIGHT",
    "SOLAR_TERM_NAMES",
    "SOLAR_TERM_NAMES_HANJA",
    "SPLIT_JASI",
    "TEN_GOD_HANJA",
    "YIN_YANG",
    "DayBoundary",
    "DayTenGodPair",
    "EarthlyBranch",
    "ElementPair",
    "FiveElement",
    "FourPillars",
    "Gender",
    "HeavenlyStem",
    "HiddenStemChart",
    "HiddenStemTenGodChart",
    "HiddenStemTenGods",
    "HiddenStems",
    "InvalidInputError",
    "LuckPillar",
    "LuckPillarInfo",
    "LunarDate",
    "Pillar",
    "PysajuError",
    "SajuResult",
    "SolarDate",
    "SolarTerm",
    "TenGod",
    "TenGodChart",
    "TenGodPair",
    "TrueSolarTime",
    "YinYang",
    "YinYangPair",
    "__version__",
    "apparent_solar_longitude",
    "calculate_four_pillars",
    "equation_of_time_minutes",
    "four_pillars_to_string",
    "get_branch_ten_god",
    "get_earthly_branch_element",
    "get_earthly_branch_yin_yang",
    "get_heavenly_stem_element",
    "get_heavenly_stem_yin_yang",
    "get_hidden_stem_ten_gods",
    "get_hidden_stems",
    "get_luck_pillars",
    "get_solar_term",
    "get_solar_terms_of_year",
    "get_ten_god",
    "get_ten_god_chart",
    "get_void_branches",
    "is_valid_solar_date",
    "lunar_to_solar",
    "solar_to_lunar",
]
