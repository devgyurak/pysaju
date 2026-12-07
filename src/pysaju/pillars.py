"""사주 네 기둥.

- 연주 — 출생 순간 직전의 입춘이 든 해. 서기 4년(갑자년)부터 60년 주기입니다.
- 월주 — 직전 절(節)이 정하는 달. 월간은 연간에서 정해집니다(오호둔: 갑·기년 인월이 병인).
- 일주 — 출생지 기준 날짜의 율리우스 적일에서 바로 셉니다. 율리우스 적일 0 이 계해 다음날 쪽으로
  49 칸 어긋나 있어 ``(JDN + 49) mod 60`` 이 60갑자 번호입니다. (KASI 일진 8,162개로 확인)
- 시주 — 시지는 출생지 시각의 시진(자시 23:00~00:59 부터 두 시간씩), 시간은 일간에서 정해집니다
  (오자둔: 갑·기일 자시가 갑자).

생시를 모르면(:func:`three_pillars_on_date`) 그 날짜에 있을 수 있던 모든 출생 순간에서 연·월·일주가 같을 때만 세 기둥을
냅니다. 시각을 하나 골라 대입하지 않습니다.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Final

from pysaju.astro.solar_terms import SOLAR_TERM_NAMES, jeol_at_or_before, saju_year_and_month_at
from pysaju.exceptions import InvalidInputError
from pysaju.ganji import pillar_at, sexagenary_index
from pysaju.models import FourPillars, Pillar, ThreePillars
from pysaju.options import JASI, SPLIT_JASI, DayBoundary
from pysaju.solar_time.civil import WallDaySpan, korea_day_spans, offset_at
from pysaju.solar_time.true_solar_time import BirthMoment

JDN_TO_SEXAGENARY: Final = 49
_ORDINAL_TO_JDN: Final = 1721425
_ORDINAL_OF_EPOCH: Final = date(1970, 1, 1).toordinal()
_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
#: 한글 음절 블록의 첫 글자(가)와 받침 자리 수 — 음절 번호를 28 로 나눈 나머지가 0 이면 받침이 없습니다.
_HANGUL_FIRST: Final = 0xAC00
_HANGUL_FINALS: Final = 28


def year_pillar(saju_year: int) -> Pillar:
    """사주 연도 → 연주."""
    return pillar_at(saju_year - 4)


def day_pillar(jdn: int) -> Pillar:
    """율리우스 적일 → 그날의 일진(일주)."""
    return pillar_at(jdn + JDN_TO_SEXAGENARY)


def month_pillar(saju_year: int, month_number: int) -> Pillar:
    """사주 연도와 절기 달 번호(1 = 인월 … 12 = 축월) → 월주."""
    year_stem = (saju_year - 4) % 10
    first_stem = (year_stem % 5) * 2 + 2  # 그해 인월의 천간: 갑기→병, 을경→무, 병신→경, 정임→임, 무계→갑
    stem = (first_stem + month_number - 1) % 10
    branch = (month_number + 1) % 12  # 인월(1)의 지지는 인(2)
    return pillar_at(sexagenary_index(stem, branch))


@dataclass(frozen=True, slots=True)
class LocalClock:
    """출생지 시계로 본 날짜(율리우스 적일)와 하루 중 분."""

    jdn: int
    minute_of_day: int


def local_clock(local_seconds: float) -> LocalClock:
    whole = math.floor(local_seconds)  # 시계가 가리키는 초 — 소수는 버림
    days, seconds = divmod(whole, 86400)
    return LocalClock(jdn=days + _ORDINAL_OF_EPOCH + _ORDINAL_TO_JDN, minute_of_day=seconds // 60)


def shichen(minute_of_day: int) -> int:
    """하루 중 분 → 시진 번호(0 = 자 … 11 = 해). 자시는 23:00 에 시작합니다."""
    return (minute_of_day // 60 + 1) // 2 % 12


def day_and_hour_pillars(clock: LocalClock, day_boundary: DayBoundary) -> tuple[Pillar, Pillar]:
    """일주와 시주. 23시대는 관법에 따라 일주·시간의 기준일이 다음 날로 넘어갑니다."""
    late_zi = clock.minute_of_day >= 23 * 60
    day_jdn = clock.jdn + (1 if late_zi and day_boundary == JASI else 0)
    stem_day_jdn = clock.jdn + (1 if late_zi and day_boundary in (JASI, SPLIT_JASI) else 0)
    branch = shichen(clock.minute_of_day)
    day_stem = (stem_day_jdn + JDN_TO_SEXAGENARY) % 10
    hour_stem = ((day_stem % 5) * 2 + branch) % 10
    return day_pillar(day_jdn), pillar_at(sexagenary_index(hour_stem, branch))


def four_pillars(moment: BirthMoment, day_boundary: DayBoundary) -> FourPillars:
    """출생 시각 → 네 기둥."""
    saju_year, month_number = saju_year_and_month_at(moment.instant)
    day, hour = day_and_hour_pillars(local_clock(moment.local), day_boundary)
    return FourPillars(
        year=year_pillar(saju_year),
        month=month_pillar(saju_year, month_number),
        day=day,
        hour=hour,
    )


def _korea_wall_text(instant: int) -> str:
    """UTC 초 → 그때 한국 시계가 가리킨 ``HH:MM``(지방평균시처럼 초가 남으면 ``HH:MM:SS``)."""
    wall = _EPOCH + timedelta(seconds=instant + offset_at(instant))
    return wall.strftime("%H:%M:%S" if wall.second else "%H:%M")


def _subject_particle(word: str) -> str:
    """주격 조사 — 마지막 글자에 받침이 있으면 ``"이"``, 없으면 ``"가"``(입춘이, 입하가)."""
    return "이" if (ord(word[-1]) - _HANGUL_FIRST) % _HANGUL_FINALS else "가"


def three_pillars_on_date(year: int, month: int, day: int) -> ThreePillars:
    """검증된 양력 날짜(한국에서 기록) → 생시와 상관없이 정해지는 연주·월주·일주.

    그날 한국 시계가 그 날짜를 가리킨 모든 순간(:func:`~pysaju.solar_time.civil.korea_day_spans` — 서머타임으로 건너뛴
    시각은 빼고 두 번 나온 시각은 둘 다)을 봅니다. 규칙은 :func:`three_pillars_from_spans` 에 있습니다.
    """
    return three_pillars_from_spans(
        korea_day_spans(year, month, day),
        (year, month, day),
        wall_text=_korea_wall_text,
        clock="한국 시계",
        day_cause="서머타임 시기라 그날 0시대 기록은 서머타임 한 시간을 뺀 표준시로 전날입니다",
        hint="시·분을 함께 넘겨 주세요",
    )


def three_pillars_from_spans(
    spans: tuple[WallDaySpan, ...],
    day: tuple[int, int, int],
    *,
    wall_text: Callable[[int], str],
    clock: str,
    day_cause: str,
    hint: str,
) -> ThreePillars:
    """출생지 시계가 그 날짜를 가리킨 UTC 구간들 → 생시와 상관없이 정해지는 연주·월주·일주.

    연·월주는 순간이 절입과 같거나 뒤면 새 달이고 일주는 구간의 표준 오프셋으로 읽은 날짜이므로, 구간마다 첫 초와
    마지막 초만 보면 됩니다. 하나라도 갈리면 :class:`~pysaju.exceptions.InvalidInputError` 에 갈리는 기둥과 원인을
    적습니다. 구간이 없으면(시계가 그날을 건너뜀) 그 날짜에 태어날 수 없으므로 역시 ``InvalidInputError`` 입니다.
    일주 기준은 자정(``"midnight"``)입니다.

    - ``wall_text`` — UTC 초를 그 시계의 ``HH:MM`` 으로(절입 시각을 메시지에 적을 때), ``clock`` — 그 시계의 이름
    - ``day_cause``·``hint`` — 일주가 갈릴 때의 원인 문장과 메시지 끝의 안내
    """
    year, month, date_day = day
    date_text = f"{year}-{month:02d}-{date_day:02d}"
    if not spans:
        msg = f"{date_text} 는 출생지 시계가 건너뛴 날짜라 그날 태어날 수 없습니다 — 그 시간대의 달력에 없는 날입니다"
        raise InvalidInputError(msg)
    ends = [(t, span.standard_offset) for span in spans for t in (span.first, span.last)]
    year_months = sorted({saju_year_and_month_at(t) for t, _ in ends})
    days = sorted({local_clock(t + offset).jdn for t, offset in ends})
    if len(year_months) == 1 and len(days) == 1:
        (saju_year, month_number), (jdn,) = year_months[0], days
        return ThreePillars(
            year=year_pillar(saju_year), month=month_pillar(saju_year, month_number), day=day_pillar(jdn)
        )

    changed: list[str] = []
    causes: list[str] = []
    if len(year_months) > 1:
        # 하루(길어야 25시간 남짓) 안에 절(節)은 많아야 하나라서 마지막 순간 앞의 마지막 절이 그 경계입니다.
        seconds, _, index = jeol_at_or_before(max(t for t, _ in ends))
        changed += ["연주", "월주"] if len({y for y, _ in year_months}) > 1 else ["월주"]
        name = SOLAR_TERM_NAMES[index]
        causes.append(f"그날 {wall_text(seconds)}({clock})에 {name}{_subject_particle(name)} 듭니다")
    if len(days) > 1:
        changed.append("일주")
        causes.append(day_cause)
    msg = f"생시를 모르면 {date_text} 의 {'·'.join(changed)}가 정해지지 않습니다 — {', '.join(causes)}. {hint}"
    raise InvalidInputError(msg)
