"""12운성(十二運星)."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.options import TwelveStage


@dataclass(frozen=True, slots=True)
class TwelveStageChart:
    """네 기둥 지지의 12운성 — 일간을 기준으로 연지·월지·일지·시지를 본 단계(봉법)."""

    year: TwelveStage
    month: TwelveStage
    day: TwelveStage
    hour: TwelveStage


@dataclass(frozen=True, slots=True)
class ThreePillarTwelveStageChart:
    """생시를 모를 때 세 기둥 지지의 12운성 — 일간을 기준으로 연지·월지·일지를 본 단계(봉법)."""

    year: TwelveStage
    month: TwelveStage
    day: TwelveStage
