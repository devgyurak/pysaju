"""대운(大運).

- 방향: 연간이 양간인 남성과 음간인 여성은 순행(월주 다음 간지부터 앞으로), 나머지는 역행.
- 대운수: 출생 순간부터 진행 방향 쪽 가장 가까운 절입까지의 시간을, 사흘을 한 해로 쳐서 나이로
  바꿉니다. 같은 비율로 하루는 넉 달, 두 시간은 열흘입니다.
- ``start_years``·``start_months``·``start_days``: 그 나이를 1년 = 12달 = 360일로 나눠 적은 값(일은
  반올림). ``start_age``: 나이를 반올림한 정수(0.5 는 올림), 최소 1.
- 교운 순간(``LuckPillar.start``): 같은 비율의 한 해를 365.2425일(그레고리력 평균 해)로 두고 출생 순간에
  더합니다 — 출생~절입 ``elapsed`` 초에 대해 첫 대운은 출생 + ``elapsed × 121.7475`` 초, 다음 대운부터는
  10년(315,569,520초)씩. 달력에 연·월·일을 더하지 않는 것은 말일 처리와 기준 시계(KST·UTC)에 따라 하루씩
  갈리기 때문입니다.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Final

from pysaju._validation import require_aware_datetime, require_gender, require_int_between
from pysaju.astro.solar_terms import jeol_after, jeol_at_or_before
from pysaju.exceptions import InvalidInputError
from pysaju.ganji import pillar_at, sexagenary_index
from pysaju.models import LuckPillar, LuckPillarInfo, LuckPillarOrder, Pillar, require_pillar
from pysaju.options import MALE

#: 대운 한 칸의 길이(초) — 10년 × 365.2425일 × 86,400초
DECADE_SECONDS: Final = 315_569_520
#: 사흘 = 한 해의 배율 ``365.2425 / 3 = 121.7475`` 를 정수 분수로(분자 / 분모)
_SCALE_NUMERATOR: Final = 1_217_475
_SCALE_DENOMINATOR: Final = 10_000
_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
#: ``datetime`` 이 표현하는 마지막 초(9999-12-31T23:59:59Z)의 유닉스 초
_LAST_SECOND: Final = int((datetime(9999, 12, 31, 23, 59, 59, tzinfo=UTC) - _EPOCH).total_seconds())


def _round_half_up(numerator: int, denominator: int) -> int:
    return (2 * numerator + denominator) // (2 * denominator)


def _is_forward(year_stem_index: int, gender: str) -> bool:
    """양간 남성·음간 여성은 순행."""
    return (year_stem_index % 2 == 0) == (gender == MALE)


def _sequence(month_pillar: Pillar, *, forward: bool, count: int) -> tuple[Pillar, ...]:
    """월주 다음(순행) 또는 앞(역행) 간지부터 ``count`` 개."""
    base = sexagenary_index(month_pillar.stem_index, month_pillar.branch_index)
    step = 1 if forward else -1
    return tuple(pillar_at(base + step * (i + 1)) for i in range(count))


def luck_pillar_order(month_pillar: Pillar, *, year_stem_index: int, gender: str, count: int = 10) -> LuckPillarOrder:
    """생시를 모를 때의 대운 — 출생 순간이 필요 없는 방향과 간지 순서만."""
    pillar = require_pillar(month_pillar, "month_pillar")
    stem = require_int_between(year_stem_index, 0, 9, "year_stem_index")
    sex = require_gender(gender)
    n = require_int_between(count, 1, 120, "count")
    forward = _is_forward(stem, sex)
    return LuckPillarOrder(forward=forward, pillars=_sequence(pillar, forward=forward, count=n))


def luck_pillars_from_instant(
    instant: int,
    *,
    month_pillar: Pillar,
    year_stem_index: int,
    gender: str,
    count: int = 10,
) -> LuckPillarInfo:
    """검증된 출생 순간(UTC 초)으로 대운을 셉니다."""
    pillar = require_pillar(month_pillar, "month_pillar")
    stem = require_int_between(year_stem_index, 0, 9, "year_stem_index")
    sex = require_gender(gender)
    n = require_int_between(count, 1, 120, "count")

    forward = _is_forward(stem, sex)
    target, _, _ = jeol_after(instant) if forward else jeol_at_or_before(instant)
    elapsed = abs(target - instant)  # 초, 정수

    # 나이(일) = elapsed × 360 / 259200 = elapsed / 720 — 정수 나눗셈으로 반올림합니다.
    age_days = _round_half_up(elapsed, 720)
    start_years, rest = divmod(age_days, 360)
    start_months, start_days = divmod(rest, 30)
    start_age = max(1, _round_half_up(elapsed, 259_200))

    # 교운 순간: elapsed × 121.7475 초를 정수 분수로 계산해 1초 단위로 반올림합니다(0.5초는 늦은 쪽 — 대운수와
    # 같은 방향). 출생 순간이 이미 초 단위라 그보다 잘게 둘 까닭이 없습니다.
    first = instant + _round_half_up(elapsed * _SCALE_NUMERATOR, _SCALE_DENOMINATOR)
    last = first + (n - 1) * DECADE_SECONDS
    if last > _LAST_SECOND:
        msg = f"moment·count: {n}번째 대운의 교운 순간이 9999년을 넘어 datetime 으로 나타낼 수 없습니다"
        raise InvalidInputError(msg)

    pillars = tuple(
        LuckPillar(age=start_age + 10 * i, pillar=ganji, start=_EPOCH + timedelta(seconds=first + i * DECADE_SECONDS))
        for i, ganji in enumerate(_sequence(pillar, forward=forward, count=n))
    )
    return LuckPillarInfo(
        forward=forward,
        start_age=start_age,
        start_years=start_years,
        start_months=start_months,
        start_days=start_days,
        pillars=pillars,
    )


def get_luck_pillars(
    *,
    moment: datetime,
    month_pillar: Pillar,
    year_stem_index: int,
    gender: str,
    count: int = 10,
) -> LuckPillarInfo:
    """대운을 계산합니다.

    - ``moment`` — 출생의 절대 순간(시간대가 있는 ``datetime``)
    - ``month_pillar`` — 월주
    - ``year_stem_index`` — 사주 연간의 번호(갑 = 0 … 계 = 9)
    - ``gender`` — ``"male"`` 또는 ``"female"``
    - ``count`` — 만들 대운 개수(1~120). 마지막 대운의 교운 순간이 9999년을 넘으면
      :class:`~pysaju.exceptions.InvalidInputError` 입니다(``datetime`` 으로 나타낼 수 없음).

    보통은 :func:`pysaju.calculate_four_pillars` 에 ``gender`` 를 넘겨 받는 편이 간단합니다.
    """
    when = require_aware_datetime(moment, "moment")
    try:
        utc = when.astimezone(UTC)
    except OverflowError:  # 0001-01-01 의 +시간대나 9999-12-31 의 −시간대는 UTC 로 나타낼 수 없습니다
        utc = None
    if utc is None or not 2 <= utc.year <= 9998:  # 앞뒤 해의 절기까지 볼 수 있어야 합니다
        msg = f"moment: 2~9998년 사이여야 합니다 ({when.isoformat()})"
        raise InvalidInputError(msg)
    # ``timestamp()`` 는 부동소수점이라 먼 연도에서 마이크로초를 잃어 절입 직전이 정각으로 올림됩니다. 기준 시각과의
    # ``timedelta`` 에서 일·초만 정수로 읽으면 음수 시각에서도 내림(마이크로초 버림)이 지켜집니다.
    delta = utc - _EPOCH
    instant = delta.days * 86_400 + delta.seconds
    return luck_pillars_from_instant(
        instant, month_pillar=month_pillar, year_stem_index=year_stem_index, gender=gender, count=count
    )
