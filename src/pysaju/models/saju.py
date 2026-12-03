"""사주 계산 결과."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.models.gyeokguk import Gyeokguk
from pysaju.models.hidden_stems import HiddenStemChart, HiddenStemTenGodChart
from pysaju.models.luck import LuckPillarInfo
from pysaju.models.nayin import NayinChart
from pysaju.models.pillar import FourPillars
from pysaju.models.relations import Relation
from pysaju.models.spirits import Spirit
from pysaju.models.strength import DayMasterStrength, ElementCounts
from pysaju.models.ten_gods import TenGodChart
from pysaju.models.twelve_spirits import TwelveSpiritChart
from pysaju.models.twelve_stages import TwelveStageChart
from pysaju.models.yongsin import Yongsin
from pysaju.options import EarthlyBranch


@dataclass(frozen=True, slots=True)
class SajuResult(FourPillars):
    """사주팔자와 부가 정보.

    네 기둥(``year``·``month``·``day``·``hour``)은 :class:`Pillar` 이고, 각 기둥의
    한글·한자·오행·음양은 ``result.day.korean``·``.hanja``·``.element``·``.yin_yang`` 으로
    읽습니다. ``str(result)`` 는 ``"경진연주, 무인월주, 갑자일주, 갑자시주"`` 형식입니다.

    - ``ten_gods`` — 일간 기준 십신 차트
    - ``void_branches`` — 일주 기준 공망 지지 두 개
    - ``hidden_stems`` — 네 지지의 지장간(여기·중기·정기)
    - ``hidden_stem_ten_gods`` — 그 지장간 각각의 십신(일간 기준)
    - ``twelve_stages`` — 네 지지의 12운성(일간 기준, 양생음사·화토동법)
    - ``relations`` — 네 기둥 사이의 합·충·형·파·해(기본 관법)
    - ``twelve_spirits`` — 네 지지의 12신살(연지 기준)
    - ``spirits`` — 성립한 신살(괴강·천을귀인·양인·월덕·문창, 기본 관법)과 놓인 기둥
    - ``nayin`` — 네 기둥의 납음오행(해중금 …)
    - ``element_counts`` — 오행 분포(여덟 글자를 한 글자씩 센 기본)
    - ``strength`` — 일간의 강약(신강·신약, 득령·득지·득세 기본 관법)
    - ``gyeokguk`` — 월령으로 정한 격국(투출을 우선하는 기본 관법)
    - ``yongsin`` — 용신 후보(억부용신·조후용신, 기본 관법)
    - ``luck_pillars`` — 대운. 성별을 넘겼을 때만 있고, 아니면 ``None``
    """

    ten_gods: TenGodChart
    void_branches: tuple[EarthlyBranch, EarthlyBranch]
    hidden_stems: HiddenStemChart
    hidden_stem_ten_gods: HiddenStemTenGodChart
    twelve_stages: TwelveStageChart
    relations: tuple[Relation, ...]
    twelve_spirits: TwelveSpiritChart
    spirits: tuple[Spirit, ...]
    nayin: NayinChart
    element_counts: ElementCounts
    strength: DayMasterStrength
    gyeokguk: Gyeokguk
    yongsin: Yongsin
    luck_pillars: LuckPillarInfo | None = None


def require_saju(value: object, name: str = "saju") -> SajuResult:
    """``SajuResult`` 인스턴스인지 확인합니다."""
    if not isinstance(value, SajuResult):
        msg = f"{name}: SajuResult 가 와야 하는데 {type(value).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return value
