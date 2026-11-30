"""진태양시 보정 설정."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju._validation import require_bool, require_real
from pysaju.constants import DEFAULT_LONGITUDE
from pysaju.exceptions import InvalidInputError


@dataclass(frozen=True, slots=True)
class TrueSolarTime:
    """출생 시각을 지방 진태양시로 바꿀 때의 설정.

    ``calculate_four_pillars(..., true_solar_time=TrueSolarTime())`` 처럼 넘기면 날짜와 시진을
    출생지 해시계로 정합니다. 넘기지 않으면(``None``) 기록 시각에서 서머타임 한 시간만 걷어 낸 그 시대의
    표준시로 날짜와 시진을 정합니다.

    - ``longitude`` — 출생지 경도(동경 +, 서경 −, −180~180). 기본 127.5.
    - ``equation_of_time`` — 균시차(해시계와 평균 시계의 계절별 차이)를 반영할지.
    - ``historical_dst`` — 기록 시각을 그때 한국 시계의 규칙으로 읽을지. 1908년 4월 전은 서울
      지방평균시(UTC+8:27:52), 그 뒤로 UTC+8:30·UTC+9 시절과 서머타임 기간을 IANA tz database 대로
      반영합니다. 끄면 언제나 UTC+9 로 읽습니다.
    """

    longitude: float = DEFAULT_LONGITUDE
    equation_of_time: bool = True
    historical_dst: bool = True

    def __post_init__(self) -> None:
        longitude = require_real(self.longitude, "longitude")
        if longitude < -180 or longitude > 180:
            msg = f"longitude: 경도는 서경 180°(-180)에서 동경 180°(180) 사이여야 합니다 (받은 값 {longitude!r})"
            raise InvalidInputError(msg)
        require_bool(self.equation_of_time, "equation_of_time")
        require_bool(self.historical_dst, "historical_dst")
