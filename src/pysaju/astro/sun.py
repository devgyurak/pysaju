"""공개용 태양 함수 — 시간대가 붙은 ``datetime`` 을 받습니다."""

from __future__ import annotations

from datetime import datetime

from pysaju._validation import require_aware_datetime
from pysaju.astro import ephemeris


def _jd_ut(moment: datetime) -> float:
    return ephemeris.jd_from_unix_seconds(require_aware_datetime(moment, "moment").timestamp())


def apparent_solar_longitude(moment: datetime) -> float:
    """``moment`` 순간 태양의 겉보기 황경(도, 0 이상 360 미만)."""
    return ephemeris.apparent_sun_longitude(_jd_ut(moment))


def equation_of_time_minutes(moment: datetime) -> float:
    """``moment`` 순간의 균시차(분). 양수면 해시계가 평균 시계보다 앞섭니다."""
    return ephemeris.equation_of_time_minutes(_jd_ut(moment))
