"""사주 계산 결과."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.models.gyeokguk import Gyeokguk
from pysaju.models.hidden_stems import (
    HiddenStemChart,
    HiddenStemTenGodChart,
    ThreePillarHiddenStemChart,
    ThreePillarHiddenStemTenGodChart,
)
from pysaju.models.luck import LuckPillarInfo, LuckPillarOrder
from pysaju.models.nayin import NayinChart, ThreePillarNayinChart
from pysaju.models.palaces import myeonggung_of, taiwon_of
from pysaju.models.pillar import FourPillars, Pillar, ThreePillars
from pysaju.models.relations import Relation
from pysaju.models.spirits import Spirit
from pysaju.models.strength import DayMasterStrength, ElementCounts
from pysaju.models.ten_gods import TenGodChart, ThreePillarTenGodChart
from pysaju.models.twelve_spirits import ThreePillarTwelveSpiritChart, TwelveSpiritChart
from pysaju.models.twelve_stages import ThreePillarTwelveStageChart, TwelveStageChart
from pysaju.models.yongsin import ThreePillarYongsin, Yongsin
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
    - ``spirits`` — 성립한 신살(괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여, 기본 관법)과 놓인 기둥
    - ``nayin`` — 네 기둥의 납음오행(해중금 …)
    - ``element_counts`` — 오행 분포(여덟 글자를 한 글자씩 센 기본)
    - ``strength`` — 일간의 강약(신강·신약, 득령·득지·득세 기본 관법)
    - ``gyeokguk`` — 월령으로 정한 격국(투출을 우선하는 기본 관법)
    - ``yongsin`` — 용신 후보(억부용신·조후용신, 기본 관법)
    - ``luck_pillars`` — 대운. 성별을 넘겼을 때만 있고, 아니면 ``None``

    태원(``taiwon``)과 명궁(``myeonggung``)은 필드가 아니라 네 기둥에서 바로 계산하는 프로퍼티입니다 — 생성자 인자가
    늘지 않아, 앞선 버전처럼 위치 인자로 만든 결과도 그대로 맞습니다.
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

    @property
    def taiwon(self) -> Pillar:
        """태원 — 월간의 다음 천간, 월지에서 세 칸 뒤 지지(:func:`~pysaju.get_taiwon`)."""
        return taiwon_of(self.month)

    @property
    def myeonggung(self) -> Pillar:
        """명궁 — 월지·시지로 지지, 연간의 오호둔으로 천간(「삼명통회」 論坐命宫, :func:`~pysaju.get_myeonggung`)."""
        return myeonggung_of(self.year.stem_index, self.month.branch_index, self.hour.branch_index)


@dataclass(frozen=True, slots=True)
class ThreePillarsResult(ThreePillars):
    """생시를 모를 때의 사주 — 연주·월주·일주와, 세 기둥만으로 구할 수 있는 부가 정보.

    ``hour`` 는 ``None``, ``pillars`` 는 연·월·일 세 기둥, ``str(result)`` 는 ``"정묘연주, 계묘월주, 병진일주"``
    형식입니다. 시주를 임의의 시각으로 채우지 않습니다.

    ``None`` 과 빈 튜플은 뜻이 다릅니다. ``None`` 은 **판정 보류**(시주 없이는 정하지 않음)이고, 빈 튜플은 **알려진 세
    기둥에서 해당하는 것이 없음**입니다 — 시주가 있었다면 생겼을 관계·신살은 빈 튜플에 담기지 않습니다.

    - ``ten_gods``·``hidden_stems``·``hidden_stem_ten_gods``·``twelve_stages``·``twelve_spirits``·``nayin`` —
      연·월·일 세 자리의 값(:class:`SajuResult` 와 같은 기본 관법)
    - ``void_branches`` — 일주 기준 공망 지지 두 개(네 기둥과 같음)
    - ``relations``·``spirits`` — 세 기둥 안에서 성립한 것과 그 위치. 세 기둥의 반합은 시지에 따라 삼합이 될 수 있습니다
    - ``element_counts`` — 여섯 글자를 센 오행 분포(합계 6)
    - ``strength`` — 일간의 강약. 필드가 아니라 늘 ``None`` 인 프로퍼티(판정 보류) — 시주가 든 강약을 넣을 수 없습니다
    - ``gyeokguk`` — 일간·월지만으로 정하는 건록격·양인격일 때만 :class:`Gyeokguk`, 그 밖은 ``None``(투출을 볼 시간이
      빠짐)
    - ``yongsin`` — 억부용신은 ``None``, 조후용신은 일간·월지로 정한 후보(드러난 것은 세 천간에서)
    - ``taiwon`` — 태원. 월주만으로 정하므로 네 기둥과 같습니다(프로퍼티)
    - ``myeonggung`` — 명궁. 늘 ``None`` 인 프로퍼티(판정 보류) — 시지가 있어야 정해집니다
    - ``luck_pillars`` — 대운의 방향과 간지 순서(:class:`LuckPillarOrder`). 성별을 넘겼을 때만 있고, 시작 나이와 교운
      순간은 담지 않습니다
    """

    ten_gods: ThreePillarTenGodChart
    void_branches: tuple[EarthlyBranch, EarthlyBranch]
    hidden_stems: ThreePillarHiddenStemChart
    hidden_stem_ten_gods: ThreePillarHiddenStemTenGodChart
    twelve_stages: ThreePillarTwelveStageChart
    relations: tuple[Relation, ...]
    twelve_spirits: ThreePillarTwelveSpiritChart
    spirits: tuple[Spirit, ...]
    nayin: ThreePillarNayinChart
    element_counts: ElementCounts
    gyeokguk: Gyeokguk | None
    yongsin: ThreePillarYongsin
    luck_pillars: LuckPillarOrder | None = None

    @property
    def taiwon(self) -> Pillar:
        """태원 — 월주만으로 정하므로 네 기둥과 같습니다(:func:`~pysaju.get_taiwon`)."""
        return taiwon_of(self.month)

    @property
    def strength(self) -> None:
        """일간의 강약 — 여섯 글자용 기준을 따로 두지 않아 늘 ``None``(판정 보류)."""
        return None

    @property
    def myeonggung(self) -> None:
        """명궁 — 난 시진으로 정하므로 생시를 모르면 늘 ``None``(판정 보류)."""
        return None


def require_saju_or_three_pillars(value: object, name: str = "saju") -> SajuResult | ThreePillarsResult:
    """``SajuResult`` 또는 ``ThreePillarsResult`` 인스턴스인지 확인합니다."""
    if not isinstance(value, SajuResult | ThreePillarsResult):
        msg = f"{name}: SajuResult 또는 ThreePillarsResult 가 와야 하는데 {type(value).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return value
