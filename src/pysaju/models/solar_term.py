"""24절기 한 항목."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class SolarTerm:
    """절기 하나의 절입 순간.

    ``date`` 는 UTC 기준의 aware ``datetime`` 입니다. 한국 시각으로 보려면
    ``term.date.astimezone(ZoneInfo("Asia/Seoul"))`` 처럼 바꾸세요.
    """

    index: int
    name: str
    hanja: str
    date: datetime
