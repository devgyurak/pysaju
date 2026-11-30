"""대운(大運).

- 방향: 연간이 양간인 남성과 음간인 여성은 순행(월주 다음 간지부터 앞으로), 나머지는 역행.
- 대운수: 출생 순간부터 진행 방향 쪽 가장 가까운 절입까지의 시간을, 사흘을 한 해로 쳐서 나이로
  바꿉니다. 같은 비율로 하루는 넉 달, 두 시간은 열흘입니다.
- ``start_years``·``start_months``·``start_days``: 그 나이를 1년 = 12달 = 360일로 나눠 적은 값(일은
  반올림). ``start_age``: 나이를 반올림한 정수(0.5 는 올림), 최소 1.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime

from pysaju._validation import require_aware_datetime, require_gender, require_int_between
from pysaju.astro.solar_terms import jeol_after, jeol_at_or_before
from pysaju.exceptions import InvalidInputError
from pysaju.ganji import pillar_at, sexagenary_index
from pysaju.models import LuckPillar, LuckPillarInfo, Pillar, require_pillar
from pysaju.options import MALE


def _round_half_up(numerator: int, denominator: int) -> int:
    return (2 * numerator + denominator) // (2 * denominator)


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

    forward = (stem % 2 == 0) == (sex == MALE)
    target, _, _ = jeol_after(instant) if forward else jeol_at_or_before(instant)
    elapsed = abs(target - instant)  # 초, 정수

    # 나이(일) = elapsed × 360 / 259200 = elapsed / 720 — 정수 나눗셈으로 반올림합니다.
    age_days = _round_half_up(elapsed, 720)
    start_years, rest = divmod(age_days, 360)
    start_months, start_days = divmod(rest, 30)
    start_age = max(1, _round_half_up(elapsed, 259_200))

    base = sexagenary_index(pillar.stem_index, pillar.branch_index)
    step = 1 if forward else -1
    pillars = tuple(LuckPillar(age=start_age + 10 * i, pillar=pillar_at(base + step * (i + 1))) for i in range(n))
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
    - ``count`` — 만들 대운 개수(1~120)

    보통은 :func:`pysaju.calculate_four_pillars` 에 ``gender`` 를 넘겨 받는 편이 간단합니다.
    """
    when = require_aware_datetime(moment, "moment")
    if not 2 <= when.astimezone(UTC).year <= 9998:  # 앞뒤 해의 절기까지 볼 수 있어야 합니다
        msg = f"moment: 2~9998년 사이여야 합니다 ({when.isoformat()})"
        raise InvalidInputError(msg)
    instant = math.floor(when.timestamp())
    return luck_pillars_from_instant(
        instant, month_pillar=month_pillar, year_stem_index=year_stem_index, gender=gender, count=count
    )
