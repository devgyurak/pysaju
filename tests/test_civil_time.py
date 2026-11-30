"""한국 벽시계 → UTC — IANA tz database(파이썬 ``zoneinfo``)와 대조합니다."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest

from pysaju.solar_time.civil import KST_SECONDS, korea_wall_to_utc, offset_at, wall_seconds


def _seoul() -> ZoneInfo | None:
    try:
        return ZoneInfo("Asia/Seoul")
    except ZoneInfoNotFoundError:
        return None


SEOUL = _seoul()
requires_tzdata = pytest.mark.skipif(SEOUL is None, reason="IANA 시간대 DB 가 없는 환경")
YEARS = [1907, 1908, 1911, 1912, 1948, 1949, 1950, 1951, 1954, 1955, 1960, 1961, 1987, 1988, 2000]
DAYS = [1, 7, 8, 9, 10, 11, 12, 13, 20, 21, 30, 31]


def _wall_times() -> list[tuple[int, int, int, int, int]]:
    found = []
    for year in YEARS:
        for month in range(1, 13):
            for day in DAYS:
                for hour in range(24):
                    for minute in (0, 30, 59):
                        try:
                            datetime(year, month, day, hour, minute)
                        except ValueError:
                            continue
                        found.append((year, month, day, hour, minute))
    return found


@requires_tzdata
def test_wall_clock_matches_zoneinfo_fold_zero_everywhere() -> None:
    # given
    assert SEOUL is not None
    times = _wall_times()

    # when
    mismatches = [
        t for t in times if korea_wall_to_utc(wall_seconds(*t)) != int(datetime(*t, tzinfo=SEOUL).timestamp())
    ]

    # then
    assert (len(times) > 100_000, mismatches) == (True, [])


@pytest.mark.parametrize(
    ("wall", "utc_offset_hours"),
    [
        ((1907, 6, 1, 12, 0), 8 + 27 / 60 + 52 / 3600),  # 서울 지방평균시
        ((1910, 6, 1, 12, 0), 8.5),
        ((1930, 6, 1, 12, 0), 9),
        ((1950, 7, 1, 12, 0), 10),  # 서머타임
        ((1958, 1, 1, 12, 0), 8.5),
        ((1958, 7, 1, 12, 0), 9.5),  # UTC+8:30 시절의 서머타임
        ((1988, 7, 1, 12, 0), 10),
        ((2024, 7, 1, 12, 0), 9),
    ],
)
def test_historical_offsets(wall: tuple[int, int, int, int, int], utc_offset_hours: float) -> None:
    # when
    offset = wall_seconds(*wall) - korea_wall_to_utc(wall_seconds(*wall))

    # then
    assert offset == round(utc_offset_hours * 3600)


def test_skipped_hour_at_dst_start_reads_with_the_old_offset() -> None:
    # given
    # 1988-05-08 02:00 에 시계가 03:00 으로 뛰었습니다
    wall = wall_seconds(1988, 5, 8, 2, 30)

    # when
    instant = korea_wall_to_utc(wall)

    # then
    assert instant == wall - KST_SECONDS


def test_repeated_hour_at_dst_end_takes_the_earlier_instant() -> None:
    # given
    # 1988-10-09 03:00(서머타임)에 시계를 02:00 으로 되돌렸습니다
    wall = wall_seconds(1988, 10, 9, 2, 30)

    # when
    instant = korea_wall_to_utc(wall)

    # then
    assert (instant, offset_at(instant)) == (wall - 10 * 3600, 10 * 3600)
