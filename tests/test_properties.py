"""속성 기반 테스트 — 무작위 입력에서 늘 성립해야 하는 규칙(hypothesis).

예시 기반 테스트가 고른 몇 점 대신, 규칙이 정한 관계를 무작위 입력 전체에서 확인합니다. 기대값은 구현을 돌려 얻지
않습니다 — 각 테스트의 근거는 다음 셋 가운데 하나입니다(AGENTS.md §6.4).

- **규칙·산술**: 일진 ``(율리우스 적일 + 49) mod 60``, 연주 ``(사주 연도 − 4) mod 60``(서기 4년 갑자), 오호둔·오자둔,
  시진(자시 23시 시작), 절입 날짜의 범위(절은 매달 3~9일 무렵).
- **정의**: 달력 변환은 일대일이라 왕복하면 제자리, 같은 UTC 순간의 절입 비교는 시간대와 상관없음, JSON 텍스트를 다시
  읽으면 같은 값, 결과 모델은 불변.
- **두 입구의 호환**: ``Asia/Seoul`` 을 붙인 ``datetime`` 과 같은 벽시계의 한국 기록(정확도의 독립 검증은 다른
  테스트가 맡음).

예시는 고정 시드로 고릅니다(``derandomize=True``) — CI 에서 실행마다 다른 입력이 나와 같은 커밋이 통과·실패를 오가지
않게 합니다. 예시 데이터베이스(``.hypothesis/``)는 쓰지 않습니다. 실패하면 hypothesis 가 줄인 최소 입력을 출력하니 그
입력을 예시 기반 테스트로 옮겨 고정하세요.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import UTC, date, datetime, timedelta, timezone
from itertools import pairwise
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    DayBoundary,
    Gender,
    InvalidInputError,
    LunarDate,
    Pillar,
    SolarDate,
    calculate_four_pillars,
    calculate_four_pillars_from_datetime,
    get_day_pillar,
    get_solar_terms_of_year,
    is_valid_solar_date,
    lunar_to_solar,
    solar_to_lunar,
    to_json,
    to_json_dict,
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

#: 음력 표가 덮는 양력 날짜(음력 1391-01-01 ~ 2100-12-29)
lunar_table_days = st.dates(min_value=date(1391, 2, 13), max_value=date(2101, 1, 28))
#: 사주가 받는 분 단위 벽시계(1800~2300년)
saju_minutes = st.datetimes(min_value=datetime(1800, 1, 1), max_value=datetime(2300, 12, 31, 23, 59)).map(
    lambda t: t.replace(second=0, microsecond=0)
)
#: 한국 시계가 UTC+9 하나뿐이고 서머타임도 없는 구간(1989~2300년)의 분 단위 벽시계 — 시진·일진을 벽시계로 바로 셉니다
plain_kst_minutes = st.datetimes(min_value=datetime(1989, 1, 1), max_value=datetime(2300, 12, 31, 23, 59)).map(
    lambda t: t.replace(second=0, microsecond=0)
)
#: 절입(매달 3~9일 무렵)에서 멀리 떨어진 날 — 그 달의 월지가 양력 달로 정해집니다
mid_month_days = st.builds(date, st.integers(1800, 2300), st.integers(1, 12), st.integers(12, 28))
#: 시·분 단위로만 움직이는 고정 UTC 오프셋(±23:59)
fixed_offsets = st.integers(-(24 * 60 - 1), 24 * 60 - 1).map(lambda m: timezone(timedelta(minutes=m)))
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


@PROPERTY
@given(day=lunar_table_days)
def test_solar_to_lunar_and_back_returns_the_same_day(day: date) -> None:
    # when
    lunar = solar_to_lunar(day.year, day.month, day.day)
    back = lunar_to_solar(lunar.year, lunar.month, lunar.day, leap_month=lunar.is_leap_month)

    # then
    assert back == SolarDate(day.year, day.month, day.day)


@PROPERTY
@given(year=st.integers(1391, 2100), month=st.integers(1, 12), day=st.integers(1, 29))
def test_lunar_to_solar_and_back_returns_the_same_lunar_day(year: int, month: int, day: int) -> None:
    # 음력 달은 29일 또는 30일이라 평달의 1~29일은 표 범위 안 어느 해·달에나 있습니다(규칙).
    # when
    solar = lunar_to_solar(year, month, day)
    back = solar_to_lunar(solar.year, solar.month, solar.day)

    # then
    assert back == LunarDate(year, month, day, is_leap_month=False)


@PROPERTY
@given(day=st.dates(min_value=date(1391, 2, 14), max_value=date(2101, 1, 28)))
def test_consecutive_solar_days_are_consecutive_or_a_new_lunar_month(day: date) -> None:
    # 음력 날짜는 하루에 한 칸씩 가거나, 새 달의 초하루로 넘어갑니다(정의).
    # given
    before = day - timedelta(days=1)

    # when
    a = solar_to_lunar(before.year, before.month, before.day)
    b = solar_to_lunar(day.year, day.month, day.day)

    # then
    assert (b.year, b.month, b.is_leap_month, b.day) == (a.year, a.month, a.is_leap_month, a.day + 1) or (
        b.day == 1 and a.day in (29, 30)
    )


@PROPERTY
@given(year=st.integers(-5, 10_005), month=st.integers(-1, 14), day=st.integers(-1, 33))
def test_valid_solar_date_matches_the_gregorian_calendar(year: int, month: int, day: int) -> None:
    # 그레고리력의 정의(파이썬 date 가 같은 정의)와 같아야 합니다.
    # when
    ours = is_valid_solar_date(year, month, day)

    # then
    assert ours == _is_gregorian(year, month, day)


def _is_gregorian(year: int, month: int, day: int) -> bool:
    try:
        date(year, month, day)
    except ValueError:
        return False
    return True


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


@PROPERTY
@given(wall=plain_kst_minutes)
def test_day_and_hour_pillars_follow_the_day_rule_and_five_rats_on_a_plain_kst_clock(wall: datetime) -> None:
    # 1989년부터는 한국 시계가 UTC+9 하나뿐이라 벽시계가 곧 표준시입니다. 자정 기준 일진은 그날의 JDN 규칙, 시지는
    # 자시 23시부터 두 시간씩, 시간은 오자둔(갑·기일 자시 = 갑자)입니다.
    # given
    day_index = (_jdn(wall.date()) + JDN_TO_SEXAGENARY) % 60
    hour_branch = (wall.hour + 1) // 2 % 12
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
def test_solar_terms_are_in_time_order_within_and_across_years(year: int) -> None:
    # when
    terms = [*get_solar_terms_of_year(year), get_solar_terms_of_year(year + 1)[0]]

    # then
    assert all(a.date < b.date for a, b in pairwise(terms))
    assert all(timedelta(days=13) < b.date - a.date < timedelta(days=17) for a, b in pairwise(terms))


# ---------------------------------------------------------------- 결과 모델 (정의: JSON 왕복·불변)


@PROPERTY
@given(wall=saju_minutes, gender=genders, boundary=boundaries)
def test_json_text_reads_back_to_the_same_data(wall: datetime, gender: Gender | None, boundary: DayBoundary) -> None:
    # given
    saju = calculate_four_pillars(
        wall.year, wall.month, wall.day, wall.hour, wall.minute, day_boundary=boundary, gender=gender
    )

    # when
    parsed = json.loads(to_json(saju))

    # then
    assert parsed == to_json_dict(saju)


@PROPERTY
@given(wall=saju_minutes, gender=genders, field=st.sampled_from(["year", "day", "relations", "luck_pillars"]))
def test_results_are_frozen_and_hold_tuples(wall: datetime, gender: Gender | None, field: str) -> None:
    # given
    saju = calculate_four_pillars(wall.year, wall.month, wall.day, wall.hour, wall.minute, gender=gender)
    values = [getattr(saju, f.name) for f in dataclasses.fields(saju)]

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(saju, field, saju.month)
    assert not any(isinstance(v, list | dict | set) for v in values)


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
