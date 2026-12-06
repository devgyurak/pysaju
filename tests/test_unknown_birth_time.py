"""생시를 모를 때의 삼주(연·월·일주) — ``calculate_four_pillars(year, month, day)``.

기대값의 출처는 다음뿐입니다.

- 간지 규칙·산술 — 연주(서기 4년 갑자), 오호둔(월주), 일진의 60일 주기, 십신·지장간·12운성·12신살·납음·합충·신살의 표
- KASI 역서 — 2021년 입춘 2월 3일 23:59, 2025년 경칩 3월 5일 17:07·춘분 3월 20일 18:01
- IANA tz database(파이썬 ``zoneinfo``) — 한국 시계의 서머타임으로 건너뛰거나 두 번 나온 시각, 하루의 길이

정해진 시각을 하나 대입한 값과 비교할 때는 연·월·일주와 시주에 기대지 않는 필드만 맞댑니다.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from datetime import date, datetime, timedelta
from functools import cache
from zoneinfo import ZoneInfo

import pytest

from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    InvalidInputError,
    LuckPillarOrder,
    Pillar,
    SajuResult,
    ThreePillars,
    ThreePillarsResult,
    ThreePillarTwelveSpiritChart,
    TrueSolarTime,
    calculate_four_pillars,
    find_relations,
    find_revealed_stems,
    find_roots,
    find_spirits,
    get_climate_yongsin,
    get_daily_luck,
    get_day_master_strength,
    get_element_counts,
    get_monthly_luck,
    get_solar_term,
    get_yearly_luck,
)
from pysaju.options import DayBoundary, Gender
from pysaju.solar_time.civil import korea_day_spans
from tests.clock import from_unix

SEOUL = ZoneInfo("Asia/Seoul")


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 타입을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


def _names(result: ThreePillars) -> tuple[str, str, str]:
    return result.year.korean, result.month.korean, result.day.korean


def _cycle_after(name: str, days: int) -> str:
    """간지 ``name`` 의 ``days`` 칸 뒤 간지 — 일진은 하루에 한 칸씩 60일 주기로 돕니다."""
    start = next(i for i in range(60) if HEAVENLY_STEMS[i % 10] + EARTHLY_BRANCHES[i % 12] == name)
    index = (start + days) % 60
    return HEAVENLY_STEMS[index % 10] + EARTHLY_BRANCHES[index % 12]


# ---------------------------------------------------------------- 대표 사례


def test_unknown_time_returns_only_the_three_pillars_of_the_date() -> None:
    # when
    result = calculate_four_pillars(1987, 3, 8)

    # then
    assert isinstance(result, ThreePillarsResult)
    assert not isinstance(result, SajuResult)
    assert str(result) == "정묘연주, 계묘월주, 병진일주"
    assert result.hour is None
    assert len(result.pillars) == 3


def test_explicit_none_hour_and_minute_mean_unknown_time() -> None:
    # when
    result = calculate_four_pillars(1987, 3, 8, None, None)

    # then
    assert _names(result) == ("정묘", "계묘", "병진")


def test_known_time_still_returns_the_four_pillar_result() -> None:
    # when
    result = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    assert isinstance(result, SajuResult)
    assert result.hour.korean == "임진"


def test_unknown_time_is_not_filled_with_any_hour() -> None:
    # 1987-03-08 은 정묘·계묘·병진. 여섯 글자 정(화)·계(수)·병(화)·묘(목)·묘(목)·진(토)는 목 2·화 2·토 1·금 0·수 1
    # 입니다. 같은 날 0시(병일 자시 = 무자)는 득령만 얻어 신약, 12시(갑오)는 갑·오가 일간을 도와 득세까지 얻어
    # 신강 — 시각을 하나 대입했다면 오행 합계가 8 이 되고 강약이 그 시각 쪽으로 정해집니다.
    # when
    unknown = calculate_four_pillars(1987, 3, 8)
    midnight = calculate_four_pillars(1987, 3, 8, 0, 0)
    noon = calculate_four_pillars(1987, 3, 8, 12, 0)

    # then
    assert (unknown.element_counts.wood, unknown.element_counts.fire, unknown.element_counts.earth) == (2, 2, 1)
    assert (unknown.element_counts.metal, unknown.element_counts.water, unknown.element_counts.total) == (0, 1, 6)
    assert unknown.strength is None
    assert (midnight.hour.korean, midnight.strength.level) == ("무자", "신약")
    assert (noon.hour.korean, noon.strength.level) == ("갑오", "신강")


# ---------------------------------------------------------------- 날짜 경계


def test_lichun_day_raises_because_year_and_month_pillars_split() -> None:
    # KASI 역서: 2021년 입춘은 2월 3일 23:59. 그날 23:59 전 출생은 경자년 기축월, 뒤는 신축년 경인월입니다.
    # when & then
    with pytest.raises(InvalidInputError, match=r"2021-02-03 의 연주·월주가 .*23:59\(한국 시계\)에 입춘이"):
        calculate_four_pillars(2021, 2, 3)


def test_day_after_a_last_minute_lichun_is_entirely_the_new_year() -> None:
    # 입춘(2월 3일 23:59)이 하루 전에 지났으므로 2월 4일은 모든 출생이 신축년(2021 − 4 = 2017, 60 으로 나눈 나머지 37)·
    # 경인월(신년의 인월은 오호둔으로 경인)입니다.
    # when
    result = calculate_four_pillars(2021, 2, 4)

    # then
    assert (result.year.korean, result.month.korean) == ("신축", "경인")


def test_other_jeol_day_raises_because_only_the_month_pillar_splits() -> None:
    # KASI 역서: 2025년 경칩은 3월 5일 17:07
    # when & then
    with pytest.raises(InvalidInputError, match=r"2025-03-05 의 월주가 .*17:07\(한국 시계\)에 경칩이"):
        calculate_four_pillars(2025, 3, 5)


def test_middle_term_day_keeps_one_month_pillar() -> None:
    # KASI 역서: 2025년 춘분은 3월 20일 18:01. 중기는 달을 열지 않으므로 그날도 경칩이 연 묘월(을년 → 기묘)입니다.
    # when
    result = calculate_four_pillars(2025, 3, 20)

    # then
    assert (result.year.korean, result.month.korean) == ("을사", "기묘")


@pytest.mark.parametrize(
    ("term", "day_before", "day_of", "months"),
    [
        # 2141 신축년(2137 mod 60 = 37): 묘월 신묘 → 청명이 연 진월 임진
        ((2141, 6), (2141, 4, 4), (2141, 4, 5), ("신묘", "임진")),
        # 2286 병인년(2282 mod 60 = 2): 인월 경인 → 경칩이 연 묘월 신묘
        ((2286, 4), (2286, 3, 5), (2286, 3, 6), ("경인", "신묘")),
    ],
)
def test_jeol_at_the_first_moment_of_the_day_leaves_both_days_fixed(
    term: tuple[int, int],
    day_before: tuple[int, int, int],
    day_of: tuple[int, int, int],
    months: tuple[str, str],
) -> None:
    # 절입이 그날 0시 정각(첫 순간)이면 그날의 모든 출생은 절입과 같거나 뒤, 전날의 모든 출생은 앞입니다.
    # 1799~2301년 절기 표(한국 표준시 UTC+9 로 봄)에서 0시 정각에 드는 절은 이 둘뿐이고(ΔT 스냅샷을 갱신해 절입이
    # 움직이면 이 사례를 다시 찾으세요), 첫 확인이 그 전제입니다.
    # given
    jeol = get_solar_term(*term).date.astimezone(SEOUL)

    # when
    before = calculate_four_pillars(*day_before)
    of = calculate_four_pillars(*day_of)

    # then
    assert (jeol.year, jeol.month, jeol.day, jeol.hour, jeol.minute) == (*day_of, 0, 0)
    assert (before.month.korean, of.month.korean) == months


def test_daylight_saving_day_raises_because_the_day_pillar_splits() -> None:
    # IANA: 1987-05-20 은 서머타임(UTC+10). 기록 00:30 은 표준시로 19일 23:30 이라 일주가 전날 일진입니다.
    # when & then
    with pytest.raises(InvalidInputError, match=r"1987-05-20 의 일주가 정해지지 않습니다 — 서머타임"):
        calculate_four_pillars(1987, 5, 20)


def test_the_day_daylight_saving_starts_skips_the_missing_hour() -> None:
    # IANA: 1987-05-10 02:00 에 시계가 03:00 으로 뜁니다. 서머타임 시각(03:00~)을 표준시로 옮겨도 02:00~ 로 같은
    # 날이고, 0~1시는 아직 표준시라 일주가 갈리지 않습니다. 일진은 병진(3월 8일)에서 63일 뒤, 월은 입하(5월 6일)가 연
    # 사월(정년 → 을사)입니다.
    # when
    result = calculate_four_pillars(1987, 5, 10)

    # then
    assert _names(result) == ("정묘", "을사", _cycle_after("병진", 63))


def test_the_day_daylight_saving_ends_counts_both_repeated_hours() -> None:
    # IANA: 1987-10-11 03:00(서머타임)에 시계가 02:00 으로 돌아가 02시대가 두 번 나오고, 그날 0시대는 아직
    # 서머타임이라 표준시로 전날입니다. 다음 날부터는 표준시뿐입니다.
    # when & then
    with pytest.raises(InvalidInputError, match="1987-10-11 의 일주가"):
        calculate_four_pillars(1987, 10, 11)


def test_the_day_after_daylight_saving_ends_is_fixed() -> None:
    # 1987-10-12 의 일진은 병진(3월 8일)에서 218일 뒤, 월은 한로(10월 9일)가 연 술월(정년 → 경술)입니다.
    # when
    result = calculate_four_pillars(1987, 10, 12)

    # then
    assert _names(result) == ("정묘", "경술", _cycle_after("병진", 218))


@pytest.mark.parametrize(
    ("day", "hours"),
    [
        ((1987, 5, 10), 23),  # 02:00 → 03:00 으로 한 시간 건너뜀
        ((1987, 10, 11), 25),  # 03:00 → 02:00 으로 한 시간 두 번
        ((1948, 6, 1), 23),  # 0시에 시계가 1시로 — 0시대가 없음
        ((1948, 9, 12), 25),  # 13일 0시(서머타임)에 12일 23시로 돌아감
        ((1987, 3, 8), 24),
    ],
)
def test_korean_day_spans_cover_every_moment_the_clock_showed_that_date(day: tuple[int, int, int], hours: int) -> None:
    # given
    first = datetime(*day, tzinfo=SEOUL).timestamp()
    following = datetime.combine(date(*day) + timedelta(days=1), datetime.min.time(), SEOUL).timestamp()

    # when
    spans = korea_day_spans(*day)

    # then
    assert (spans[0].first, spans[-1].last + 1) == (first, following)
    assert sum(span.last - span.first + 1 for span in spans) == hours * 3600


def _pillars_split_by_zoneinfo(day: date) -> tuple[bool, bool]:
    """``zoneinfo`` 와 공개 절기 표로 다시 따진 (연·월주가 갈리는지, 일주가 갈리는지).

    그날 0시(``fold=0``)부터 다음 날 0시 전까지가 그 날짜를 가리킨 순간이고, 그 사이(첫 순간 제외)에 절(節)이 들면
    월주가 갈립니다. 첫 순간에 서머타임이면 0시대 기록이 표준시로 전날이라 일주가 갈립니다.
    """
    start = datetime.combine(day, datetime.min.time(), SEOUL).timestamp()
    end = datetime.combine(day + timedelta(days=1), datetime.min.time(), SEOUL).timestamp()
    month_split = any(start < jeol < end for jeol in _jeol_timestamps(day.year))
    return month_split, bool(datetime.combine(day, datetime.min.time(), SEOUL).dst())


@cache
def _jeol_timestamps(year: int) -> tuple[float, ...]:
    """``year`` 와 그 전해의 절(節) 열둘씩 — 절입 순간의 유닉스 초."""
    return tuple(get_solar_term(y, index).date.timestamp() for y in (year - 1, year) for index in range(0, 24, 2))


def _fixed_by_library(day: date) -> bool:
    try:
        calculate_four_pillars(day.year, day.month, day.day)
    except InvalidInputError:
        return False
    return True


def test_fixed_dates_match_an_independent_reading_of_the_korean_clock() -> None:
    # 서머타임·UTC+8:30 시절을 모두 지나는 1946~1990년의 하루하루를, ``zoneinfo`` 와 절기 표로 다시 따진 결과와
    # 맞댑니다. 절(節)과 연주가 바뀌는 입춘 모두 "날짜 안에서 갈리면 오류" 하나의 규칙입니다.
    # given
    days = [date(1946, 1, 1) + timedelta(days=n) for n in range((date(1991, 1, 1) - date(1946, 1, 1)).days)]

    # when
    mismatches = [day for day in days if _fixed_by_library(day) == any(_pillars_split_by_zoneinfo(day))]

    # then
    assert mismatches == []


def test_old_seoul_mean_time_day_is_fixed() -> None:
    # IANA: 서울 지방평균시(UTC+8:27:52)가 1908-04-01 0시 정각에 UTC+8:30 으로 바뀌어 시계가 00:02:08 로 뜁니다. 그날
    # 시계가 가리킨 순간은 처음부터 UTC+8:30 한 구간(23시간 57분 52초)이고, 표준시가 바뀔 뿐 서머타임이 아니어서 그날의
    # 기록은 모두 그 날짜입니다. 일진은 1987-03-08 병진에서 28,830일 앞(60 으로 나눈 나머지 30)입니다.
    # given
    first = from_unix(korea_day_spans(1908, 4, 1)[0].first, SEOUL)

    # when
    result = calculate_four_pillars(1908, 4, 1)

    # then
    assert [span.standard_offset for span in korea_day_spans(1908, 4, 1)] == [30600]
    assert (first.hour, first.minute, first.second, first.utcoffset()) == (0, 2, 8, timedelta(minutes=510))
    assert result.day.korean == _cycle_after("병진", -(date(1987, 3, 8) - date(1908, 4, 1)).days)


@pytest.mark.parametrize(
    ("day", "year_month"),
    [
        # 입춘 전이라 1799 기미년(1795 mod 60 = 55), 소한 전이라 자월 — 기년 인월 병인에서 열 달 뒤 병자
        ((1800, 1, 1), ("기미", "병자")),
        # 1912-01-01 0시(UTC+8:30)에 UTC+9 로 바뀜. 1911 신해년(1907 mod 60 = 47) 대설이 연 자월 — 신년 인월 경인 → 경자
        ((1912, 1, 1), ("신해", "경자")),
        # 2300 경진년(2296 mod 60 = 16) 대설이 연 자월 — 경년 인월 무인 → 무자
        ((2300, 12, 31), ("경진", "무자")),
    ],
)
def test_range_edges_and_standard_time_changes_are_fixed(
    day: tuple[int, int, int], year_month: tuple[str, str]
) -> None:
    # when
    result = calculate_four_pillars(*day)

    # then
    assert (result.year.korean, result.month.korean) == year_month
    assert result.day.korean == _cycle_after("병진", (date(*day) - date(1987, 3, 8)).days)


# ---------------------------------------------------------------- 입력


def test_lunar_date_gives_the_same_three_pillars_as_its_solar_day() -> None:
    # 음력 1987-02-09 는 양력 1987-03-08 (KASI)
    # when
    lunar = calculate_four_pillars(1987, 2, 9, lunar=True)

    # then
    assert _names(lunar) == ("정묘", "계묘", "병진")


def test_leap_month_date_gives_the_same_three_pillars_as_its_solar_day() -> None:
    # 음력 2020년 윤4월 15일은 양력 2020-06-06 (KASI)
    # when
    lunar = calculate_four_pillars(2020, 4, 15, lunar=True, leap_month=True)
    solar = calculate_four_pillars(2020, 6, 6)

    # then
    assert _names(lunar) == _names(solar) == ("경자", "임오", "경진")


@pytest.mark.parametrize(("hour", "minute"), [(12, None), (None, 30), (0, None), (None, 0)])
def test_only_one_of_hour_and_minute_is_an_incomplete_time(hour: int | None, minute: int | None) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="hour·minute"):
        _loose(calculate_four_pillars)(1987, 3, 8, hour, minute)


@pytest.mark.parametrize(("hour", "minute"), [(True, None), (None, 1.5), (12.0, None), (None, "30")])
def test_wrong_type_next_to_a_missing_part_is_still_a_type_error(hour: object, minute: object) -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(calculate_four_pillars)(1987, 3, 8, hour, minute)


@pytest.mark.parametrize("boundary", ["jasi", "splitJasi"])
def test_late_zi_day_boundaries_need_a_birth_time(boundary: DayBoundary) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="day_boundary"):
        calculate_four_pillars(1987, 3, 8, day_boundary=boundary)


def test_midnight_day_boundary_is_allowed_without_a_birth_time() -> None:
    # when
    result = calculate_four_pillars(1987, 3, 8, day_boundary="midnight")

    # then
    assert result.day.korean == "병진"


def test_true_solar_time_needs_a_birth_time() -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="true_solar_time"):
        _loose(calculate_four_pillars)(1987, 3, 8, true_solar_time=TrueSolarTime(longitude=127.0))


# ---------------------------------------------------------------- 파생 항목


def test_derived_charts_use_the_three_known_pillars() -> None:
    # 병 일간. 정 겁재·계 정관, 묘(본기 을) 정인·진(본기 무) 식신. 12운성은 병의 장생 인에서 순행해 묘 목욕·진 관대,
    # 12신살은 연지 묘(해묘미, 생지 해)에서 묘 장성·진 반안, 납음은 정묘 노중화·계묘 금박금·병진 사중토.
    # when
    result = calculate_four_pillars(1987, 3, 8)

    # then
    assert (result.ten_gods.year.stem, result.ten_gods.month.stem, result.ten_gods.day.stem) == ("겁재", "정관", "일간")
    assert (result.ten_gods.year.branch, result.ten_gods.day.branch) == ("정인", "식신")
    assert result.hidden_stems.day.stems == ("을", "계", "무")
    assert (result.hidden_stem_ten_gods.day.middle, result.hidden_stem_ten_gods.day.main) == ("정관", "식신")
    assert (result.twelve_stages.year, result.twelve_stages.month, result.twelve_stages.day) == ("목욕", "목욕", "관대")
    assert (result.twelve_spirits.month, result.twelve_spirits.day) == ("장성", "반안")
    assert result.twelve_spirits.positions("장성") == ("year", "month")
    assert (result.nayin.year.name, result.nayin.month.name, result.nayin.day.name) == ("노중화", "금박금", "사중토")
    assert result.void_branches == ("자", "축")


@pytest.mark.parametrize("day", [(1987, 3, 8), (1992, 10, 24), (2003, 10, 30), (1995, 4, 13)])
def test_hour_independent_fields_agree_with_any_known_time(day: tuple[int, int, int]) -> None:
    # 정해진 시각의 결과에서 시주에 기대지 않는 칸(연·월·일 자리, 공망)만 맞댑니다.
    # given
    known = calculate_four_pillars(*day, 12, 0)

    # when
    unknown = calculate_four_pillars(*day)

    # then
    assert _names(unknown) == (known.year.korean, known.month.korean, known.day.korean)
    assert (unknown.ten_gods.year, unknown.ten_gods.month, unknown.ten_gods.day) == (
        known.ten_gods.year,
        known.ten_gods.month,
        known.ten_gods.day,
    )
    assert (unknown.hidden_stems.year, unknown.hidden_stems.month, unknown.hidden_stems.day) == (
        known.hidden_stems.year,
        known.hidden_stems.month,
        known.hidden_stems.day,
    )
    assert (unknown.hidden_stem_ten_gods.month, unknown.twelve_stages.day, unknown.twelve_spirits.month) == (
        known.hidden_stem_ten_gods.month,
        known.twelve_stages.day,
        known.twelve_spirits.month,
    )
    assert (unknown.nayin.year, unknown.nayin.day, unknown.void_branches) == (
        known.nayin.year,
        known.nayin.day,
        known.void_branches,
    )


def test_hidden_stem_element_counts_unpack_the_three_branches() -> None:
    # 천간 정·계·병 + 묘(갑·을) 묘(갑·을) 진(을·계·무): 목 5·화 2·토 1·금 0·수 2
    # when
    counts = get_element_counts(calculate_four_pillars(1987, 3, 8), basis="hidden_stems")

    # then
    assert (counts.wood, counts.fire, counts.earth, counts.metal, counts.water) == (5, 2, 1, 0, 2)


def test_roots_and_reveals_stay_inside_the_three_pillars() -> None:
    # 월간 계는 일지 진의 중기 계에 뿌리를 두고, 진의 중기 계는 월간으로 드러납니다. 병·정(화)은 묘·진에 뿌리가
    # 없습니다.
    # given
    result = calculate_four_pillars(1987, 3, 8)

    # when
    roots = find_roots(result)
    reveals = find_revealed_stems(result)

    # then
    assert [(r.stem_position, r.branch_position, r.slot, r.hidden_stem) for r in roots] == [
        ("month", "day", "middle", "계")
    ]
    assert [(r.branch_position, r.slot, r.stem, r.stem_positions) for r in reveals] == [
        ("day", "middle", "계", ("month",))
    ]


def test_three_pillar_half_combination_can_become_a_three_combination_with_the_hour() -> None:
    # 1987-03-15 는 정묘·계묘·계해(병진에서 7일 뒤). 묘·묘·해에서 해묘 반합 둘이 보이고, 미시(13:30)를 더하면 해묘미
    # 삼합(목)이 되어 그 안의 반합은 내지 않습니다 — 삼주의 반합이 시지에 따라 바뀔 수 있다는 범위.
    # given
    unknown = calculate_four_pillars(1987, 3, 15)
    known = calculate_four_pillars(1987, 3, 15, 13, 30)

    # when
    halves = [(r.members, r.result) for r in unknown.relations if r.kind == "반합"]
    triples = [(r.members, r.result) for r in known.relations if r.kind == "삼합"]

    # then
    assert unknown.day.korean == _cycle_after("병진", 7) == "계해"
    assert halves == [((("year", "묘"), ("day", "해")), "목"), ((("month", "묘"), ("day", "해")), "목")]
    assert triples == [
        ((("year", "묘"), ("day", "해"), ("hour", "미")), "목"),
        ((("month", "묘"), ("day", "해"), ("hour", "미")), "목"),
    ]
    assert [r for r in known.relations if r.kind == "반합"] == []


def test_relations_and_spirits_never_name_the_hour_position() -> None:
    # 1987-03-16 은 정묘·계묘·갑자. 갑의 양인은 묘(연지·월지), 묘월의 월덕은 해묘미 목의 양간 갑(일간)입니다.
    # 갑의 천을귀인(축·미)·문창(사)은 세 지지에 없고 갑자는 괴강이 아닙니다.
    # given
    result = calculate_four_pillars(1987, 3, 16)

    # when
    spirits = [(s.name, s.positions) for s in result.spirits]

    # then
    assert spirits == [("양인", ("year", "month")), ("월덕", ("day",))]
    assert find_spirits(result) == result.spirits
    assert find_relations(result) == result.relations
    assert all(position != "hour" for r in result.relations for position, _ in r.members)


def test_strength_and_balance_yongsin_are_withheld() -> None:
    # when
    result = calculate_four_pillars(1987, 3, 8)

    # then
    assert result.strength is None
    assert result.yongsin.balance is None


@pytest.mark.parametrize("field", ["strength", "balance"])
def test_withheld_values_cannot_be_filled_with_an_hour_dependent_result(field: str) -> None:
    # 강약과 억부용신은 필드가 아니라 늘 None 인 프로퍼티라, 시각을 넣은 결과의 값을 옮겨 넣을 수 없습니다.
    # given
    unknown = calculate_four_pillars(1987, 3, 8)
    noon = calculate_four_pillars(1987, 3, 8, 12, 0)
    targets = {"strength": (unknown, noon.strength), "balance": (unknown.yongsin, noon.yongsin.balance)}
    target, value = targets[field]

    # when & then
    with pytest.raises(TypeError):
        _loose(dataclasses.replace)(target, **{field: value})


def test_four_pillar_only_functions_reject_three_pillars() -> None:
    # when & then
    with pytest.raises(TypeError, match="FourPillars"):
        _loose(get_day_master_strength)(calculate_four_pillars(1987, 3, 8))


@pytest.mark.parametrize(
    ("day", "name"),
    [
        ((1987, 3, 16), "양인격"),  # 갑 일간, 묘월 — 건록(인) 앞 한 칸
        ((1987, 3, 17), "건록격"),  # 을 일간, 묘월 — 을의 녹은 묘
    ],
)
def test_gyeokguk_fixed_by_day_stem_and_month_branch_is_given(day: tuple[int, int, int], name: str) -> None:
    # when
    result = calculate_four_pillars(*day)

    # then
    assert result.gyeokguk is not None
    assert (result.gyeokguk.name, result.gyeokguk.candidates) == (name, ())


def test_other_gyeokguk_is_withheld() -> None:
    # 병 일간·묘월은 건록(사)·양인(오) 자리가 아니라 투출을 봐야 하므로 보류합니다.
    # when
    result = calculate_four_pillars(1987, 3, 8)

    # then
    assert result.gyeokguk is None


def test_climate_yongsin_reveals_only_from_the_three_known_stems() -> None:
    # 「궁통보감」 을목 묘월의 용신은 丙·癸. 1987-03-17(정묘·계묘·을축)은 월간 계만 드러나고, 같은 날 0시(을일 자시 =
    # 병자)는 시간 병까지 드러납니다.
    # given
    unknown = calculate_four_pillars(1987, 3, 17)
    midnight = calculate_four_pillars(1987, 3, 17, 0, 0)

    # when
    climate = unknown.yongsin.climate

    # then
    assert (climate.stems, climate.elements, climate.revealed) == (("병", "계"), ("화", "수"), ("계",))
    assert midnight.yongsin.climate.revealed == ("병", "계")
    assert get_climate_yongsin(unknown) == climate


# ---------------------------------------------------------------- 대운과 운세


@pytest.mark.parametrize(
    ("gender", "forward", "first_three"),
    [
        ("male", False, ("임인", "신축", "경자")),  # 정(음간) 남성은 역행 — 계묘 앞으로
        ("female", True, ("갑진", "을사", "병오")),  # 음간 여성은 순행 — 계묘 뒤로
    ],
)
def test_luck_pillars_keep_direction_and_order_without_start_age(
    gender: Gender, forward: bool, first_three: tuple[str, str, str]
) -> None:
    # when
    luck = calculate_four_pillars(1987, 3, 8, gender=gender).luck_pillars

    # then
    assert isinstance(luck, LuckPillarOrder)
    assert (luck.forward, tuple(p.korean for p in luck.pillars[:3]), len(luck.pillars)) == (forward, first_three, 10)
    assert [f.name for f in dataclasses.fields(luck)] == ["forward", "pillars"]


def test_luck_pillars_need_a_gender() -> None:
    # when
    result = calculate_four_pillars(1987, 3, 8)

    # then
    assert result.luck_pillars is None


def test_yearly_monthly_and_daily_luck_accept_the_three_pillar_result() -> None:
    # 2026 병오년(병 일간: 병 비견·오 본기 정 겁재), 병년 인월은 오호둔으로 경인. 2026-12-02 의 일진 경술은 편재·식신.
    # given
    unknown = calculate_four_pillars(1987, 3, 8, gender="male")

    # when
    year = get_yearly_luck(unknown, 2026)
    months = get_monthly_luck(unknown, 2026)
    day = get_daily_luck(unknown, 2026, 12, 2)

    # then
    assert (year.korean, year.ten_gods.stem, year.ten_gods.branch, year.luck_pillar) == ("병오", "비견", "겁재", None)
    assert [m.korean for m in months[:3]] == ["경인", "신묘", "임진"]
    assert [m.luck_pillar for m in months] == [None] * 12
    assert (day.korean, day.ten_gods.stem, day.ten_gods.branch) == ("경술", "편재", "식신")


def test_luck_lookups_reject_other_values() -> None:
    # when & then
    with pytest.raises(TypeError, match="SajuResult 또는 ThreePillarsResult"):
        _loose(get_yearly_luck)(ThreePillars(Pillar("정", "묘"), Pillar("계", "묘"), Pillar("병", "진")), 2026)


# ---------------------------------------------------------------- 모델


def test_three_pillars_model_shows_only_three_pillars() -> None:
    # given
    pillars = ThreePillars(Pillar("정", "묘"), Pillar("계", "묘"), Pillar("병", "진"))

    # when
    texts = (str(pillars), pillars.to_hanja_string())

    # then
    assert texts == ("정묘연주, 계묘월주, 병진일주", "丁卯年柱, 癸卯月柱, 丙辰日柱")
    assert pillars.to_dict() == {"year": "정묘", "month": "계묘", "day": "병진"}
    assert pillars.to_hanja_dict()["day"] == {"korean": "병진", "hanja": "丙辰"}
    assert pillars.hour is None


def test_three_pillars_model_rejects_non_pillars() -> None:
    # when & then
    with pytest.raises(TypeError, match="day"):
        _loose(ThreePillars)(Pillar("정", "묘"), Pillar("계", "묘"), "병진")


def test_luck_pillar_order_rejects_non_pillars() -> None:
    # when & then
    with pytest.raises(TypeError, match="pillars"):
        _loose(LuckPillarOrder)(forward=True, pillars=["갑자"])


def test_three_pillar_twelve_spirit_positions_reject_unknown_names() -> None:
    # given
    chart = ThreePillarTwelveSpiritChart(year="장성", month="장성", day="반안")

    # when & then
    with pytest.raises(InvalidInputError):
        _loose(chart.positions)("도화")


def test_korean_day_spans_start_at_the_seoul_midnight_seen_by_zoneinfo() -> None:
    # given
    expected = from_unix(korea_day_spans(1987, 5, 20)[0].first, SEOUL)

    # when
    shown = (expected.year, expected.month, expected.day, expected.hour, expected.minute, expected.utcoffset())

    # then
    assert shown == (1987, 5, 20, 0, 0, timedelta(hours=10))
