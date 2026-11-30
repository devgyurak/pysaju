"""테스트용 KASI 음력 자료 로더 (``data/kasi/lunar_months.csv``).

음력 달마다 1일의 양력 날짜·율리우스 적일·KASI 가 적은 날수·일진이 들어 있습니다. 이 자료는
``scripts/fetch_kasi.py`` 가 한국천문연구원에서 받은 1차 자료이며, 우리 구현의 출력이 아닙니다.
sdist 처럼 ``data/`` 가 없는 환경에서는 이 자료를 쓰는 테스트를 건너뜁니다.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from functools import cache
from itertools import pairwise
from pathlib import Path

import pytest

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "kasi" / "lunar_months.csv"

requires_kasi = pytest.mark.skipif(not CSV_PATH.is_file(), reason="KASI 자료(data/kasi/)가 없는 환경")


@dataclass(frozen=True, slots=True)
class KasiMonth:
    lunar_year: int
    month: int
    leap: bool
    first_day: date
    jdn: int
    days_field: int
    iljin: str


@cache
def kasi_months() -> tuple[KasiMonth, ...]:
    """시간순 KASI 달 목록. 자료가 없으면 빈 튜플."""
    if not CSV_PATH.is_file():
        return ()
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return tuple(
        KasiMonth(
            lunar_year=int(r["lunar_year"]),
            month=int(r["month"]),
            leap=r["leap"] == "1",
            first_day=date.fromisoformat(r["solar_date"]),
            jdn=int(r["jdn" if "jdn" in r else "jd"]),
            days_field=int(r["days"]),
            iljin=r["iljin"],
        )
        for r in rows
    )


def consecutive_pairs() -> list[tuple[KasiMonth, KasiMonth]]:
    months = kasi_months()
    return list(pairwise(months))


ALMANAC_PATH = CSV_PATH.parent / "almanac_solar_terms.csv"

requires_almanac = pytest.mark.skipif(not ALMANAC_PATH.is_file(), reason="KASI 역서 자료(data/kasi/)가 없는 환경")


@dataclass(frozen=True, slots=True)
class AlmanacTerm:
    year: int
    index: int
    utc_minute: int
    """KST 월·일·시·분을 1970-01-01T00:00Z 기준 분으로 바꾼 값"""


@cache
def almanac_terms() -> tuple[AlmanacTerm, ...]:
    """KASI 역서의 24기 표(``scripts/fetch_kasi_almanac.py`` 가 뽑음). 자료가 없으면 빈 튜플.

    원문에는 "17시 60분" 처럼 분이 60 인 줄이 있어(2019년 대한), 시·분을 더해서 읽습니다.
    """
    if not ALMANAC_PATH.is_file():
        return ()
    with ALMANAC_PATH.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    epoch = date(1970, 1, 1).toordinal()
    return tuple(
        AlmanacTerm(
            year=int(r["year"]),
            index=int(r["index"]),
            utc_minute=(date(int(r["year"]), int(r["month"]), int(r["day"])).toordinal() - epoch) * 1440
            + int(r["hour"]) * 60
            + int(r["minute"])
            - 9 * 60,
        )
        for r in rows
    )
