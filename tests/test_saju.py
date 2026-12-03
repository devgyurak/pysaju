"""사주 네 기둥과 부가 정보 — 간지 규칙과 절입 시각에서 손으로 따질 수 있는 기대값만 씁니다."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from itertools import pairwise
from zoneinfo import ZoneInfo

import pytest

from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    FourPillars,
    InvalidInputError,
    Pillar,
    TrueSolarTime,
    calculate_four_pillars,
    four_pillars_to_string,
    get_branch_ten_god,
    get_earthly_branch_element,
    get_earthly_branch_yin_yang,
    get_heavenly_stem_element,
    get_heavenly_stem_yin_yang,
    get_hidden_stem_ten_gods,
    get_hidden_stems,
    get_luck_pillars,
    get_solar_term,
    get_ten_god,
    get_ten_god_chart,
    get_twelve_stage,
    get_twelve_stage_chart,
    get_void_branches,
)
from pysaju.astro.solar_terms import term_seconds
from pysaju.options import DayBoundary, EarthFollows, Gender, YinDirection
from tests.clock import from_unix

KST = timedelta(hours=9)
SEOUL = ZoneInfo("Asia/Seoul")
NO_CLOCK_CORRECTION = TrueSolarTime(longitude=135, equation_of_time=False, historical_dst=False)


def _kst_wall(utc_seconds: int, *, round_up: bool = False) -> tuple[int, int, int, int, int]:
    """그 순간 한국 시계가 가리킨 벽시계 시각(분) — IANA tz database(Asia/Seoul) 기준.

    1908년 전 서울 지방평균시(UTC+8:27:52)처럼 오프셋에 초가 있으면 벽시계에 초가 남습니다. 분 단위
    입력으로 "그 순간 또는 직후" 를 짚으려면 ``round_up`` 으로 다음 분으로 올립니다.
    """
    t = from_unix(utc_seconds, SEOUL)
    if round_up and t.second:
        t += timedelta(seconds=60 - t.second)
    return t.year, t.month, t.day, t.hour, t.minute


def _cycle(name: str) -> int:
    """간지 이름 → 60갑자 번호(갑자 0 … 계해 59)."""
    return next(i for i in range(60) if HEAVENLY_STEMS[i % 10] + EARTHLY_BRANCHES[i % 12] == name)


# ---------------------------------------------------------------- 연주·월주


@pytest.mark.parametrize("year", [1800, 1900, 1984, 2000, 2024, 2299])
def test_year_pillar_switches_at_the_lichun_minute(year: int) -> None:
    # given
    lichun = _kst_wall(term_seconds(year, 2), round_up=True)
    minute_before = _kst_wall(term_seconds(year, 2) - 60)

    # when
    at, before = calculate_four_pillars(*lichun), calculate_four_pillars(*minute_before)

    # then

    # 서기 4년이 갑자년
    assert (_cycle(before.year.korean), _cycle(at.year.korean)) == ((year - 5) % 60, (year - 4) % 60)


@pytest.mark.parametrize("index", range(0, 24, 2))
def test_month_branch_switches_at_each_jeol(index: int) -> None:
    # given
    at = _kst_wall(term_seconds(2024, index))
    before = _kst_wall(term_seconds(2024, index) - 60)
    month_branch = (index // 2 + 1) % 12  # 입춘 → 인(2), 경칩 → 묘(3) … 소한 → 축(1)

    # when
    branches = (calculate_four_pillars(*before).month.branch_index, calculate_four_pillars(*at).month.branch_index)

    # then
    assert branches == ((month_branch - 1) % 12, month_branch)


@pytest.mark.parametrize(
    ("year", "first_month"),
    [(1984, "병인"), (1985, "무인"), (1986, "경인"), (1987, "임인"), (1988, "갑인"), (1989, "병인")],
)
def test_first_month_stem_follows_the_year_stem(year: int, first_month: str) -> None:
    # given
    # 오호둔: 갑·기년 병인, 을·경년 무인, 병·신년 경인, 정·임년 임인, 무·계년 갑인
    when = _kst_wall(term_seconds(year, 2) + 7 * 86400)

    # when
    month = calculate_four_pillars(*when).month.korean

    # then
    assert month == first_month


def test_months_advance_one_step_in_the_cycle_through_the_year() -> None:
    # given
    moments = [_kst_wall(term_seconds(2024, i) + 86400) for i in (2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22)]

    # when
    cycle = [_cycle(calculate_four_pillars(*m).month.korean) for m in moments]

    # then
    assert [(b - a) % 60 for a, b in pairwise(cycle)] == [1] * 10


# ---------------------------------------------------------------- 일주·시주


def test_known_day_pillar_of_2000_01_01() -> None:
    # when
    day = calculate_four_pillars(2000, 1, 1, 12, 0).day.korean

    # then

    # 2000년 1월 1일은 무오일
    assert day == "무오"


def test_day_pillar_advances_one_step_per_day() -> None:
    # given
    days = [datetime(1999, 12, 1) + timedelta(days=n) for n in range(70)]

    # when
    cycle = [_cycle(calculate_four_pillars(d.year, d.month, d.day, 12, 0).day.korean) for d in days]

    # then
    assert [(b - a) % 60 for a, b in pairwise(cycle)] == [1] * 69


@pytest.mark.parametrize(
    ("hour", "minute", "branch"),
    [(0, 0, "자"), (0, 59, "자"), (1, 0, "축"), (2, 59, "축"), (3, 0, "인"), (11, 0, "오"), (12, 59, "오"),
     (13, 0, "미"), (22, 59, "해"), (23, 0, "자"), (23, 59, "자")],
)  # fmt: skip
def test_hour_branch_changes_on_odd_hours(hour: int, minute: int, branch: str) -> None:
    # when
    shown = calculate_four_pillars(2024, 5, 5, hour, minute).hour.earthly_branch

    # then
    assert shown == branch


@pytest.mark.parametrize(
    ("day", "zi_hour"),
    [((2000, 1, 1), "임자"), ((2000, 1, 2), "갑자"), ((2000, 1, 3), "병자"), ((2000, 1, 4), "무자"),
     ((2000, 1, 5), "경자"), ((2000, 1, 6), "임자")],
)  # fmt: skip
def test_zi_hour_stem_follows_the_day_stem(day: tuple[int, int, int], zi_hour: str) -> None:
    # given
    # 오자둔: 갑·기일 갑자시, 을·경일 병자시, 병·신일 무자시, 정·임일 경자시, 무·계일 임자시
    # (2000-01-01 무오, 01-02 기미, 01-03 경신, 01-04 신유, 01-05 임술, 01-06 계해)

    # when
    hour = calculate_four_pillars(*day, 0, 30).hour.korean

    # then
    assert hour == zi_hour


@pytest.mark.parametrize(
    ("boundary", "day", "hour"),
    [("midnight", "무오", "임자"), ("jasi", "기미", "갑자"), ("splitJasi", "무오", "갑자")],
)
def test_late_zi_hour_depends_on_the_day_boundary(boundary: DayBoundary, day: str, hour: str) -> None:
    # when
    # 2000-01-01(무오) 23:30, 다음 날은 기미일
    saju = calculate_four_pillars(2000, 1, 1, 23, 30, day_boundary=boundary)

    # then
    assert (saju.day.korean, saju.hour.korean) == (day, hour)


@pytest.mark.parametrize("boundary", ["midnight", "jasi", "splitJasi"])
def test_day_boundary_does_not_matter_before_23(boundary: DayBoundary) -> None:
    # when
    saju = calculate_four_pillars(2000, 1, 1, 22, 59, day_boundary=boundary)

    # then
    assert (saju.day.korean, saju.hour.korean) == ("무오", "계해")


# ---------------------------------------------------------------- 진태양시


def test_correction_at_135e_without_clock_history_changes_nothing() -> None:
    # when
    plain = calculate_four_pillars(2024, 5, 5, 12, 59)
    corrected = calculate_four_pillars(2024, 5, 5, 12, 59, true_solar_time=NO_CLOCK_CORRECTION)

    # then
    assert str(plain) == str(corrected)


@pytest.mark.parametrize(("longitude", "branch"), [(135, "미"), (127.5, "오"), (142.5, "미")])
def test_each_degree_of_longitude_shifts_local_time_by_four_minutes(longitude: float, branch: str) -> None:
    # given
    # 13:20 KST 를 경도별 평균 태양시로 읽으면 127.5° 에서 12:50, 142.5° 에서 13:50
    options = TrueSolarTime(longitude=longitude, equation_of_time=False, historical_dst=False)

    # when
    shown = calculate_four_pillars(2024, 5, 5, 13, 20, true_solar_time=options).hour.earthly_branch

    # then
    assert shown == branch


def test_local_time_can_fall_into_the_previous_day() -> None:
    # given
    # 00:10 KST 를 동경 127.5° 로 읽으면 전날 23:40
    options = TrueSolarTime(longitude=127.5, equation_of_time=False, historical_dst=False)

    # when
    saju = calculate_four_pillars(2000, 1, 2, 0, 10, true_solar_time=options)

    # then

    # 2000-01-01 은 무오일
    assert saju.day.korean == "무오"


def test_daylight_saving_record_is_read_one_hour_earlier() -> None:
    # given
    # 1988-07-01 09:50 은 서머타임 기록이라 표준시로는 08:50
    options = TrueSolarTime(longitude=135, equation_of_time=False, historical_dst=True)

    # when
    branches = (
        calculate_four_pillars(1988, 7, 1, 9, 50, true_solar_time=options).hour.earthly_branch,
        calculate_four_pillars(1988, 7, 1, 9, 50, true_solar_time=NO_CLOCK_CORRECTION).hour.earthly_branch,
    )

    # then
    assert branches == ("진", "사")


def test_default_mode_reads_daylight_saving_records_as_standard_time() -> None:
    # when
    # 1988-07-01 09:50 은 서머타임 기록 — 표준시(UTC+9)로는 08:50, 진시
    shown = calculate_four_pillars(1988, 7, 1, 9, 50).hour.earthly_branch

    # then
    assert shown == "진"


@pytest.mark.parametrize("year", [1910, 1950, 1958, 1987, 1988])
def test_default_mode_uses_the_real_instant_for_jeol_boundaries(year: int) -> None:
    # given
    # 망종(10번)의 실제 순간 30분 전을, 그때 한국 시계(UTC+8:30 시절·서머타임 포함)로 적은 기록
    before = _kst_wall(term_seconds(year, 10) - 30 * 60)

    # when
    branch = calculate_four_pillars(*before).month.earthly_branch

    # then
    # 망종 전이므로 아직 사월
    assert branch == "사"


@pytest.mark.parametrize(
    ("wall", "branch"),
    [
        ((1988, 5, 8, 2, 30), "축"),  # 서머타임 시작으로 건너뛴 시각 — 전이 전 오프셋(UTC+9)으로 읽어 02:30
        ((1948, 9, 12, 23, 30), "해"),  # 서머타임이 끝나며 23시대가 겹침 — 앞의 것(서머타임)으로 읽어 표준시 22:30
    ],
)
def test_default_mode_handles_skipped_and_repeated_wall_times(
    wall: tuple[int, int, int, int, int], branch: str
) -> None:
    # when
    shown = calculate_four_pillars(*wall).hour.earthly_branch

    # then
    assert shown == branch


@pytest.mark.parametrize(
    ("wall", "boundary", "day", "branch"),
    [
        # 1954~1961년의 UTC+8:30 기록은 그 시계 그대로 날짜·시진을 가릅니다(1958-03-10 은 병술일, 다음 날 정해일)
        ((1958, 3, 10, 23, 40), "midnight", "병술", "자"),
        ((1958, 3, 10, 23, 40), "jasi", "정해", "자"),
        ((1958, 3, 10, 22, 40), "midnight", "병술", "해"),
        # 1908년 전 기록은 서울 지방평균시 그대로(1850-05-05 는 병진일)
        ((1850, 5, 5, 23, 40), "midnight", "병진", "자"),
        ((1850, 5, 5, 23, 40), "jasi", "정사", "자"),
    ],
)
def test_default_mode_reads_old_standard_times_as_recorded(
    wall: tuple[int, int, int, int, int], boundary: DayBoundary, day: str, branch: str
) -> None:
    # when
    saju = calculate_four_pillars(*wall, day_boundary=boundary)

    # then
    assert (saju.day.korean, saju.hour.earthly_branch) == (day, branch)


def test_record_before_1908_is_read_as_seoul_mean_time() -> None:
    # given
    # 1907년 12:59 는 서울 지방평균시(UTC+8:27:52)라 동경 135° 시각으로는 13:31
    options = TrueSolarTime(longitude=135, equation_of_time=False, historical_dst=True)

    # when
    shown = calculate_four_pillars(1907, 6, 1, 12, 59, true_solar_time=options).hour.earthly_branch

    # then
    assert shown == "미"


def test_equation_of_time_moves_local_time_by_minutes() -> None:
    # given
    # 11월 초 균시차는 약 +16분: 12:50 이 동경 135° 해시계로는 13:06
    with_eot = TrueSolarTime(longitude=135, equation_of_time=True, historical_dst=False)

    # when
    shown = calculate_four_pillars(2024, 11, 3, 12, 50, true_solar_time=with_eot).hour.earthly_branch

    # then
    assert shown == "미"


def test_year_and_month_do_not_depend_on_birthplace() -> None:
    # given
    at = _kst_wall(term_seconds(2024, 2))

    # when
    years = {
        calculate_four_pillars(*at, true_solar_time=TrueSolarTime(longitude=lon)).year.korean for lon in (124, 132)
    }

    # then
    assert years == {"갑진"}


# ---------------------------------------------------------------- 대운


def _birth_before_next_jeol(days: float) -> tuple[int, int, int, int, int]:
    # 2024년 경칩(4) 의 정확히 ``days`` 일 전 — 분 단위로 떨어지도록 고릅니다
    return _kst_wall(term_seconds(2024, 4) - round(days * 86400))


@pytest.mark.parametrize(
    ("days", "age", "breakdown"),
    [(6, 2, (2, 0, 0)), (1.5, 1, (0, 6, 0)), (0.25, 1, (0, 1, 0)), (4.5, 2, (1, 6, 0)), (25, 8, (8, 4, 0))],
)
def test_forward_luck_start_counts_three_days_as_a_year(days: float, age: int, breakdown: tuple[int, int, int]) -> None:
    # given
    # 2024년 입춘 뒤는 갑진년(양간), 남성은 순행
    birth = _birth_before_next_jeol(days)

    # when
    luck = calculate_four_pillars(*birth, gender="male").luck_pillars

    # then
    assert luck is not None
    assert (luck.forward, luck.start_age, (luck.start_years, luck.start_months, luck.start_days)) == (
        True,
        age,
        breakdown,
    )


@pytest.mark.parametrize(
    ("year", "gender", "forward"),
    [(2024, "male", True), (2024, "female", False), (2025, "male", False), (2025, "female", True)],
)
def test_luck_direction_follows_year_polarity_and_gender(year: int, gender: Gender, forward: bool) -> None:
    # when
    # 2024 갑진(양), 2025 을사(음)
    luck = calculate_four_pillars(year, 6, 1, 12, 0, gender=gender).luck_pillars

    # then
    assert luck is not None
    assert luck.forward is forward


@pytest.mark.parametrize("gender", ["male", "female"])
def test_luck_pillars_step_through_the_cycle_from_the_month_pillar(gender: Gender) -> None:
    # given
    saju = calculate_four_pillars(2024, 6, 1, 12, 0, gender=gender)
    assert saju.luck_pillars is not None
    luck = saju.luck_pillars
    step = 1 if luck.forward else -1

    # when
    cycle = [_cycle(p.korean) for p in luck.pillars]

    # then
    assert cycle == [(_cycle(saju.month.korean) + step * (i + 1)) % 60 for i in range(10)]
    assert [p.age for p in luck.pillars] == [luck.start_age + 10 * i for i in range(10)]


def test_luck_pillars_are_absent_without_gender() -> None:
    # when
    saju = calculate_four_pillars(2024, 6, 1, 12, 0)

    # then
    assert saju.luck_pillars is None


def test_get_luck_pillars_matches_the_saju_result() -> None:
    # given
    saju = calculate_four_pillars(2024, 6, 1, 12, 0, gender="female")
    moment = datetime(2024, 6, 1, 3, 0, tzinfo=UTC)

    # when
    luck = get_luck_pillars(
        moment=moment, month_pillar=saju.month, year_stem_index=saju.year.stem_index, gender="female", count=10
    )

    # then
    assert luck == saju.luck_pillars


#: 그레고리력 평균 한 해(365.2425일)의 초
GREGORIAN_YEAR_SECONDS = 31_556_952


@pytest.mark.parametrize(
    ("days", "seconds"),
    [
        (6, 2 * GREGORIAN_YEAR_SECONDS),
        (1.5, GREGORIAN_YEAR_SECONDS // 2),
        (0.25, GREGORIAN_YEAR_SECONDS // 12),
        (4.5, 3 * GREGORIAN_YEAR_SECONDS // 2),
        (25, 25 * GREGORIAN_YEAR_SECONDS // 3),
    ],
)
def test_first_handover_adds_a_gregorian_year_for_every_three_days(days: float, seconds: int) -> None:
    # given
    # 순행(갑진년 남성): 출생에서 경칩까지 ``days`` 일 → 교운은 출생 + ``days / 3`` 해(365.2425일 기준)
    birth = term_seconds(2024, 4) - round(days * 86400)

    # when
    luck = calculate_four_pillars(*_kst_wall(birth), gender="male").luck_pillars

    # then
    assert luck is not None
    assert luck.pillars[0].start == from_unix(birth + seconds)


def test_backward_handover_counts_from_the_previous_jeol() -> None:
    # given
    # 역행(갑진년 여성): 경칩에서 출생까지 6일 → 교운은 출생 두 해(2 × 365.2425일) 뒤
    birth = term_seconds(2024, 4) + 6 * 86400

    # when
    luck = calculate_four_pillars(*_kst_wall(birth), gender="female").luck_pillars

    # then
    assert luck is not None
    assert (luck.forward, luck.pillars[0].start) == (False, from_unix(birth + 2 * GREGORIAN_YEAR_SECONDS))


@pytest.mark.parametrize(("elapsed", "offset"), [(60, 7_305), (120, 14_610), (600, 73_049)])
def test_handover_rounds_to_the_nearest_second_with_halves_going_later(elapsed: int, offset: int) -> None:
    # given
    # elapsed × 121.7475 초 = 7,304.85 · 14,609.7 · 73,048.5 — 마지막은 정확히 0.5초라 늦은 쪽으로
    birth = term_seconds(2024, 4) - elapsed

    # when
    luck = calculate_four_pillars(*_kst_wall(birth), gender="male").luck_pillars

    # then
    assert luck is not None
    assert luck.pillars[0].start == from_unix(birth + offset)


@pytest.mark.parametrize("gender", ["male", "female"])
def test_later_handovers_follow_every_ten_gregorian_years(gender: Gender) -> None:
    # given
    luck = calculate_four_pillars(2024, 6, 1, 12, 0, gender=gender).luck_pillars
    assert luck is not None

    # when
    gaps = [b.start - a.start for a, b in pairwise(luck.pillars)]

    # then
    assert gaps == [timedelta(seconds=10 * GREGORIAN_YEAR_SECONDS)] * 9


def test_handovers_are_utc_aware() -> None:
    # when
    luck = calculate_four_pillars(2024, 6, 1, 12, 0, gender="male").luck_pillars

    # then
    assert luck is not None
    assert {p.start.tzinfo for p in luck.pillars} == {UTC}


def test_a_hundred_and_twenty_luck_pillars_fit_from_modern_births() -> None:
    # when
    luck = get_luck_pillars(
        moment=datetime(2024, 6, 1, tzinfo=UTC), month_pillar=Pillar("경", "오"), year_stem_index=0, gender="male"
    )
    longest = get_luck_pillars(
        moment=datetime(2024, 6, 1, tzinfo=UTC),
        month_pillar=Pillar("경", "오"),
        year_stem_index=0,
        gender="male",
        count=120,
    )

    # then
    assert (len(longest.pillars), longest.pillars[:10]) == (120, luck.pillars)


@pytest.mark.parametrize(
    ("offset", "start_age"),
    [
        (timedelta(microseconds=-2), 1),
        (timedelta(microseconds=-1), 1),
        (timedelta(0), 10),
    ],
    ids=["2us_before", "1us_before", "exact"],
)
def test_forward_luck_around_a_far_future_jeolip_keeps_microsecond_boundaries(
    offset: timedelta, start_age: int
) -> None:
    # given
    # 2600년 입춘 — 먼 연도의 timestamp() 는 마이크로초를 보존하지 못해 입춘 1µs 전이 정각으로 올림됐습니다.
    # 순행 대운은 출생 뒤 첫 절입까지 세므로 직전(입춘이 곧 옴)이면 첫 대운이 1세, 정각(이미 입춘)이면 다음 절까지 10세
    jeolip = get_solar_term(2600, 2).date

    # when
    luck = get_luck_pillars(
        moment=jeolip + offset, month_pillar=Pillar("갑", "자"), year_stem_index=0, gender="male", count=1
    )

    # then
    assert luck.start_age == start_age


@pytest.mark.parametrize(
    "moment",
    [
        datetime(1, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=9))),
        datetime(9999, 12, 31, 23, 59, 59, 999999, tzinfo=timezone(timedelta(hours=-9))),
    ],
    ids=["year_1_east", "year_9999_west"],
)
def test_moments_that_cannot_be_converted_to_utc_are_out_of_range(moment: datetime) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="2~9998년"):
        get_luck_pillars(moment=moment, month_pillar=Pillar("갑", "자"), year_stem_index=0, gender="male")


# ---------------------------------------------------------------- 십신·공망·음양오행


@pytest.mark.parametrize(
    ("day_master", "expected"),
    [
        ("갑", ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]),
        ("을", ["겁재", "비견", "상관", "식신", "정재", "편재", "정관", "편관", "정인", "편인"]),
        ("경", ["편재", "정재", "편관", "정관", "편인", "정인", "비견", "겁재", "식신", "상관"]),
    ],
)
def test_ten_gods_of_every_stem(day_master: str, expected: list[str]) -> None:
    # when
    gods = [get_ten_god(day_master, stem) for stem in HEAVENLY_STEMS]

    # then
    assert gods == expected


@pytest.mark.parametrize(
    ("branch", "god"),
    [("자", "정인"), ("축", "정재"), ("인", "비견"), ("묘", "겁재"), ("오", "상관"), ("해", "편인")],
)
def test_branch_ten_god_uses_the_main_hidden_stem(branch: str, god: str) -> None:
    # when
    # 본기: 자 계, 축 기, 인 갑, 묘 을, 오 정, 해 임
    shown = get_branch_ten_god("갑", branch)

    # then
    assert shown == god


def test_ten_god_chart_marks_the_day_master() -> None:
    # given
    p = Pillar
    four = FourPillars(year=p("경", "진"), month=p("무", "인"), day=p("갑", "자"), hour=p("병", "인"))

    # when
    chart = get_ten_god_chart(four)

    # then
    assert (chart.year.stem, chart.month.branch, chart.day.stem, chart.day.branch, chart.hour.stem) == (
        "편관",
        "비견",
        "일간",
        "정인",
        "식신",
    )


@pytest.mark.parametrize(
    ("decade", "void"),
    [("갑자", ("술", "해")), ("갑술", ("신", "유")), ("갑신", ("오", "미")), ("갑오", ("진", "사")),
     ("갑진", ("인", "묘")), ("갑인", ("자", "축"))],
)  # fmt: skip
def test_void_branches_are_shared_by_every_day_of_a_decade(decade: str, void: tuple[str, str]) -> None:
    # given
    # 같은 순(갑으로 시작하는 열 개)의 간지는 공망이 같습니다
    start = _cycle(decade)
    members = [(start + k) % 60 for k in range(10)]

    # when
    found = {get_void_branches(HEAVENLY_STEMS[i % 10], EARTHLY_BRANCHES[i % 12]) for i in members}

    # then
    assert found == {void}


@pytest.mark.parametrize(
    ("stem", "element", "polarity"),
    [
        ("갑", "목", "양"),
        ("을", "목", "음"),
        ("병", "화", "양"),
        ("기", "토", "음"),
        ("경", "금", "양"),
        ("계", "수", "음"),
    ],
)
def test_stem_element_and_polarity(stem: str, element: str, polarity: str) -> None:
    # when & then
    assert (get_heavenly_stem_element(stem), get_heavenly_stem_yin_yang(stem)) == (element, polarity)


@pytest.mark.parametrize(
    ("branch", "element", "polarity"),
    [
        ("자", "수", "양"),
        ("축", "토", "음"),
        ("인", "목", "양"),
        ("사", "화", "음"),
        ("신", "금", "양"),
        ("술", "토", "양"),
    ],
)
def test_branch_element_and_polarity(branch: str, element: str, polarity: str) -> None:
    # when & then
    assert (get_earthly_branch_element(branch), get_earthly_branch_yin_yang(branch)) == (element, polarity)


# ---------------------------------------------------------------- 지장간


@pytest.mark.parametrize(
    ("branch", "expected"),
    [
        ("자", ("임", None, "계")),
        ("축", ("계", "신", "기")),
        ("인", ("무", "병", "갑")),
        ("묘", ("갑", None, "을")),
        ("진", ("을", "계", "무")),
        ("사", ("무", "경", "병")),
        ("오", ("병", "기", "정")),
        ("미", ("정", "을", "기")),
        ("신", ("무", "임", "경")),
        ("유", ("경", None, "신")),
        ("술", ("신", "정", "무")),
        ("해", ("무", "갑", "임")),
    ],
)
def test_hidden_stems_follow_the_initial_middle_main_table(branch: str, expected: tuple[str | None, ...]) -> None:
    # when
    hidden = get_hidden_stems(branch)

    # then
    assert (hidden.initial, hidden.middle, hidden.main) == expected


@pytest.mark.parametrize(
    ("day_master", "branch", "expected"),
    [
        # 갑(양목) 기준: 갑 비견, 을 겁재, 병 식신, 정 상관, 무 편재, 기 정재, 경 편관, 신 정관, 임 편인, 계 정인
        ("갑", "자", ("편인", None, "정인")),
        ("갑", "축", ("정인", "정관", "정재")),
        ("갑", "인", ("편재", "식신", "비견")),
        ("갑", "묘", ("비견", None, "겁재")),
        ("갑", "진", ("겁재", "정인", "편재")),
        ("갑", "사", ("편재", "편관", "식신")),
        ("갑", "오", ("식신", "정재", "상관")),
        ("갑", "미", ("상관", "겁재", "정재")),
        ("갑", "신", ("편재", "편인", "편관")),
        ("갑", "유", ("편관", None, "정관")),
        ("갑", "술", ("정관", "상관", "편재")),
        ("갑", "해", ("편재", "비견", "편인")),
        # 계(음수) 기준: 갑 상관, 을 식신, 병 정재, 정 편재, 무 정관, 기 편관, 경 정인, 신 편인, 임 겁재, 계 비견
        ("계", "축", ("비견", "편인", "편관")),
        ("계", "오", ("정재", "편관", "편재")),
        ("계", "유", ("정인", None, "편인")),
        ("계", "해", ("정관", "상관", "겁재")),
    ],
)
def test_hidden_stem_ten_gods_are_counted_from_the_day_master(
    day_master: str, branch: str, expected: tuple[str | None, ...]
) -> None:
    # when
    gods = get_hidden_stem_ten_gods(day_master, branch)

    # then
    assert (gods.initial, gods.middle, gods.main) == expected


def test_main_hidden_stem_ten_god_is_the_branch_ten_god() -> None:
    # when
    mismatches = [
        (day, branch)
        for day in HEAVENLY_STEMS
        for branch in EARTHLY_BRANCHES
        if get_hidden_stem_ten_gods(day, branch).main != get_branch_ten_god(day, branch)
    ]

    # then
    assert mismatches == []


@pytest.mark.parametrize(("branch", "stems"), [("자", ("임", "계")), ("인", ("무", "병", "갑"))])
def test_hidden_stems_list_only_the_present_stems_in_order(branch: str, stems: tuple[str, ...]) -> None:
    # when & then
    assert get_hidden_stems(branch).stems == stems


def test_saju_result_carries_hidden_stems_of_all_four_branches() -> None:
    # when
    # 1987-03-08 07:40 은 정묘연주, 계묘월주, 병진일주, 임진시주 — 일간 병(양화)
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    stems = saju.hidden_stems
    gods = saju.hidden_stem_ten_gods
    myo = ("갑", None, "을")
    jin = ("을", "계", "무")
    assert [(h.initial, h.middle, h.main) for h in (stems.year, stems.month, stems.day, stems.hour)] == [
        myo,
        myo,
        jin,
        jin,
    ]
    # 병 기준: 갑 편인, 을 정인, 계 정관, 무 식신
    assert [(g.initial, g.middle, g.main) for g in (gods.year, gods.month, gods.day, gods.hour)] == [
        ("편인", None, "정인"),
        ("편인", None, "정인"),
        ("정인", "정관", "식신"),
        ("정인", "정관", "식신"),
    ]


def test_hidden_stem_charts_keep_each_pillar_in_its_place() -> None:
    # when
    # 1992-10-24 05:30 은 임신연주, 경술월주, 계유일주, 을묘시주 — 네 지지가 모두 달라 자리가 바뀌면 드러납니다
    saju = calculate_four_pillars(1992, 10, 24, 5, 30)

    # then
    stems = saju.hidden_stems
    gods = saju.hidden_stem_ten_gods
    assert [(h.initial, h.middle, h.main) for h in (stems.year, stems.month, stems.day, stems.hour)] == [
        ("무", "임", "경"),
        ("신", "정", "무"),
        ("경", None, "신"),
        ("갑", None, "을"),
    ]
    # 계(음수) 기준: 갑 상관, 을 식신, 정 편재, 무 정관, 경 정인, 신 편인, 임 겁재
    assert [(g.initial, g.middle, g.main) for g in (gods.year, gods.month, gods.day, gods.hour)] == [
        ("정관", "겁재", "정인"),
        ("편인", "편재", "정관"),
        ("정인", None, "편인"),
        ("상관", None, "식신"),
    ]


# ---------------------------------------------------------------- 12운성
#
# 기대값은 문헌에서 손으로 옮긴 것입니다(docs/four-pillars.md 의 "12운성" 절).
# - 장생지와 사지: 「삼명통회」 권2 论天干阴阳生死 — 甲 生亥死午, 乙 生午死亥, 丙·戊 生寅死酉, 丁·己 生酉死寅,
#   庚 生巳死子, 辛 生子死巳, 壬 生申死卯, 癸 生卯死申
# - 단계의 순서: 같은 권 论五行旺相休囚死并寄生十二宫 — 长生·沐浴·冠带·临官·帝旺·衰·病·死·墓·绝·胎·养
# - 건록(임관) 자리: 「삼명통회」 권3 论十干禄 — 甲禄寅, 乙禄卯, 丙·戊禄巳, 丁·己禄午, 庚禄申, 辛禄酉, 壬禄亥, 癸禄子

#: 천간마다 자·축·인·묘·진·사·오·미·신·유·술·해 순서의 12운성(양생음사·화토동법)
STAGE_TABLE = {
    "갑": ("목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양", "장생"),
    "을": ("병", "쇠", "제왕", "건록", "관대", "목욕", "장생", "양", "태", "절", "묘", "사"),
    "병": ("태", "양", "장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절"),
    "정": ("절", "묘", "사", "병", "쇠", "제왕", "건록", "관대", "목욕", "장생", "양", "태"),
    "무": ("태", "양", "장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절"),
    "기": ("절", "묘", "사", "병", "쇠", "제왕", "건록", "관대", "목욕", "장생", "양", "태"),
    "경": ("사", "묘", "절", "태", "양", "장생", "목욕", "관대", "건록", "제왕", "쇠", "병"),
    "신": ("장생", "양", "태", "절", "묘", "사", "병", "쇠", "제왕", "건록", "관대", "목욕"),
    "임": ("제왕", "쇠", "병", "사", "묘", "절", "태", "양", "장생", "목욕", "관대", "건록"),
    "계": ("건록", "관대", "목욕", "장생", "양", "태", "절", "묘", "사", "병", "쇠", "제왕"),
}
YANG_PARTNER = {"을": "갑", "정": "병", "기": "무", "신": "경", "계": "임"}
WATER_PARTNER = {"무": "임", "기": "계"}


@pytest.mark.parametrize(
    ("stem", "branch"),
    [
        ("갑", "해"), ("병", "인"), ("무", "인"), ("경", "사"), ("임", "신"),
        ("을", "오"), ("정", "유"), ("기", "유"), ("신", "자"), ("계", "묘"),
    ],
)  # fmt: skip
def test_each_stem_is_born_at_its_long_life_branch(stem: str, branch: str) -> None:
    # when & then
    assert get_twelve_stage(stem, branch) == "장생"


@pytest.mark.parametrize(
    ("stem", "branch"),
    [
        ("갑", "오"), ("병", "유"), ("무", "유"), ("경", "자"), ("임", "묘"),
        ("을", "해"), ("정", "인"), ("기", "인"), ("신", "사"), ("계", "신"),
    ],
)  # fmt: skip
def test_each_stem_dies_where_the_literature_says(stem: str, branch: str) -> None:
    # when & then
    assert get_twelve_stage(stem, branch) == "사"


@pytest.mark.parametrize(
    ("stem", "branch"),
    [
        ("갑", "인"), ("을", "묘"), ("병", "사"), ("정", "오"), ("무", "사"),
        ("기", "오"), ("경", "신"), ("신", "유"), ("임", "해"), ("계", "자"),
    ],
)  # fmt: skip
def test_geonrok_is_the_rok_branch_of_the_stem(stem: str, branch: str) -> None:
    # when & then
    assert get_twelve_stage(stem, branch) == "건록"


@pytest.mark.parametrize("stem", HEAVENLY_STEMS)
def test_twelve_stages_follow_the_literature_table(stem: str) -> None:
    # when
    stages = tuple(get_twelve_stage(stem, branch) for branch in EARTHLY_BRANCHES)

    # then
    assert stages == STAGE_TABLE[stem]


def test_same_birth_counts_each_yin_stem_like_its_yang_partner() -> None:
    # when
    mismatches = [
        (yin, branch, rule)
        for yin, yang in YANG_PARTNER.items()
        for branch in EARTHLY_BRANCHES
        for rule in ("fire", "water")
        if get_twelve_stage(yin, branch, yin_direction="same", earth_follows=rule)
        != get_twelve_stage(yang, branch, yin_direction="same", earth_follows=rule)
    ]

    # then
    assert mismatches == []


def test_same_birth_leaves_yang_stems_alone() -> None:
    # when
    changed = [
        (yang, branch)
        for yang in YANG_PARTNER.values()
        for branch in EARTHLY_BRANCHES
        if get_twelve_stage(yang, branch, yin_direction="same") != STAGE_TABLE[yang][EARTHLY_BRANCHES.index(branch)]
    ]

    # then
    assert changed == []


@pytest.mark.parametrize(
    ("yin", "branch", "expected"), [("을", "해", "장생"), ("을", "오", "사"), ("계", "신", "장생")]
)
def test_same_birth_starts_yin_stems_at_the_yang_long_life_branch(yin: str, branch: str, expected: str) -> None:
    # when & then
    assert get_twelve_stage(yin, branch, yin_direction="same") == expected


def test_water_rule_counts_mu_and_gi_like_im_and_gye() -> None:
    # when
    mismatches = [
        (earth, branch, direction)
        for earth, water in WATER_PARTNER.items()
        for branch in EARTHLY_BRANCHES
        for direction in ("reverse", "same")
        if get_twelve_stage(earth, branch, yin_direction=direction, earth_follows="water")
        != get_twelve_stage(water, branch, yin_direction=direction)
    ]

    # then
    assert mismatches == []


def test_water_rule_leaves_other_stems_alone() -> None:
    # when
    changed = [
        (stem, branch)
        for stem in HEAVENLY_STEMS
        for branch in EARTHLY_BRANCHES
        if stem not in WATER_PARTNER
        and get_twelve_stage(stem, branch, earth_follows="water") != STAGE_TABLE[stem][EARTHLY_BRANCHES.index(branch)]
    ]

    # then
    assert changed == []


@pytest.mark.parametrize(("stem", "branch"), [("무", "신"), ("기", "묘")])
def test_water_rule_moves_the_earth_long_life_branch(stem: str, branch: str) -> None:
    # when & then
    assert get_twelve_stage(stem, branch, earth_follows="water") == "장생"


@pytest.mark.parametrize(
    ("yin_direction", "earth_follows", "expected"),
    [
        # 기토가 유에서 — 관법 네 조합마다 빌리는 행이 다릅니다
        ("reverse", "fire", "장생"),  # 정화의 행: 유에서 장생
        ("reverse", "water", "병"),  # 계수의 행: 묘에서 장생해 역행하면 유는 병
        ("same", "fire", "사"),  # 병화의 행: 인에서 장생해 순행하면 유는 사
        ("same", "water", "목욕"),  # 임수의 행: 신에서 장생해 순행하면 유는 목욕
    ],
)
def test_gi_at_yu_under_every_rule_combination(
    yin_direction: YinDirection, earth_follows: EarthFollows, expected: str
) -> None:
    # when & then
    assert get_twelve_stage("기", "유", yin_direction=yin_direction, earth_follows=earth_follows) == expected


def test_saju_result_carries_the_twelve_stages_seen_from_the_day_master() -> None:
    # when
    # 1987-03-08 07:40 은 정묘연주, 계묘월주, 병진일주, 임진시주 — 병화는 인에서 장생해 순행하므로 묘는 목욕, 진은 관대
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    stages = saju.twelve_stages
    assert (stages.year, stages.month, stages.day, stages.hour) == ("목욕", "목욕", "관대", "관대")


def test_twelve_stage_chart_keeps_each_pillar_in_its_place() -> None:
    # when
    # 1992-10-24 05:30 은 임신·경술·계유·을묘 — 계수는 묘에서 장생해 역행하므로 신 사, 술 쇠, 유 병, 묘 장생
    saju = calculate_four_pillars(1992, 10, 24, 5, 30)

    # then
    stages = saju.twelve_stages
    assert (stages.year, stages.month, stages.day, stages.hour) == ("사", "쇠", "병", "장생")


def test_twelve_stage_chart_of_a_saju_equals_its_field() -> None:
    # given
    saju = calculate_four_pillars(1992, 10, 24, 5, 30)

    # when & then
    assert get_twelve_stage_chart(saju) == saju.twelve_stages


@pytest.mark.parametrize(
    ("yin_direction", "earth_follows", "expected"),
    [
        # 2000-01-01 00:00 은 기묘·병자·무오·임자 — 일간 무토
        ("reverse", "fire", ("목욕", "태", "제왕", "태")),  # 병화처럼 인에서 장생
        ("reverse", "water", ("사", "제왕", "태", "제왕")),  # 임수처럼 신에서 장생
        ("same", "fire", ("목욕", "태", "제왕", "태")),  # 양간이라 그대로
        ("same", "water", ("사", "제왕", "태", "제왕")),  # 양간이라 수토동법만 반영
    ],
)
def test_twelve_stage_chart_applies_the_chosen_rules(
    yin_direction: YinDirection, earth_follows: EarthFollows, expected: tuple[str, ...]
) -> None:
    # given
    saju = calculate_four_pillars(2000, 1, 1, 0, 0)

    # when
    chart = get_twelve_stage_chart(saju, yin_direction=yin_direction, earth_follows=earth_follows)

    # then
    assert (chart.year, chart.month, chart.day, chart.hour) == expected


def test_same_birth_chart_counts_a_yin_day_master_forward() -> None:
    # given
    # 1992-10-24 05:30 은 임신·경술·계유·을묘 — 음양동생이면 계수도 임수처럼 신에서 장생해 순행
    saju = calculate_four_pillars(1992, 10, 24, 5, 30)

    # when
    chart = get_twelve_stage_chart(saju, yin_direction="same")

    # then
    assert (chart.year, chart.month, chart.day, chart.hour) == ("장생", "관대", "목욕", "사")


def test_sitting_stages_come_from_each_pillar_own_stem() -> None:
    # given
    # 좌법: 각 기둥의 천간으로 자기 지지를 봅니다. 1987-03-08 07:40 은 정묘·계묘·병진·임진
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when
    sitting = [get_twelve_stage(p.heavenly_stem, p.earthly_branch) for p in saju.pillars]

    # then
    # 정 묘 병, 계 묘 장생, 병 진 관대, 임 진 묘
    assert sitting == ["병", "장생", "관대", "묘"]


# ---------------------------------------------------------------- 결과 모양


def test_result_formats_as_korean_and_hanja_strings() -> None:
    # when
    saju = calculate_four_pillars(2000, 1, 1, 0, 0)

    # then

    # 2000-01-01 00:00 은 대설 뒤 소한 전이라 기묘년 병자월, 무오일 임자시
    assert str(saju) == "기묘연주, 병자월주, 무오일주, 임자시주"
    assert saju.to_hanja_string() == "己卯年柱, 丙子月柱, 戊午日柱, 壬子時柱"
    assert saju.to_dict() == {"year": "기묘", "month": "병자", "day": "무오", "hour": "임자"}
    assert four_pillars_to_string(saju) == str(saju)


def test_lunar_input_gives_the_same_saju_as_its_solar_date() -> None:
    # when
    # 음력 2024-01-01 = 양력 2024-02-10
    lunar = calculate_four_pillars(2024, 1, 1, 9, 0, lunar=True)
    solar = calculate_four_pillars(2024, 2, 10, 9, 0)

    # then
    assert str(lunar) == str(solar)


@pytest.mark.parametrize(("year", "month", "day"), [(1800, 1, 1), (2300, 12, 31)])
def test_both_ends_of_the_supported_solar_range_work(year: int, month: int, day: int) -> None:
    # when
    saju = calculate_four_pillars(year, month, day, 12, 0, gender="male")

    # then
    assert saju.luck_pillars is not None
