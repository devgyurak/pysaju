"""용신(用神) 후보 — 억부용신과 조후용신."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.options import DayMasterLevel, FiveElement, HeavenlyStem, StrengthMethod, YongsinGroup


@dataclass(frozen=True, slots=True)
class BalanceYongsin:
    """억부용신(抑扶用神) 후보 — 일간이 강하면 누르고 약하면 돕는 오행.

    - ``level`` — 일간의 강약(``"신강"``·``"신약"``)
    - ``groups`` — 후보 십신 묶음. 신강이면 ``("식상", "재성", "관성")``(일간의 힘을 빼는 쪽), 신약이면
      ``("인성", "비겁")``(일간을 돕는 쪽)
    - ``elements`` — ``groups`` 와 짝이 맞는 오행(일간 오행에서 상생·상극으로 구함)
    - ``method`` — 강약을 가른 방법(``"gains"``·``"majority"``). 같은 원국이 방법에 따라 반대 후보가 될 수 있어,
      결과를 직렬화해 넘겨도 어느 관법에서 나왔는지 따라갈 수 있게 남깁니다
    """

    level: DayMasterLevel
    groups: tuple[YongsinGroup, ...]
    elements: tuple[FiveElement, ...]
    method: StrengthMethod = "gains"


@dataclass(frozen=True, slots=True)
class ClimateYongsin:
    """조후용신(調候用神) 후보 — 「궁통보감」 의 일간·월별 대목이 용신으로 든 천간(보조·조건부 제외).

    - ``stems`` — 책에 나온 순서의 천간. 빈 튜플은 「용신 없음」 이 아니라 「표에서 읽어 낼 수 없음」(지금 표에는 없음)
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


@dataclass(frozen=True, slots=True)
class ThreePillarYongsin:
    """생시를 모를 때의 용신 후보.

    - ``balance`` — 억부용신. 강약을 세 기둥만으로 가르지 않으므로 늘 ``None`` 인 프로퍼티(판정 보류) — 시주로 가른
      후보를 넣을 수 없습니다
    - ``climate`` — 조후용신. 일간·월지로 정하므로 네 기둥과 같은 후보이고, ``revealed`` 만 알려진 세 천간에서 찾습니다
    """

    climate: ClimateYongsin

    @property
    def balance(self) -> None:
        """억부용신 — 강약을 세 기둥만으로 가르지 않아 늘 ``None``(판정 보류)."""
        return None
