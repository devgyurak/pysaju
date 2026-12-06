"""시간대가 붙은 ``datetime`` 으로 사주 계산 — ``calculate_four_pillars_from_datetime``.

기대값의 출처
- 규칙·산술: 일진 ``(율리우스 적일 + 49) mod 60``, 오자둔(갑·기일 자시 = 갑자), 오호둔, 경도 1° = 4분.
  2000-01-01 은 무오일(JDN 2451545), 2021-07-01 은 경술일(JDN 2459397)입니다.
- IANA tz database(``zoneinfo``): 뉴욕의 겨울 UTC−5·여름 UTC−4(서머타임 1시간), 서울의 시계 이력.
- KASI 역서: 2021년 입춘 한국 시각 2월 3일 23:59 = UTC 14:59.
- 같은 순간을 한국 기록으로 넣은 :func:`calculate_four_pillars` 와의 일치(서울 시간대) — 두 입구가 한 계산을 쓰는지.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest

from pysaju import (
    InvalidInputError,
    SajuResult,
    calculate_four_pillars,
    calculate_four_pillars_from_datetime,
    is_valid_solar_date,
)


def _zone(name: str) -> ZoneInfo | None:
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        return None


NEW_YORK = _zone("America/New_York")
SEOUL = _zone("Asia/Seoul")
requires_tzdata = pytest.mark.skipif(NEW_YORK is None or SEOUL is None, reason="IANA 시간대 DB 가 없는 환경")
UTC_MINUS_4 = timezone(timedelta(hours=-4))

#: 서울 시계 이력의 갈래 — 지방평균시(1908 전), UTC+8:30(1908~1911·1954~1961), 서머타임(1948~1951·1955~1960·1987·1988)
SEOUL_YEARS = [
    1800,
    1890,
    1907,
    1908,
    1911,
    1912,
    1948,
    1949,
    1950,
    1951,
    1954,
    1955,
    1960,
    1961,
    1987,
    1988,
    2000,
    2300,
]
SEOUL_DAYS = [1, 8, 9, 10, 11, 12, 13, 20, 21, 30]
SEOUL_HOURS = [0, 1, 2, 3, 11, 23]


class NegativeSummerTime(tzinfo):
    """겨울 시계를 "표준보다 한 시간 늦춘 서머타임" 으로 적는 시간대(UTC+0, ``dst()`` = −1시간)."""

    def utcoffset(self, dt: datetime | None) -> timedelta:
        return timedelta(0)

    def dst(self, dt: datetime | None) -> timedelta:
        return timedelta(hours=-1)

    def tzname(self, dt: datetime | None) -> str:
        return "GMT"


class IrishSummer(tzinfo):
    """여름(UTC+1)만 있는 아일랜드 시계를 두 방식으로 적는 시간대 — 서머타임 1시간으로(``as_dst``) 또는 표준시로."""

    def __init__(self, *, as_dst: bool) -> None:
        self.as_dst = as_dst

    def utcoffset(self, dt: datetime | None) -> timedelta:
        return timedelta(hours=1)

    def dst(self, dt: datetime | None) -> timedelta:
        return timedelta(hours=1 if self.as_dst else 0)

    def tzname(self, dt: datetime | None) -> str:
        return "IST"


def _new_york(*args: int) -> datetime:
    assert NEW_YORK is not None
    return datetime(*args, tzinfo=NEW_YORK)


def _seoul_wall_times() -> list[tuple[int, int, int, int, int]]:
    found = []
    for year in SEOUL_YEARS:
        for month in range(1, 13):
            for day in SEOUL_DAYS:
                if not is_valid_solar_date(year, month, day):
                    continue
                for hour in SEOUL_HOURS:
                    found.extend((year, month, day, hour, minute) for minute in (0, 30, 59))
    return found


def _korean_and_aware(t: tuple[int, int, int, int, int]) -> tuple[SajuResult, SajuResult]:
    assert SEOUL is not None
    return (
        calculate_four_pillars(*t, gender="female"),
        calculate_four_pillars_from_datetime(datetime(*t, tzinfo=SEOUL), gender="female"),
    )


@requires_tzdata
def test_new_york_morning_keeps_the_new_york_date() -> None:
    # when
    saju = calculate_four_pillars_from_datetime(_new_york(2000, 1, 1, 10, 0))

    # then
    assert str(saju) == "기묘연주, 병자월주, 무오일주, 정사시주"


@requires_tzdata
def test_same_instant_recorded_in_korea_falls_on_the_next_day() -> None:
    # given
    korea = calculate_four_pillars(2000, 1, 2, 0, 0)

    # when
    new_york = calculate_four_pillars_from_datetime(_new_york(2000, 1, 1, 10, 0))

    # then
    assert ((new_york.year, new_york.month), (new_york.day.korean, korea.day.korean)) == (
        (korea.year, korea.month),
        ("무오", "기미"),
    )


@requires_tzdata
def test_summer_time_hour_is_taken_off_before_reading_the_hour_branch() -> None:
    # when
    saju = calculate_four_pillars_from_datetime(_new_york(2021, 7, 1, 13, 30))

    # then
    assert str(saju) == "신축연주, 갑오월주, 경술일주, 임오시주"


def test_fixed_offset_has_no_summer_time_to_take_off() -> None:
    # when
    saju = calculate_four_pillars_from_datetime(datetime(2021, 7, 1, 13, 30, tzinfo=UTC_MINUS_4))

    # then
    assert str(saju) == "신축연주, 갑오월주, 경술일주, 계미시주"


@requires_tzdata
@pytest.mark.parametrize(("fold", "branch"), [(0, "자"), (1, "축")], ids=["first-01:30-EDT", "second-01:30-EST"])
def test_repeated_hour_follows_fold_when_summer_time_ends(fold: int, branch: str) -> None:
    # given
    # 서머타임이 끝나는 날 01:30 은 두 번 옵니다 — 앞은 EDT(표준시 00:30, 자시), 뒤는 EST(01:30, 축시).
    birth = _new_york(2021, 11, 7, 1, 30).replace(fold=fold)

    # when
    saju = calculate_four_pillars_from_datetime(birth)

    # then
    assert saju.hour.earthly_branch == branch


@requires_tzdata
def test_skipped_spring_forward_time_is_read_on_the_clock_of_its_instant() -> None:
    # given
    # 2021-03-14 02:30 은 뉴욕에 없던 시각 — 파이썬은 전이 전 오프셋(UTC−5)으로 읽어 07:30Z, 실제 시계로는 03:30 EDT.
    skipped = _new_york(2021, 3, 14, 2, 30)

    # when
    sajus = [calculate_four_pillars_from_datetime(b) for b in (skipped, _new_york(2021, 3, 14, 3, 30))]

    # then
    assert [str(s) for s in sajus] == ["신축연주, 신묘월주, 신유일주, 기축시주"] * 2


@requires_tzdata
def test_date_skipped_by_the_local_clock_is_not_used_as_the_day() -> None:
    # given
    apia = _zone("Pacific/Apia")
    assert apia is not None
    # 사모아는 2011-12-29 24:00 에 날짜변경선을 넘어 12-30 을 건너뛰었습니다 — 12-30 12:00 은 12-31 12:00 과 같은 순간.
    skipped = datetime(2011, 12, 30, 12, 0, tzinfo=apia)

    # when
    sajus = [calculate_four_pillars_from_datetime(b) for b in (skipped, skipped.astimezone(UTC).astimezone(apia))]

    # then
    assert [(s.day.korean, s.hour.korean) for s in sajus] == [("경신", "임오")] * 2


def test_summer_time_follows_how_the_time_zone_data_writes_it() -> None:
    # given
    births = [datetime(2021, 7, 20, 13, 30, tzinfo=IrishSummer(as_dst=flag)) for flag in (True, False)]

    # when
    branches = [calculate_four_pillars_from_datetime(b).hour.earthly_branch for b in births]

    # then
    assert branches == ["오", "미"]


def test_fixed_offset_gives_the_same_hour_whatever_the_data_says() -> None:
    # given
    births = [datetime(2021, 7, 20, 13, 30, tzinfo=IrishSummer(as_dst=flag)) for flag in (True, False)]

    # when
    branches = [calculate_four_pillars_from_datetime(b.astimezone(UTC)).hour.earthly_branch for b in births]

    # then
    assert branches == ["오", "오"]


def test_negative_summer_time_is_not_added_to_the_wall_clock() -> None:
    # when
    saju = calculate_four_pillars_from_datetime(datetime(2021, 7, 1, 13, 30, tzinfo=NegativeSummerTime()))

    # then
    assert saju.hour.korean == "계미"


@requires_tzdata
@pytest.mark.parametrize(
    ("second", "expected"),
    [(59, "경자연주, 기축월주"), (60, "신축연주, 경인월주")],
    ids=["one-second-before-lichun", "at-lichun"],
)
def test_year_and_month_switch_at_the_lichun_instant_seen_from_new_york(second: int, expected: str) -> None:
    # given
    birth = _new_york(2021, 2, 3, 9, 58) + timedelta(seconds=second)

    # when
    saju = calculate_four_pillars_from_datetime(birth)

    # then
    assert f"{saju.year}연주, {saju.month}월주" == expected


@requires_tzdata
@pytest.mark.parametrize(("longitude", "hour"), [(-74.0, "무오"), (-76.0, "정사")])
def test_longitude_switches_to_the_birthplace_sundial(longitude: float, hour: str) -> None:
    # when
    saju = calculate_four_pillars_from_datetime(
        _new_york(2000, 1, 1, 11, 0), longitude=longitude, equation_of_time=False
    )

    # then
    assert saju.hour.korean == hour


@requires_tzdata
@pytest.mark.parametrize(
    ("longitude", "hour"),
    [(None, "정사"), (127.5, "임자")],
    ids=["no-longitude-local-standard-time", "korean-longitude-only-when-asked"],
)
def test_korean_longitude_is_never_applied_unless_given(longitude: float | None, hour: str) -> None:
    # when
    # 뉴욕 10:00 EST = 15:00Z. 경도가 없으면 현지 표준시 10:00(사시), 127.5° 를 직접 주면 그 해시계로 23시대(자시).
    saju = calculate_four_pillars_from_datetime(_new_york(2000, 1, 1, 10, 0), longitude=longitude)

    # then
    assert saju.hour.korean == hour


@requires_tzdata
def test_late_zi_hour_moves_the_day_under_jasi_boundary() -> None:
    # when
    saju = calculate_four_pillars_from_datetime(_new_york(1999, 12, 31, 23, 30), day_boundary="jasi")

    # then
    assert (saju.day.korean, saju.hour.korean) == ("무오", "임자")


@requires_tzdata
def test_seoul_time_zone_gives_the_same_result_as_a_korean_record() -> None:
    # given
    times = _seoul_wall_times()

    # when
    mismatches = [t for t in times if (pair := _korean_and_aware(t))[0] != pair[1]]

    # then
    assert (len(times) > 30_000, mismatches) == (True, [])


def test_utc_and_shifted_offsets_of_the_same_instant_share_year_and_month() -> None:
    # given
    instant = datetime(2021, 2, 3, 14, 59, tzinfo=UTC)

    # when
    pairs = {
        (s.year.korean, s.month.korean)
        for s in (
            calculate_four_pillars_from_datetime(instant.astimezone(timezone(timedelta(hours=h)))) for h in (-12, 0, 14)
        )
    }

    # then
    assert pairs == {("신축", "경인")}


@pytest.mark.parametrize(
    "birth",
    [
        datetime(1800, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=14))),
        datetime(2300, 12, 31, 23, 59, tzinfo=timezone(timedelta(hours=-12))),
    ],
    ids=["first-minute-east", "last-minute-west"],
)
def test_range_edges_are_accepted(birth: datetime) -> None:
    # when
    saju = calculate_four_pillars_from_datetime(birth)

    # then
    assert isinstance(saju, SajuResult)


def test_gender_adds_luck_pillars() -> None:
    # when
    saju = calculate_four_pillars_from_datetime(datetime(2021, 7, 1, 13, 30, tzinfo=UTC_MINUS_4), gender="male")

    # then
    assert saju.luck_pillars is not None


@pytest.mark.parametrize(
    "birth",
    [
        datetime(1799, 12, 31, 23, 59, tzinfo=UTC),
        datetime(2301, 1, 1, 0, 0, tzinfo=UTC),
    ],
    ids=["before-1800", "after-2300"],
)
def test_years_outside_the_table_are_rejected(birth: datetime) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match=r"birth\.year"):
        calculate_four_pillars_from_datetime(birth)


@pytest.mark.parametrize(
    "birth",
    [datetime(2000, 1, 1, 10, 0), "2000-01-01T10:00:00-05:00", 946738800],
    ids=["naive", "str", "int"],
)
def test_non_aware_datetime_is_a_type_error(birth: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="birth"):
        calculate_four_pillars_from_datetime(birth)  # ty: ignore[invalid-argument-type] — 잘못된 타입을 일부러 넘김


def test_equation_of_time_without_longitude_is_rejected() -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="equation_of_time"):
        calculate_four_pillars_from_datetime(datetime(2000, 1, 1, 10, 0, tzinfo=UTC_MINUS_4), equation_of_time=False)


@pytest.mark.parametrize(
    ("option", "value", "error"),
    [
        ("longitude", "127.5", TypeError),
        ("longitude", True, TypeError),
        ("longitude", 180.5, InvalidInputError),
        ("equation_of_time", 1, TypeError),
        ("day_boundary", "zi", InvalidInputError),
        ("gender", "m", InvalidInputError),
    ],
)
def test_invalid_options_are_rejected(option: str, value: object, error: type[Exception]) -> None:
    # given
    birth = datetime(2000, 1, 1, 10, 0, tzinfo=UTC_MINUS_4)

    # when & then
    with pytest.raises(error, match=option):
        calculate_four_pillars_from_datetime(birth, **{option: value})  # ty: ignore[invalid-argument-type]
