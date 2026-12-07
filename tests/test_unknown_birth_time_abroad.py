"""생시를 모르는 해외 출생 — ``calculate_four_pillars_from_date``(출생지 시간대의 양력 날짜만).

기대값의 출처
- 규칙·산술: 일진 ``(율리우스 적일 + 49) mod 60``(2000-01-01 무오, 2021-01-15 계해, 2021-02-04 계미, 2021-03-14 신유,
  2021-07-01 경술), 오호둔(경년 축월 기축, 신년 인월 경인·묘월 신묘·오월 갑오), 연주의 입춘 경계.
- IANA tz database(``zoneinfo``): 뉴욕의 EST/EDT 와 서머타임 시작·끝 날, 사모아가 건너뛴 2011-12-30, 서울의 시계 이력.
- KASI 역서: 2021년 입춘 한국 시각 2월 3일 23:59 = UTC 14:59 = 뉴욕 09:59(EST).
- 같은 날짜를 한국 기록으로 넣은 :func:`calculate_four_pillars` 와의 일치(서울 시간대, 1946~1990년 하루하루) — 두 입구가
  같은 규칙을 쓰는지 보는 호환성 회귀 검사입니다. 정확도의 독립 검증은 위 사례들이 맡습니다.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest

from pysaju import (
    InvalidInputError,
    ThreePillarsResult,
    calculate_four_pillars,
    calculate_four_pillars_from_date,
    to_json_dict,
)
from pysaju.solar_time.true_solar_time import _change_points


def _zone(name: str) -> ZoneInfo | None:
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        return None


NEW_YORK = _zone("America/New_York")
SEOUL = _zone("Asia/Seoul")
APIA = _zone("Pacific/Apia")
LONDON = _zone("Europe/London")
BUENOS_AIRES = _zone("America/Argentina/Buenos_Aires")
KIRITIMATI = _zone("Pacific/Kiritimati")
CHICAGO = _zone("America/Chicago")
requires_tzdata = pytest.mark.skipif(
    None in (NEW_YORK, SEOUL, APIA, LONDON, BUENOS_AIRES, KIRITIMATI, CHICAGO), reason="IANA 시간대 DB 가 없는 환경"
)
UTC_MINUS_4 = timezone(timedelta(hours=-4))
UTC_MINUS_5 = timezone(timedelta(hours=-5))
#: 오류 메시지에서 갈리는 기둥을 꺼냅니다(「… 의 연주·월주가 정해지지 않습니다」).
CHANGED = re.compile(r" 의 (\S+)가 정해지지 않습니다")


class KoreanClockWithoutDst(tzinfo):
    """서머타임을 모르는(``dst()`` 가 ``None``) UTC+9 시계 — 기본 ``fromutc`` 를 쓸 수 없는 사용자 시간대."""

    def utcoffset(self, dt: datetime | None) -> timedelta:
        return timedelta(hours=9)

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> str:
        return "KST"


class SteppedClock(tzinfo):
    """2021-01-15 정오(벽시계)에 UTC+2 에서 UTC+1 로 바뀌는, 서머타임을 모르는 시계."""

    def utcoffset(self, dt: datetime | None) -> timedelta:
        noon = datetime(2021, 1, 15, 12)
        return timedelta(hours=2 if dt is None or dt.replace(tzinfo=None) < noon else 1)

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> str:
        return "STEP"


class OvernightSummerTime(tzinfo):
    """2021-06-09 20:00 ~ 06-10 06:00(벽시계)에만 서머타임(UTC+1, ``dst()`` 1시간)인 시계 — 그 밖은 UTC+0.

    열 시간짜리 서머타임이라 사흘 창 안에서 시계가 바뀌었다가 원래대로 돌아옵니다. 06-10 의 0시대는 표준시로 06-09
    23시대라 일주가 갈립니다.
    """

    def _on(self, dt: datetime | None) -> bool:
        return dt is not None and datetime(2021, 6, 9, 20) <= dt.replace(tzinfo=None) < datetime(2021, 6, 10, 6)

    def utcoffset(self, dt: datetime | None) -> timedelta:
        return timedelta(hours=1 if self._on(dt) else 0)

    def dst(self, dt: datetime | None) -> timedelta:
        return timedelta(hours=1 if self._on(dt) else 0)

    def tzname(self, dt: datetime | None) -> str:
        return "OVN"


class LateJumpClock(tzinfo):
    """2021-02-03 23:30(벽시계)부터 UTC+9 에서 UTC+10 으로 바뀌는, 서머타임을 모르는 시계."""

    def utcoffset(self, dt: datetime | None) -> timedelta:
        late = dt is not None and dt.replace(tzinfo=None) >= datetime(2021, 2, 3, 23, 30)
        return timedelta(hours=10 if late else 9)

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> str:
        return "JMP"


class NoOffset(tzinfo):
    """UTC 오프셋을 알려 주지 않는 tzinfo."""

    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> None:
        return None


def _outcome(call: Callable[[], ThreePillarsResult]) -> ThreePillarsResult | str:
    """결과, 또는 기둥이 갈리면 갈리는 기둥 이름(``"연주·월주"`` …)."""
    try:
        return call()
    except InvalidInputError as error:
        found = CHANGED.search(str(error))
        assert found is not None
        return found[1]


def _seoul_days() -> list[date]:
    days = []
    day = date(1946, 1, 1)
    while day <= date(1990, 12, 31):
        days.append(day)
        day += timedelta(days=1)
    return days


def _korean_and_abroad(day: date) -> tuple[ThreePillarsResult | str, ThreePillarsResult | str]:
    assert SEOUL is not None
    zone = SEOUL
    return (
        _outcome(lambda: calculate_four_pillars(day.year, day.month, day.day, gender="male")),
        _outcome(lambda: calculate_four_pillars_from_date(day, zone, gender="male")),
    )


@requires_tzdata
def test_new_york_date_gives_the_three_pillars_of_that_local_date() -> None:
    # given
    assert NEW_YORK is not None

    # when
    result = calculate_four_pillars_from_date(date(2000, 1, 1), NEW_YORK)

    # then
    assert (str(result), result.hour) == ("기묘연주, 병자월주, 무오일주", None)


@requires_tzdata
def test_lichun_day_names_the_local_clock_time_of_the_jeol() -> None:
    # given
    assert NEW_YORK is not None

    # when & then
    with pytest.raises(InvalidInputError, match=r"연주·월주가 .* 09:59 EST\(출생지 시계\)에 입춘이 듭니다"):
        calculate_four_pillars_from_date(date(2021, 2, 3), NEW_YORK)


@requires_tzdata
def test_day_after_lichun_is_fixed_again() -> None:
    # given
    assert NEW_YORK is not None

    # when
    result = calculate_four_pillars_from_date(date(2021, 2, 4), NEW_YORK)

    # then
    assert str(result) == "신축연주, 경인월주, 계미일주"


@requires_tzdata
def test_spring_forward_day_keeps_one_standard_date() -> None:
    # given
    assert NEW_YORK is not None
    # 2021-03-14 02:00 EST → 03:00 EDT. 서머타임 쪽 시각은 한 시간을 빼도 같은 날(최대 22:59)입니다.

    # when
    result = calculate_four_pillars_from_date(date(2021, 3, 14), NEW_YORK)

    # then
    assert str(result) == "신축연주, 신묘월주, 신유일주"


@requires_tzdata
@pytest.mark.parametrize("day", [date(2020, 11, 1), date(2021, 7, 1)], ids=["fall-back-day", "summer-day"])
def test_summer_time_midnight_hour_splits_the_day_pillar(day: date) -> None:
    # given
    assert NEW_YORK is not None
    # 서머타임이 걸린 0시대(00:00~00:59 EDT)는 표준시로 전날 23시대입니다 — 한국 기록의 1987-05-20 과 같은 규칙.

    # when & then
    with pytest.raises(InvalidInputError, match="의 일주가 정해지지 않습니다 — 서머타임 시기라"):
        calculate_four_pillars_from_date(day, NEW_YORK)


@requires_tzdata
def test_date_skipped_by_the_local_clock_cannot_be_a_birth_date() -> None:
    # given
    assert APIA is not None

    # when & then
    with pytest.raises(InvalidInputError, match="2011-12-30 는 출생지 시계가 건너뛴 날짜"):
        calculate_four_pillars_from_date(date(2011, 12, 30), APIA)


@requires_tzdata
def test_day_before_the_skip_keeps_its_own_pillars() -> None:
    # given
    assert APIA is not None
    zone = APIA
    # 2011-12-29 는 UTC−10(서머타임) 하루 전체가 있고, 0시대는 표준시로 전날이라 일주가 갈립니다 — 갈리는 것은 일주뿐.

    # when
    outcome = _outcome(lambda: calculate_four_pillars_from_date(date(2011, 12, 29), zone))

    # then
    assert outcome == "일주"


@pytest.mark.parametrize(
    ("day", "zone", "expected"),
    [
        (date(2000, 1, 1), UTC_MINUS_5, "기묘연주, 병자월주, 무오일주"),
        (date(2021, 7, 1), UTC_MINUS_4, "신축연주, 갑오월주, 경술일주"),
    ],
    ids=["winter-fixed-offset", "summer-fixed-offset"],
)
def test_fixed_offset_reads_the_wall_clock_as_is(day: date, zone: tzinfo, expected: str) -> None:
    # when
    result = calculate_four_pillars_from_date(day, zone)

    # then
    assert str(result) == expected


def test_clock_without_dst_names_the_jeol_on_its_own_wall_clock() -> None:
    # when & then
    with pytest.raises(InvalidInputError, match=r"23:59 KST\(출생지 시계\)에 입춘이 듭니다"):
        calculate_four_pillars_from_date(date(2021, 2, 3), KoreanClockWithoutDst())


def test_clock_changing_offset_within_the_day_keeps_the_wall_date() -> None:
    # when
    result = calculate_four_pillars_from_date(date(2021, 1, 15), SteppedClock())

    # then
    assert str(result) == "경자연주, 기축월주, 계해일주"


@requires_tzdata
def test_seoul_time_zone_agrees_with_the_korean_record_every_day_1946_to_1990() -> None:
    # given
    days = _seoul_days()

    # when
    mismatches = [day for day in days if (pair := _korean_and_abroad(day))[0] != pair[1]]

    # then
    assert (len(days), mismatches) == (16436, [])


@requires_tzdata
def test_seoul_time_zone_agrees_with_the_korean_record_on_the_1908_clock_change() -> None:
    # when
    pair = _korean_and_abroad(date(1908, 4, 1))

    # then
    assert pair[0] == pair[1]


def test_gender_adds_the_luck_pillar_order() -> None:
    # when
    result = calculate_four_pillars_from_date(date(2000, 1, 1), UTC_MINUS_5, gender="female")

    # then
    assert result.luck_pillars is not None


def test_json_keys_match_the_korean_three_pillar_result() -> None:
    # when
    keys = [list(to_json_dict(r)) for r in (calculate_four_pillars_from_date(date(2000, 1, 1), UTC_MINUS_5),)]

    # then
    assert keys == [list(to_json_dict(calculate_four_pillars(2000, 1, 1)))]


@pytest.mark.parametrize(
    ("birth_date", "zone", "name"),
    [
        (datetime(2000, 1, 1, 10, 0, tzinfo=UTC_MINUS_5), UTC_MINUS_5, "birth_date"),
        ("2000-01-01", UTC_MINUS_5, "birth_date"),
        (date(2000, 1, 1), "America/New_York", "zone"),
        (date(2000, 1, 1), NoOffset(), "zone"),
    ],
    ids=["datetime", "str-date", "str-zone", "no-offset"],
)
def test_wrong_types_are_type_errors(birth_date: object, zone: object, name: str) -> None:
    # when & then
    with pytest.raises(TypeError, match=name):
        calculate_four_pillars_from_date(birth_date, zone)  # ty: ignore[invalid-argument-type] — 일부러 넘김


@pytest.mark.parametrize("birth_date", [date(1799, 12, 31), date(2301, 1, 1)], ids=["before-1800", "after-2300"])
def test_years_outside_the_range_are_rejected(birth_date: date) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match=r"birth_date\.year"):
        calculate_four_pillars_from_date(birth_date, UTC_MINUS_5)


def test_unknown_gender_is_rejected() -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="gender"):
        calculate_four_pillars_from_date(date(2000, 1, 1), UTC_MINUS_5, gender="m")  # ty: ignore[invalid-argument-type]


@requires_tzdata
@pytest.mark.parametrize(
    ("zone_name", "day", "expected"),
    [
        # IANA: 영국은 1968-10-27 0시부터 UTC+1 을 표준시로 삼았습니다(오프셋은 그대로, 서머타임 1시간 → 0). 26일까지는
        # 여름 시각(서머타임)이라 0시대가 표준시로 전날입니다. 27일 = JDN 2440157, (JDN + 49) mod 60 = 6 → 경오.
        ("Europe/London", date(1968, 10, 26), "일주"),
        ("Europe/London", date(1968, 10, 27), "무신연주, 임술월주, 경오일주"),
        # IANA: 아르헨티나는 1999-10-03 0시부터 표준시를 UTC−4 로 옮기고 서머타임(UTC−3)을 시작했습니다 — 오프셋은
        # 그대로이고 서머타임만 생깁니다. 2일 = JDN 2451454, 일진 번호 23 → 정해.
        ("America/Argentina/Buenos_Aires", date(1999, 10, 2), "기묘연주, 계유월주, 정해일주"),
        ("America/Argentina/Buenos_Aires", date(1999, 10, 3), "일주"),
        # UTC+14(키리바시 라인 제도). 그날은 UTC 로 1999-12-31 10:00 부터지만 절입이 없어 출생지 날짜의 일진(무오).
        ("Pacific/Kiritimati", date(2000, 1, 1), "기묘연주, 병자월주, 무오일주"),
    ],
    ids=["london-1968-summer", "london-1968-new-standard", "buenos-aires-before", "buenos-aires-summer", "utc+14"],
)
def test_changes_of_summer_time_alone_and_far_offsets_are_found(zone_name: str, day: date, expected: str) -> None:
    # given
    zone = ZoneInfo(zone_name)

    # when
    outcome = _outcome(lambda: calculate_four_pillars_from_date(day, zone))

    # then
    assert (outcome if isinstance(outcome, str) else str(outcome)) == expected


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2021, 6, 9), "신축연주, 갑오월주, 무자일주"),
        (date(2021, 6, 10), "일주"),
        (date(2021, 6, 11), "신축연주, 갑오월주, 경인일주"),
    ],
)
def test_summer_time_that_starts_and_ends_within_the_scan_window_is_found(day: date, expected: str) -> None:
    # when
    # 일진: 2021-06-09 = JDN 2459375 → 24 무자, 06-11 → 26 경인. 06-10 은 0시대가 표준시로 전날이라 일주가 갈립니다.
    outcome = _outcome(lambda: calculate_four_pillars_from_date(day, OvernightSummerTime()))

    # then
    assert (outcome if isinstance(outcome, str) else str(outcome)) == expected


def test_two_changes_within_one_scan_step_are_both_found() -> None:
    # when
    # 0초부터 100초 전까지 0, 130초 전까지 1, 그 뒤 2 — 한 간격(한 시간) 안에서 두 번 바뀌고 돌아오지 않습니다.
    points = _change_points(lambda second: 0 if second < 100 else (1 if second < 130 else 2), 0, 7200)

    # then
    assert points == [100, 130]


def test_jeol_time_is_read_on_the_clock_after_an_offset_change() -> None:
    # when & then
    # 입춘 14:59Z 는 이 시계가 23:30 에 UTC+10 으로 바뀐 뒤라 2021-02-04 00:59 입니다(UTC+9 로 읽으면 02-03 23:59).
    with pytest.raises(InvalidInputError, match=r"2021-02-04 의 연주·월주.* 00:59 JMP\(출생지 시계\)에 입춘"):
        calculate_four_pillars_from_date(date(2021, 2, 4), LateJumpClock())


@requires_tzdata
def test_jeol_in_a_repeated_hour_names_which_clock() -> None:
    # given
    assert CHICAGO is not None
    zone = CHICAGO

    # when & then
    # 2038-11-07 입동은 서머타임이 끝나며 두 번 나오는 01:00~01:59 의 둘째(CST) 01:51 입니다.
    with pytest.raises(InvalidInputError, match=r"01:51 CST\(출생지 시계\)에 입동"):
        calculate_four_pillars_from_date(date(2038, 11, 7), zone)
