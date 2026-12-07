"""대운(大運)·세운(歲運)·월운(月運)·일운(日運)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise

from pysaju._validation import require_aware_datetime
from pysaju.exceptions import InvalidInputError
from pysaju.models.dates import SolarDate
from pysaju.models.pillar import Pillar
from pysaju.models.solar_term import SolarTerm
from pysaju.models.ten_gods import TenGodPair
from pysaju.options import SmallLuckMethod


@dataclass(frozen=True, slots=True)
class LuckPillar:
    """대운 한 칸 — 시작 나이, 간지, 교운 순간.

    ``start`` 는 이 대운이 시작하는 순간(UTC 기준의 aware ``datetime``)입니다. 출생부터 절입까지의 시간을
    사흘 = 한 해(365.2425일)의 비율로 늘려 출생 순간에 더하고, 다음 대운부터는 10년(3,652.425일)씩 더합니다.
    ``age`` 는 그 시점을 반올림한 나이(최소 1)라 ``start`` 와 반년까지, 절입 직전·직후 출생이면 1년 가까이
    어긋납니다(교운은 생후 며칠인데 대운수는 1로 올림). 시간대가 없는 ``start`` 는 어느 순간인지 알 수 없어
    ``TypeError`` 입니다.
    """

    age: int
    pillar: Pillar
    start: datetime

    def __post_init__(self) -> None:
        require_aware_datetime(self.start, "start")

    @property
    def korean(self) -> str:
        """간지 한글 표기(예: ``"갑자"``)."""
        return self.pillar.korean


@dataclass(frozen=True, slots=True)
class LuckPillarInfo:
    """대운 전체.

    - ``forward`` — 순행이면 참, 역행이면 거짓.
    - ``start_age`` — 대운수(첫 대운이 시작하는 나이, 반올림).
    - ``start_years``·``start_months``·``start_days`` — 반올림 전의 시작 시점을 3일=1년,
      1일=4개월, 1개월=30일로 환산한 연·월·일.
    - ``pillars`` — :class:`LuckPillar` 의 튜플(아니면 ``TypeError``). 교운 순간(``start``)이 앞선 것부터 차례로
      와야 합니다(아니면 :class:`~pysaju.exceptions.InvalidInputError`) — 세운·월운이 이 순서를 믿고 걸린 대운을
      찾습니다.
    """

    forward: bool
    start_age: int
    start_years: int
    start_months: int
    start_days: int
    pillars: tuple[LuckPillar, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.pillars, tuple) or not all(isinstance(p, LuckPillar) for p in self.pillars):
            msg = f"pillars: LuckPillar 의 tuple 이 와야 합니다 (받은 값 {self.pillars!r})"
            raise TypeError(msg)
        starts = [p.start for p in self.pillars]
        if any(later <= earlier for earlier, later in pairwise(starts)):
            msg = "pillars: 교운 순간(start)이 앞선 대운부터 차례로 와야 합니다"
            raise InvalidInputError(msg)


@dataclass(frozen=True, slots=True)
class LuckPillarOrder:
    """생시를 모를 때의 대운 — 방향과 간지 순서만.

    - ``forward`` — 순행이면 참, 역행이면 거짓(연간의 음양과 성별로 정함)
    - ``pillars`` — 월주 다음(순행) 또는 앞(역행) 간지부터 차례로 :class:`Pillar` 의 튜플(아니면 ``TypeError``)

    대운수(시작 나이)·시작 연월일수·교운 순간은 출생 순간부터 절입까지의 시간으로 정하므로 생시 없이는 정해지지
    않아 담지 않습니다.
    """

    forward: bool
    pillars: tuple[Pillar, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.pillars, tuple) or not all(isinstance(p, Pillar) for p in self.pillars):
            msg = f"pillars: Pillar 의 tuple 이 와야 합니다 (받은 값 {self.pillars!r})"
            raise TypeError(msg)


@dataclass(frozen=True, slots=True)
class YearlyLuck:
    """세운(歲運) — 사주 연도 하나의 운.

    - ``year`` — 사주 연도(그해 입춘부터 다음 해 입춘 전까지)
    - ``pillar`` — 그해의 간지(연주와 같음)
    - ``ten_gods`` — 일간 기준 십신(지지는 본기)
    - ``start``·``end`` — 그해 입춘과 다음 해 입춘의 절입 순간(UTC). ``start`` 는 포함, ``end`` 는 제외입니다.
    - ``luck_pillar`` — ``start`` 순간에 걸린 대운. 대운이 없거나(성별 없이 만든 사주) 첫 대운 전이거나 대운
      목록이 끝난 뒤면 ``None``
    """

    year: int
    pillar: Pillar
    ten_gods: TenGodPair
    start: datetime
    end: datetime
    luck_pillar: LuckPillar | None

    @property
    def korean(self) -> str:
        """간지 한글 표기(예: ``"병오"``)."""
        return self.pillar.korean


@dataclass(frozen=True, slots=True)
class MonthlyLuck:
    """월운(月運) — 세운 안의 절기 달 하나의 운.

    - ``year`` — 이 달이 든 세운의 사주 연도(축월도 그 세운의 연도입니다)
    - ``month`` — 절기 달 번호(1 = 인월 … 12 = 축월)
    - ``pillar`` — 그 달의 간지(월주와 같음, 오호둔)
    - ``ten_gods`` — 일간 기준 십신(지지는 본기)
    - ``term`` — 그 달을 여는 절(節). 인월은 입춘, 축월은 다음 양력 해의 소한입니다. ``term.date`` 가 시작(포함)
    - ``end`` — 다음 달을 여는 절의 절입 순간(UTC, 제외). 축월의 끝은 다음 해 입춘(= 세운의 ``end``)입니다.
    - ``luck_pillar`` — ``term.date`` 순간에 걸린 대운(없으면 ``None``, :class:`YearlyLuck` 과 같은 규칙)
    """

    year: int
    month: int
    pillar: Pillar
    ten_gods: TenGodPair
    term: SolarTerm
    end: datetime
    luck_pillar: LuckPillar | None

    @property
    def korean(self) -> str:
        """간지 한글 표기(예: ``"경인"``)."""
        return self.pillar.korean


@dataclass(frozen=True, slots=True)
class DailyLuck:
    """일운(日運) — 양력 날짜 하루의 운.

    - ``date`` — 양력(그레고리력) 날짜. 하루는 자정에 시작합니다.
    - ``pillar`` — 그날의 일진(日辰). 일주와 같은 계산이지만, 출생의 일주는 관법·서머타임에 따라 다른 날의
      일진일 수 있습니다.
    - ``ten_gods`` — 일간 기준 십신(지지는 본기)
    """

    date: SolarDate
    pillar: Pillar
    ten_gods: TenGodPair

    @property
    def korean(self) -> str:
        """일진 한글 표기(예: ``"갑자"``)."""
        return self.pillar.korean


@dataclass(frozen=True, slots=True)
class SmallLuck:
    """소운(小運) — 한 해의 운, 나이 하나에 간지 하나.

    - ``age`` — 세는나이(태어난 해가 1세). 「삼명통회」 論小運 의 「堕地即行乙丑 二嵗丙寅」 처럼 나이로 셉니다
    - ``pillar`` — 그 나이의 소운 간지
    - ``ten_gods`` — 일간 기준 십신(지지는 본기)
    - ``method`` — 시작을 정한 법(``"hour"`` 시주에서·``"fixed"`` 남 병인·여 임신에서)
    """

    age: int
    pillar: Pillar
    ten_gods: TenGodPair
    method: SmallLuckMethod

    @property
    def korean(self) -> str:
        """소운 간지 한글 표기(예: ``"계사"``)."""
        return self.pillar.korean
