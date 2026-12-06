"""속성 기반 테스트 — 무작위 입력에서 늘 성립해야 하는 규칙(hypothesis).

예시 기반 테스트가 고른 몇 점 대신, 규칙이 정한 관계를 무작위 입력 전체에서 확인합니다. 기대값은 구현을 돌려 얻지
않습니다 — 각 테스트의 근거는 다음 셋 가운데 하나입니다(AGENTS.md §6.4).

- **규칙·산술**: 일진 ``(율리우스 적일 + 49) mod 60``, 연주 ``(사주 연도 − 4) mod 60``(서기 4년 갑자), 오호둔·오자둔,
  시진(자시 23시 시작), 절입 날짜의 범위(절은 매달 3~9일 무렵), 그레고리력의 윤년 규칙(4·100·400)과 달 길이,
  태양이 황경 15° 를 가는 시간(케플러 제2법칙 — 근일점 무렵 약 14.7일, 원일점 무렵 약 15.7일).
- **규칙(IANA)**: 날짜·시진을 가르는 표준시 = 한국 벽시계 − 그때 ``Asia/Seoul`` 의 서머타임(``dst()``).
- **정의**: 달력 변환은 일대일이라 왕복하면 제자리, 같은 UTC 순간의 절입 비교는 시간대와 상관없음.
- **두 입구의 호환**: ``Asia/Seoul`` 을 붙인 ``datetime`` 과 같은 벽시계의 한국 기록(정확도의 독립 검증은 다른
  테스트가 맡음).

예시는 고정 시드로 고릅니다(``derandomize=True``) — 같은 실행 범위(같은 커밋, 같은 테스트 선택)면 늘 같은 입력을 봐서
CI 가 실행마다 통과·실패를 오가지 않습니다. 다만 hypothesis 는 약 5% 확률로 그때 ``sys.modules`` 에 올라온 로컬 모듈의
상수를 입력으로 뽑으므로, 이 파일만 돌릴 때와 전체를 모아 돌릴 때 고르는 입력이 다를 수 있습니다(6.170 에 이 수집을
끄는 공개 설정은 없음). 실패를 재현할 때는 실패 출력(``Falsifying example``)에 찍힌 인자를 쓰고, 그 입력을 예시 기반
테스트로 옮겨 고정하세요. 예시 데이터베이스는 쓰지 않습니다(``database=None``) — 상수 캐시 때문에 ``.hypothesis/``
디렉터리는 생길 수 있지만, 그 안의 ``.gitignore`` 가 스스로를 무시합니다.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone
from itertools import pairwise
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    DayBoundary,
    Gender,
    InvalidInputError,
    LunarDate,
    Pillar,
    calculate_four_pillars,
    calculate_four_pillars_from_datetime,
    get_day_pillar,
    get_solar_terms_of_year,
    is_valid_solar_date,
    lunar_to_solar,
    solar_to_lunar,
)

#: 모든 속성 테스트의 설정 — 고정 시드, 예시 데이터베이스 없음, 마감 시간 없음(즉석 절기 계산은 한 번에 수십 ms).
PROPERTY = settings(max_examples=150, derandomize=True, database=None, deadline=None)
#: 즉석 천문 계산을 부르는 무거운 속성 — 예시를 줄입니다.
HEAVY_PROPERTY = settings(PROPERTY, max_examples=30)

#: 율리우스 적일 = 서기 1년 1월 1일 기준 서수 + 1721425, 60갑자 번호 = (JDN + 49) mod 60
ORDINAL_TO_JDN = 1721425
JDN_TO_SEXAGENARY = 49


def _seoul() -> ZoneInfo | None:
    try:
        return ZoneInfo("Asia/Seoul")
    except ZoneInfoNotFoundError:
        return None


SEOUL = _seoul()
requires_tzdata = pytest.mark.skipif(SEOUL is None, reason="IANA 시간대 DB 가 없는 환경")

#: 음력 표가 덮는 양력 날짜(음력 1391-01-01 ~ 2100-12-29) — 왕복은 무작위 표본 대신 하루하루 전수로 봅니다
LUNAR_FIRST_SOLAR = date(1391, 2, 13)
LUNAR_LAST_SOLAR = date(2101, 1, 28)
#: 사주가 받는 분 단위 벽시계(1800~2300년)
saju_minutes = st.datetimes(min_value=datetime(1800, 1, 1), max_value=datetime(2300, 12, 31, 23, 59)).map(
    lambda t: t.replace(second=0, microsecond=0)
)
#: 절입(매달 3~9일 무렵)에서 멀리 떨어진 날 — 그 달의 월지가 양력 달로 정해집니다
mid_month_days = st.builds(date, st.integers(1800, 2300), st.integers(1, 12), st.integers(12, 28))
#: 시·분 단위로만 움직이는 고정 UTC 오프셋(±23:59)
fixed_offsets = st.integers(-(24 * 60 - 1), 24 * 60 - 1).map(lambda m: timezone(timedelta(minutes=m)))
#: 그레고리력 평년의 달 길이(1월 … 12월)
MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
#: 정수 자리의 정수 — 달력 근처와 C long 을 넘는 아주 큰 수·음수까지
calendar_ints = st.one_of(st.integers(-5, 10_005), st.integers(min_value=2**63), st.integers(max_value=-(2**63)))
GENDERS: list[Gender | None] = [None, "male", "female"]
BOUNDARIES: list[DayBoundary] = ["midnight", "jasi", "splitJasi"]
genders = st.sampled_from(GENDERS)
boundaries = st.sampled_from(BOUNDARIES)


def _sexagenary(pillar: Pillar) -> int:
    """기둥 → 60갑자 번호(갑자 = 0). 천간 번호 s, 지지 번호 b 에서 n ≡ s (mod 10), n ≡ b (mod 12) 인 유일한 n."""
    stem = HEAVENLY_STEMS.index(pillar.heavenly_stem)
    branch = EARTHLY_BRANCHES.index(pillar.earthly_branch)
    return next(n for n in range(60) if n % 10 == stem and n % 12 == branch)


def _pair(index: int) -> tuple[str, str]:
    """60갑자 번호 → (천간, 지지)."""
    return HEAVENLY_STEMS[index % 10], EARTHLY_BRANCHES[index % 12]


def _jdn(day: date) -> int:
    return day.toordinal() + ORDINAL_TO_JDN


# ---------------------------------------------------------------- 달력 변환 (정의: 일대일)


def _lunar_table_days() -> list[date]:
    return [LUNAR_FIRST_SOLAR + timedelta(days=n) for n in range((LUNAR_LAST_SOLAR - LUNAR_FIRST_SOLAR).days + 1)]


def _round_trip(day: date) -> date:
    lunar = solar_to_lunar(day.year, day.month, day.day)
    back = lunar_to_solar(lunar.year, lunar.month, lunar.day, leap_month=lunar.is_leap_month)
    return date(back.year, back.month, back.day)


def _follows(a: LunarDate, b: LunarDate) -> bool:
    """음력 ``b`` 가 ``a`` 다음 날인지 — 같은 달의 다음 날, 또는 그믐(29·30일) 다음의 새 달 초하루.

    새 달은 평달 다음의 같은 번호 윤달, 다음 번호 평달(12월 다음은 이듬해 1월) 가운데 하나입니다(정의).
    """
    same_month = (b.year, b.month, b.is_leap_month, b.day) == (a.year, a.month, a.is_leap_month, a.day + 1)
    next_months = {(a.year, a.month + 1, False) if a.month < 12 else (a.year + 1, 1, False)}
    next_months |= set() if a.is_leap_month else {(a.year, a.month, True)}
    new_month = b.day == 1 and a.day in (29, 30) and (b.year, b.month, b.is_leap_month) in next_months
    return same_month or new_month


def test_every_solar_day_in_the_lunar_table_round_trips() -> None:
    # given
    # 음력 표가 덮는 양력 날짜 하루하루(약 26만 일) — 무작위 표본은 첫해에 몰려 전수로 봅니다.
    days = _lunar_table_days()

    # when
    mismatches = [day for day in days if _round_trip(day) != day]

    # then
    assert (len(days), mismatches) == (259_307, [])  # 1391-02-13 ~ 2101-01-28 의 날 수


def test_consecutive_solar_days_are_the_next_lunar_day_or_a_new_month_first() -> None:
    # given
    lunar = [solar_to_lunar(d.year, d.month, d.day) for d in _lunar_table_days()]

    # when
    broken = [(a, b) for a, b in pairwise(lunar) if not _follows(a, b)]

    # then
    assert broken == []


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _expected_valid(year: int, month: int, day: int) -> bool:
    """그레고리력의 윤년 규칙(4·100·400)과 달 길이로 따진 1~9999년 날짜의 유효성 — 파이썬 ``date`` 를 쓰지 않습니다."""
    return (
        1 <= year <= 9999
        and 1 <= month <= 12
        and 1 <= day <= MONTH_DAYS[month - 1] + (1 if month == 2 and _is_leap(year) else 0)
    )


@PROPERTY
@given(year=calendar_ints, month=st.integers(-1, 14), day=st.integers(-1, 33))
@example(year=2000, month=2, day=29)
@example(year=1900, month=2, day=29)
@example(year=2024, month=2, day=29)
@example(year=2023, month=2, day=29)
def test_valid_solar_date_follows_the_gregorian_leap_year_rule(year: int, month: int, day: int) -> None:
    # when
    ours = is_valid_solar_date(year, month, day)

    # then
    assert ours == _expected_valid(year, month, day)


@PROPERTY
@given(
    bad=st.one_of(st.booleans(), st.floats(), st.text(max_size=3), st.none()),
    position=st.integers(0, 2),
)
def test_non_int_date_parts_are_simply_not_valid(bad: object, position: int) -> None:
    # 정수가 아닌 인자(bool·float 포함)는 예외 없이 False 라는 공개 계약(docs/reference.md).
    # given
    parts = [bad if i == position else value for i, value in enumerate((2000, 2, 29))]

    # when
    ours = is_valid_solar_date(*parts)

    # then
    assert ours is False


# ---------------------------------------------------------------- 일진 (규칙: 하루 한 칸, 60일 주기)


@PROPERTY
@given(day=st.dates(min_value=date(1, 1, 1), max_value=date(9999, 12, 31) - timedelta(days=60)))
def test_day_pillar_advances_one_step_per_day_and_repeats_every_sixty_days(day: date) -> None:
    # given
    nxt, cycle = day + timedelta(days=1), day + timedelta(days=60)

    # when
    pillars = [_sexagenary(get_day_pillar(d.year, d.month, d.day)) for d in (day, nxt, cycle)]

    # then
    assert (pillars[1] - pillars[0]) % 60 == 1
    assert pillars[2] == pillars[0]


@PROPERTY
@given(day=st.dates(min_value=date(1, 1, 1), max_value=date(9999, 12, 31)))
def test_day_pillar_is_the_julian_day_number_rule(day: date) -> None:
    # when
    pillar = get_day_pillar(day.year, day.month, day.day)

    # then
    assert (pillar.heavenly_stem, pillar.earthly_branch) == _pair(_jdn(day) + JDN_TO_SEXAGENARY)


# ---------------------------------------------------------------- 네 기둥 (규칙: 연주·오호둔·일진·시진·오자둔)


@PROPERTY
@given(day=mid_month_days)
def test_year_and_month_pillars_follow_the_year_rule_and_five_tigers_away_from_jeol(day: date) -> None:
    # 절(節)은 매달 3~9일 무렵이라 12~28일은 그 달의 절 뒤·다음 절 앞입니다. 입춘(2월 초) 전인 1월은 앞 해입니다.
    # 월지 번호(자 = 0)는 양력 달 번호 mod 12(1월 축 … 12월 자), 월간은 연간의 오호둔(갑·기년 인월 = 병).
    # given
    saju_year = day.year - 1 if day.month == 1 else day.year
    year_index = (saju_year - 4) % 60
    month_branch = day.month % 12
    tiger_stem = (year_index % 10 % 5) * 2 + 2
    month_stem = (tiger_stem + (month_branch - 2) % 12) % 10

    # when
    saju = calculate_four_pillars(day.year, day.month, day.day, 12, 0)

    # then
    assert (saju.year.heavenly_stem, saju.year.earthly_branch) == _pair(year_index)
    assert (saju.month.heavenly_stem, saju.month.earthly_branch) == (
        HEAVENLY_STEMS[month_stem],
        EARTHLY_BRANCHES[month_branch],
    )


@requires_tzdata
@PROPERTY
@given(wall=saju_minutes)
@example(wall=datetime(1800, 1, 1, 0, 0))
@example(wall=datetime(1908, 3, 31, 23, 59))  # 서울 지방평균시의 마지막 날
@example(wall=datetime(1954, 3, 21, 0, 30))  # UTC+8:30 시절
@example(wall=datetime(1987, 5, 10, 2, 30))  # 서머타임이 시작하며 건너뛴 시각
@example(wall=datetime(1987, 7, 1, 0, 30))  # 서머타임 — 표준시로는 전날 23:30
@example(wall=datetime(1987, 10, 11, 2, 30))  # 서머타임이 끝나며 두 번 나온 시각(앞 순간)
@example(wall=datetime(2300, 12, 31, 23, 59))
def test_day_and_hour_pillars_follow_the_day_rule_and_five_rats_on_the_standard_clock(wall: datetime) -> None:
    # 날짜와 시진은 그 시대의 표준시(한국 벽시계 − 그때의 서머타임, IANA)로 정합니다. 자정 기준 일진은 그날의 JDN 규칙,
    # 시지는 자시 23시부터 두 시간씩, 시간은 오자둔(갑·기일 자시 = 갑자)입니다. 한국 기록은 겹친 시각을 앞
    # 순간(fold=0)으로 읽습니다.
    # given
    assert SEOUL is not None
    standard = wall - (wall.replace(tzinfo=SEOUL).dst() or timedelta(0))
    day_index = (_jdn(standard.date()) + JDN_TO_SEXAGENARY) % 60
    hour_branch = (standard.hour + 1) // 2 % 12
    hour_stem = ((day_index % 10 % 5) * 2 + hour_branch) % 10

    # when
    saju = calculate_four_pillars(wall.year, wall.month, wall.day, wall.hour, wall.minute)

    # then
    assert (saju.day.heavenly_stem, saju.day.earthly_branch) == _pair(day_index)
    assert (saju.hour.heavenly_stem, saju.hour.earthly_branch) == (
        HEAVENLY_STEMS[hour_stem],
        EARTHLY_BRANCHES[hour_branch],
    )


# ---------------------------------------------------------------- 시간대 (정의: 절입은 순간으로 비교)


@PROPERTY
@given(
    instant=st.datetimes(min_value=datetime(1801, 1, 1), max_value=datetime(2299, 12, 31), timezones=st.just(UTC)),
    a=fixed_offsets,
    b=fixed_offsets,
)
def test_same_instant_gives_the_same_year_and_month_in_any_time_zone(
    instant: datetime, a: timezone, b: timezone
) -> None:
    # when
    first = calculate_four_pillars_from_datetime(instant.astimezone(a))
    second = calculate_four_pillars_from_datetime(instant.astimezone(b))

    # then
    assert (first.year, first.month) == (second.year, second.month)


@requires_tzdata
@PROPERTY
@given(wall=saju_minutes, gender=genders, boundary=boundaries)
def test_seoul_time_zone_matches_the_korean_record_of_the_same_wall_clock(
    wall: datetime, gender: Gender | None, boundary: DayBoundary
) -> None:
    # 두 입구의 호환(fold=0 은 겹친 시각의 앞 순간 — 한국 기록 입구와 같은 선택).
    # given
    aware = wall.replace(tzinfo=SEOUL)

    # when
    korean = calculate_four_pillars(
        wall.year, wall.month, wall.day, wall.hour, wall.minute, day_boundary=boundary, gender=gender
    )
    aware_result = calculate_four_pillars_from_datetime(aware, day_boundary=boundary, gender=gender)

    # then
    assert korean == aware_result


# ---------------------------------------------------------------- 절입 (정의: 시간순)


@HEAVY_PROPERTY
@given(year=st.integers(2, 9998))
@example(year=1798)  # 즉석 계산 → 표(1799년 소한)로 넘어가는 경계
@example(year=1799)
@example(year=2300)
@example(year=2301)  # 표(2301년 동지) → 즉석 계산(2302년 소한)으로 넘어가는 경계
def test_solar_terms_are_in_time_order_within_and_across_years(year: int) -> None:
    # 이웃 절기 사이는 태양이 황경 15° 를 가는 시간입니다. 지구 궤도 이심률 때문에 근일점(1월 초) 무렵 약 14.7일,
    # 원일점(7월 초) 무렵 약 15.7일이고(케플러 제2법칙), 경계에 여유를 두어 14.5~16일로 봅니다. 참고로 1~9999년
    # 이웃 절기 239,975쌍의 실측은 14.690~15.760일입니다 — 잰 방법: get_solar_term(y, i).date 를 y = 1~9999, i = 0~23
    # 차례로 늘어놓고 이웃한 둘의 차를 일 단위로 구해 최솟값·최댓값을 봅니다(약 25초).
    # when
    terms = [*get_solar_terms_of_year(year), get_solar_terms_of_year(year + 1)[0]]

    # then
    assert all(a.date < b.date for a, b in pairwise(terms))
    assert all(timedelta(days=14.5) < b.date - a.date < timedelta(days=16) for a, b in pairwise(terms))


# ---------------------------------------------------------------- 입력 검증 (타입은 TypeError, 값은 InvalidInputError)


@PROPERTY
@given(
    bad=st.one_of(
        st.floats(allow_nan=False, allow_infinity=False),
        st.booleans(),
        st.text(max_size=4),
        st.none(),
    )
)
def test_non_int_year_is_a_type_error(bad: object) -> None:
    # when & then
    with pytest.raises(TypeError):
        calculate_four_pillars(bad, 1, 1, 12, 0)  # ty: ignore[no-matching-overload] — 잘못된 타입을 일부러 넘김


@PROPERTY
@given(year=st.one_of(st.integers(max_value=1799), st.integers(min_value=2301)))
def test_year_outside_1800_to_2300_is_an_invalid_input(year: int) -> None:
    # when & then
    with pytest.raises(InvalidInputError):
        calculate_four_pillars(year, 1, 1, 12, 0)
