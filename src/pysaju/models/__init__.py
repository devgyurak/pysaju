"""불변 결과 모델. 모든 클래스는 ``@dataclass(frozen=True, slots=True)`` 입니다."""

from __future__ import annotations

from pysaju.models.dates import LunarDate, SolarDate
from pysaju.models.gyeokguk import Gyeokguk, GyeokgukCandidate
from pysaju.models.hidden_stems import (
    HiddenStemChart,
    HiddenStems,
    HiddenStemTenGodChart,
    HiddenStemTenGods,
    ThreePillarHiddenStemChart,
    ThreePillarHiddenStemTenGodChart,
)
from pysaju.models.luck import (
    DailyLuck,
    LuckPillar,
    LuckPillarInfo,
    LuckPillarOrder,
    MonthlyLuck,
    SmallLuck,
    YearlyLuck,
)
from pysaju.models.nayin import Nayin, NayinChart, ThreePillarNayinChart
from pysaju.models.pillar import (
    ElementPair,
    FourPillars,
    Pillar,
    ThreePillars,
    YinYangPair,
    labeled_pillars,
    require_pillar,
    require_pillars,
)
from pysaju.models.relations import Relation
from pysaju.models.saju import SajuResult, ThreePillarsResult, require_saju_or_three_pillars
from pysaju.models.serialization import JsonValue, to_json, to_json_dict
from pysaju.models.solar_term import SolarTerm
from pysaju.models.spirits import Spirit
from pysaju.models.strength import DayMasterStrength, ElementCounts, Reveal, Root
from pysaju.models.ten_gods import DayTenGodPair, TenGodChart, TenGodPair, ThreePillarTenGodChart
from pysaju.models.true_solar_time import TrueSolarTime
from pysaju.models.twelve_spirits import ThreePillarTwelveSpiritChart, TwelveSpiritChart
from pysaju.models.twelve_stages import ThreePillarTwelveStageChart, TwelveStageChart
from pysaju.models.yongsin import BalanceYongsin, ClimateYongsin, ThreePillarYongsin, Yongsin

__all__ = [
    "BalanceYongsin",
    "ClimateYongsin",
    "DailyLuck",
    "DayMasterStrength",
    "DayTenGodPair",
    "ElementCounts",
    "ElementPair",
    "FourPillars",
    "Gyeokguk",
    "GyeokgukCandidate",
    "HiddenStemChart",
    "HiddenStemTenGodChart",
    "HiddenStemTenGods",
    "HiddenStems",
    "JsonValue",
    "LuckPillar",
    "LuckPillarInfo",
    "LuckPillarOrder",
    "LunarDate",
    "MonthlyLuck",
    "Nayin",
    "NayinChart",
    "Pillar",
    "Relation",
    "Reveal",
    "Root",
    "SajuResult",
    "SmallLuck",
    "SolarDate",
    "SolarTerm",
    "Spirit",
    "TenGodChart",
    "TenGodPair",
    "ThreePillarHiddenStemChart",
    "ThreePillarHiddenStemTenGodChart",
    "ThreePillarNayinChart",
    "ThreePillarTenGodChart",
    "ThreePillarTwelveSpiritChart",
    "ThreePillarTwelveStageChart",
    "ThreePillarYongsin",
    "ThreePillars",
    "ThreePillarsResult",
    "TrueSolarTime",
    "TwelveSpiritChart",
    "TwelveStageChart",
    "YearlyLuck",
    "YinYangPair",
    "Yongsin",
    "labeled_pillars",
    "require_pillar",
    "require_pillars",
    "require_saju_or_three_pillars",
    "to_json",
    "to_json_dict",
]
