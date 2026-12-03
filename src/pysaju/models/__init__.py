"""불변 결과 모델. 모든 클래스는 ``@dataclass(frozen=True, slots=True)`` 입니다."""

from __future__ import annotations

from pysaju.models.dates import LunarDate, SolarDate
from pysaju.models.gyeokguk import Gyeokguk, GyeokgukCandidate
from pysaju.models.hidden_stems import HiddenStemChart, HiddenStems, HiddenStemTenGodChart, HiddenStemTenGods
from pysaju.models.luck import DailyLuck, LuckPillar, LuckPillarInfo, MonthlyLuck, YearlyLuck
from pysaju.models.nayin import Nayin, NayinChart
from pysaju.models.pillar import ElementPair, FourPillars, Pillar, YinYangPair, require_pillar
from pysaju.models.relations import Relation
from pysaju.models.saju import SajuResult, require_saju
from pysaju.models.solar_term import SolarTerm
from pysaju.models.spirits import Spirit
from pysaju.models.strength import DayMasterStrength, ElementCounts, Reveal, Root
from pysaju.models.ten_gods import DayTenGodPair, TenGodChart, TenGodPair
from pysaju.models.true_solar_time import TrueSolarTime
from pysaju.models.twelve_spirits import TwelveSpiritChart
from pysaju.models.twelve_stages import TwelveStageChart
from pysaju.models.yongsin import BalanceYongsin, ClimateYongsin, Yongsin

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
    "LuckPillar",
    "LuckPillarInfo",
    "LunarDate",
    "MonthlyLuck",
    "Nayin",
    "NayinChart",
    "Pillar",
    "Relation",
    "Reveal",
    "Root",
    "SajuResult",
    "SolarDate",
    "SolarTerm",
    "Spirit",
    "TenGodChart",
    "TenGodPair",
    "TrueSolarTime",
    "TwelveSpiritChart",
    "TwelveStageChart",
    "YearlyLuck",
    "YinYangPair",
    "Yongsin",
    "require_pillar",
    "require_saju",
]
