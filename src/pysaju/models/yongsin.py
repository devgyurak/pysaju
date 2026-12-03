"""용신(用神) 후보 — 억부용신과 조후용신."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.options import DayMasterLevel, FiveElement, HeavenlyStem, YongsinGroup


@dataclass(frozen=True, slots=True)
class BalanceYongsin:
    """억부용신(抑扶用神) 후보 — 일간이 강하면 누르고 약하면 돕는 오행.

    - ``level`` — 일간의 강약(``"신강"``·``"신약"``)
    - ``groups`` — 후보 십신 묶음. 신강이면 ``("식상", "재성", "관성")``(일간의 힘을 빼는 쪽), 신약이면
      ``("인성", "비겁")``(일간을 돕는 쪽)
    - ``elements`` — ``groups`` 와 짝이 맞는 오행(일간 오행에서 상생·상극으로 구함)
    """

    level: DayMasterLevel
    groups: tuple[YongsinGroup, ...]
    elements: tuple[FiveElement, ...]


@dataclass(frozen=True, slots=True)
class ClimateYongsin:
    """조후용신(調候用神) 후보 — 「궁통보감」 의 일간·월별 대목이 용신으로 든 천간(보조·조건부 제외).

    - ``stems`` — 책에 나온 순서의 천간. 일반 용신으로 읽을 수 있는 대목이 없는 칸(정화 酉월·子월)은 빈 튜플
    - ``elements`` — ``stems`` 의 오행을 처음 나온 순서로, 겹치지 않게
    - ``revealed`` — ``stems`` 가운데 원국의 네 천간에 놓인 것(책의 순서대로)
    - ``from_season_lead`` — 그 달의 글이 아니라 계절 단위 개요에서 옮긴 칸인지
    """

    stems: tuple[HeavenlyStem, ...]
    elements: tuple[FiveElement, ...]
    revealed: tuple[HeavenlyStem, ...]
    from_season_lead: bool


@dataclass(frozen=True, slots=True)
class Yongsin:
    """용신 후보 모음 — 억부용신과 조후용신. 어느 쪽을 취할지는 정하지 않습니다."""

    balance: BalanceYongsin
    climate: ClimateYongsin
