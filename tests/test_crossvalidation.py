"""독립 구현 ``lunar_python`` 과의 교차검증.

표본은 **절대 순간** 으로 뽑습니다. pysaju 에는 그 순간 한국 시계가 가리킨 벽시계(IANA tz database
기준 — 서머타임·옛 표준시 포함)를 넘기고, ``lunar_python`` 에는 연주·월주용으로 같은 순간의 UTC+8
벽시계(중국 표준시 기준 절기), 일주·시주용으로 그 시대 한국 표준시(벽시계에서 서머타임 한 시간만 뺀 것)를
넘깁니다.
23시대(관법에 따라 갈림)와 절입 앞뒤 10분은 비교에서 뺍니다.
"""

from __future__ import annotations

import bisect
import statistics
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import cache
from itertools import product
from zoneinfo import ZoneInfo

import pytest
from lunar_python import Solar
from lunar_python.util import LunarUtil

from pysaju import (
    EARTHLY_BRANCHES,
    EARTHLY_BRANCHES_HANJA,
    HEAVENLY_STEMS,
    HEAVENLY_STEMS_HANJA,
    FourPillars,
    Pillar,
    calculate_four_pillars,
    find_relations,
    get_day_pillar,
    get_hidden_stems,
    get_monthly_luck,
    get_myeonggung,
    get_nayin,
    get_small_luck,
    get_taiwon,
    get_twelve_stage_chart,
    get_yearly_luck,
    solar_to_lunar,
)
from pysaju.astro import ephemeris
from pysaju.astro.solar_terms import term_seconds
from pysaju.features.small_luck import LAST_AGE as SMALL_LUCK_LAST_AGE
from tests.clock import from_unix
from tests.vsop87 import full_series, requires_vsop87

SAMPLES = 3_000
STEP_SECONDS = 2_103_456_789  # 표본 간격 — 날짜·시각이 고르게 섞이도록 고른 큰 수
START = datetime(1900, 1, 1, tzinfo=UTC)
SPAN_SECONDS = int((datetime(2100, 1, 1, tzinfo=UTC) - START).total_seconds())
BOUNDARY_EXCLUSION = 600
TERM_YEARS = range(1800, 2301, 5)
#: 우리 절입 시각은 분으로 반올림한 값(±30초)이라, 계산 자체의 차이 1분에 반올림 30초를 더한 한도
TERM_TOLERANCE_SECONDS = 90
#: 1900~2015년(ΔT 를 관측으로 아는 구간)의 한도 — 반올림 전 실측 최대 차이(세차 보정 전 9초, 뒤 2.5초)에 분 반올림 30초
OBSERVED_ERA_TOLERANCE_SECONDS = 40
#: 대운 시작 시점의 허용 차이(대운 나이로 일). ``lunar_python`` 은 시진(2시간) 단위로 세는데, 실제 2시간은
#: 대운 나이로 10일이라 앞뒤로 두 시진까지 봅니다.
LUCK_START_TOLERANCE_DAYS = 20
SEOUL = ZoneInfo("Asia/Seoul")


@dataclass(frozen=True, slots=True)
class Sample:
    wall: tuple[int, int, int, int, int]
    """그 순간 한국 시계가 가리킨 벽시계(분까지)"""
    instant: int
    """벽시계를 다시 순간으로 바꾼 값 — 1908년 전 지방평균시처럼 초가 잘리면 원래 순간과 조금 다릅니다"""


def _ymdhm(t: datetime) -> tuple[int, int, int, int, int]:
    return t.year, t.month, t.day, t.hour, t.minute


@cache
def samples() -> tuple[Sample, ...]:
    jeols = sorted(term_seconds(y, i) for y in range(1899, 2101) for i in range(0, 24, 2))
    found = []
    for k in range(SAMPLES):
        seed = int(START.timestamp()) + (k * STEP_SECONDS) % SPAN_SECONDS
        wall = from_unix(seed, SEOUL).replace(second=0, microsecond=0)
        instant = int(wall.timestamp())  # fold=0: 서머타임이 끝나며 겹친 시각은 앞의 것
        local = from_unix(instant, SEOUL)
        standard = local - (local.dst() or timedelta(0))
        i = bisect.bisect(jeols, instant)
        if standard.hour == 23 or min(instant - jeols[i - 1], jeols[i] - instant) < BOUNDARY_EXCLUSION:
            continue
        found.append(Sample(_ymdhm(wall), instant))
    return tuple(found)


@cache
def comparisons() -> tuple[tuple[Sample, tuple[str, str], tuple[str, str], tuple[str, str], tuple[str, str]], ...]:
    rows = []
    for s in samples():
        ours = calculate_four_pillars(*s.wall)
        china = from_unix(s.instant) + timedelta(hours=8)
        local = from_unix(s.instant, SEOUL)
        standard = local - (local.dst() or timedelta(0))  # 그 시대 표준시 — 서머타임만 걷어 냄
        by_instant = Solar.fromYmdHms(*_ymdhm(china), 0).getLunar().getEightChar()
        by_wall = Solar.fromYmdHms(*_ymdhm(standard), local.second).getLunar().getEightChar()
        rows.append(
            (
                s,
                (ours.year.hanja, ours.month.hanja),
                (by_instant.getYear(), by_instant.getMonth()),
                (ours.day.hanja, ours.hour.hanja),
                (by_wall.getDay(), by_wall.getTime()),
            )
        )
    return tuple(rows)


@cache
def their_terms() -> tuple[int, ...]:
    instants = set()
    for year in range(TERM_YEARS.start - 1, TERM_YEARS.stop + 1):
        for s in Solar.fromYmd(year, 6, 1).getLunar().getJieQiTable().values():
            local = datetime(
                s.getYear(), s.getMonth(), s.getDay(), s.getHour(), s.getMinute(), s.getSecond(), tzinfo=UTC
            )
            instants.add(int((local - timedelta(hours=8)).timestamp()))
    return tuple(sorted(instants))


def _nearest_gap(instant: int) -> int:
    terms = their_terms()
    i = bisect.bisect(terms, instant)
    return min(abs(instant - terms[i - 1]), abs(terms[min(i, len(terms) - 1)] - instant))


def test_crossvalidation_has_enough_samples() -> None:
    # when
    count = len(samples())

    # then
    assert count > 2_500


def test_year_and_month_pillars_agree() -> None:
    # given
    rows = comparisons()

    # when
    disagreements = [(s, ours, theirs) for s, ours, theirs, _, _ in rows if ours != theirs]

    # then
    assert len(disagreements) / len(rows) <= 0.02, disagreements[:3]


def test_day_and_hour_pillars_never_disagree() -> None:
    # given
    rows = comparisons()

    # when
    disagreements = [(s, ours, theirs) for s, _, _, ours, theirs in rows if ours != theirs]

    # then
    assert disagreements == []


def _day_pillar_disagreements(days: range) -> list[tuple[date, str, str]]:
    starts = (date(1900, 1, 1) + timedelta(days=d) for d in days)
    return [
        (d, ours, theirs)
        for d in starts
        if (ours := get_day_pillar(d.year, d.month, d.day).hanja)
        != (theirs := Solar.fromYmd(d.year, d.month, d.day).getLunar().getDayInGanZhi())
    ]


def test_day_pillar_of_every_date_never_disagrees() -> None:
    # given
    # 1900-01-01 부터 200년 남짓을 이레 간격으로 — 간격이 60과 서로소라 60갑자를 모두 지납니다
    days = range(0, 73_050, 7)

    # when
    disagreements = _day_pillar_disagreements(days)

    # then
    assert disagreements == []


@pytest.mark.parametrize("year", [TERM_YEARS.start, 1900, 2000, 2100, TERM_YEARS.stop - 1])
def test_solar_terms_agree_within_a_minute(year: int) -> None:
    # when
    # 차이는 두 구현의 천문 모형(몇 초)과 미래 ΔT 외삽 방식의 차이, 그리고 우리 쪽 분 반올림에서 옵니다
    gaps = [_nearest_gap(term_seconds(year, i)) for i in range(24)]

    # then
    assert max(gaps) <= TERM_TOLERANCE_SECONDS


def test_solar_terms_agree_every_fifth_year() -> None:
    # when
    gaps = [_nearest_gap(term_seconds(year, i)) for year in TERM_YEARS for i in range(24)]

    # then
    assert (len(gaps), max(gaps) <= TERM_TOLERANCE_SECONDS) == (len(TERM_YEARS) * 24, True)


def test_lunar_dates_mostly_agree_with_the_chinese_calendar() -> None:
    # given
    # 한국 음력은 동경 135°, 중국 음력은 동경 120° 기준이라 하루 어긋나는 달이 있습니다
    days = [s.wall[:3] for s in samples() if s.wall[0] < 2100]

    # when
    agree = sum(
        1
        for y, m, d in days
        if (ours := solar_to_lunar(y, m, d), theirs := Solar.fromYmd(y, m, d).getLunar())
        and (ours.year, ours.month, ours.day, ours.is_leap_month)
        == (theirs.getYear(), abs(theirs.getMonth()), theirs.getDay(), theirs.getMonth() < 0)
    )

    # then
    assert agree / len(days) >= 0.95


def test_solar_terms_agree_within_seconds_while_delta_t_is_observed() -> None:
    # when
    gaps = [_nearest_gap(term_seconds(year, i)) for year in range(1900, 2016, 5) for i in range(24)]

    # then
    assert max(gaps) <= OBSERVED_ERA_TOLERANCE_SECONDS


@cache
def luck_comparisons() -> tuple[tuple[Sample, str, bool, bool, tuple[str, ...], tuple[str, ...], int, int], ...]:
    rows = []
    for s in samples()[::3]:
        china = from_unix(s.instant) + timedelta(hours=8)
        eight_char = Solar.fromYmdHms(*_ymdhm(china), 0).getLunar().getEightChar()
        for gender, code in (("male", 1), ("female", 0)):
            ours = calculate_four_pillars(*s.wall, gender=gender).luck_pillars
            assert ours is not None
            yun = eight_char.getYun(code)
            theirs = yun.getDaYun()[1:9]  # 0번은 대운이 들기 전 구간
            rows.append(
                (
                    s,
                    gender,
                    ours.forward,
                    yun.isForward(),
                    tuple(p.pillar.hanja for p in ours.pillars[:8]),
                    tuple(d.getGanZhi() for d in theirs),
                    ours.start_years * 360 + ours.start_months * 30 + ours.start_days,
                    yun.getStartYear() * 360 + yun.getStartMonth() * 30 + yun.getStartDay(),
                )
            )
    return tuple(rows)


#: ``lunar_python`` 에서 소운을 120세까지 꺼내려면 대운 열세 칸이 필요합니다(첫 칸은 대운이 들기 전 구간).
SMALL_LUCK_DA_YUN = 13


@cache
def small_luck_comparisons() -> tuple[
    tuple[Sample, str, tuple[str, str], tuple[str, str], dict[int, str], dict[int, str]], ...
]:
    """(표본, 성별, 우리 연주·시주, ``lunar_python`` 연주·시주, 우리 소운, ``lunar_python`` 소운).

    ``lunar_python`` 의 소운(``getXiaoYun``)은 시주에서 대운과 같은 방향으로 한 해 한 칸이고 1세가 태어난 해입니다 —
    우리 ``"hour"`` 법과 같은 정의라 나이별 간지를 그대로 맞댑니다. 시주는 한국 표준시(서머타임을 걷어 낸 벽시계)로
    봐야 하므로 ``lunar_python`` 에도 그 벽시계를 넣고, 연주·시주가 같은지를 먼저 확인합니다.
    """
    rows = []
    for s in samples()[::3]:
        local = from_unix(s.instant, SEOUL)
        standard = local - (local.dst() or timedelta(0))
        eight_char = Solar.fromYmdHms(*_ymdhm(standard), local.second).getLunar().getEightChar()
        for gender, code in (("male", 1), ("female", 0)):
            ours = calculate_four_pillars(*s.wall, gender=gender)
            # 대운 열세 칸이면 소운이 120세까지 나옵니다. 우리 소운이 받는 나이(1~120)만 맞댑니다.
            theirs = {
                x.getAge(): x.getGanZhi()
                for d in eight_char.getYun(code).getDaYun(SMALL_LUCK_DA_YUN)
                for x in d.getXiaoYun()
                if x.getAge() <= SMALL_LUCK_LAST_AGE
            }
            rows.append(
                (
                    s,
                    gender,
                    (ours.year.hanja, ours.hour.hanja),
                    (eight_char.getYear(), eight_char.getTime()),
                    {age: get_small_luck(ours, age).pillar.hanja for age in theirs},
                    theirs,
                )
            )
    return tuple(rows)


def test_small_luck_inputs_agree_with_lunar_python() -> None:
    # given
    rows = small_luck_comparisons()

    # when
    differing_inputs = [(s, g) for s, g, ours, theirs, _, _ in rows if ours != theirs]

    # then
    assert differing_inputs == []


def test_small_luck_never_disagrees_with_lunar_python() -> None:
    # given
    rows = small_luck_comparisons()

    # when
    compared = sum(len(theirs) for *_, theirs in rows)
    disagreements = [(s, g) for s, g, _, _, ours, theirs in rows if ours != theirs]

    # then
    assert (compared > 10_000, disagreements) == (True, [])


def test_luck_direction_and_cycle_never_disagree() -> None:
    # given
    rows = luck_comparisons()

    # when
    disagreements = [(s, g) for s, g, f1, f2, p1, p2, _, _ in rows if (f1, p1) != (f2, p2)]

    # then
    assert (len(rows) > 1_500, disagreements) == (True, [])


def test_luck_start_agrees_within_two_double_hours() -> None:
    # given
    rows = luck_comparisons()

    # when
    far = [
        (s, g, ours, theirs)
        for s, g, _, _, _, _, ours, theirs in rows
        if abs(ours - theirs) > LUCK_START_TOLERANCE_DAYS
    ]

    # then
    assert far == []


# ---------------------------------------------------------------- 교운 순간·세운·월운
#
# ``lunar_python`` 의 대운은 달력 연도·세는나이 단위로 묶여 있어 "어느 해에 어느 대운" 을 그대로 맞대면 어긋납니다.
# 그래서 대운 연결은 교운 순간(``getStartSolar``, 입력한 UTC+8 벽시계 기준)만 맞대고, 세운·월운은 간지만 맞댑니다.

#: 첫 교운 순간의 허용 차이(일). ``lunar_python`` 은 출생~절입을 시진(2시간 = 대운으로 약 10일) 단위로 세어 연·월·일로
#: 바꾼 뒤 달력에 더하므로(한 달 28~31일) 정확한 비례와 어긋납니다. 실측 최대 15.1일(평균 +0.2일)이라, 대운 시작
#: 시점 비교와 같은 두 시진(20일) 한도를 둡니다.
LUCK_HANDOVER_TOLERANCE_DAYS = 20
#: 세운·월운 대조에 쓰는 표본 간격. ``lunar_python`` 의 ``LiuNian``·``LiuYue`` 간지는 부를 때마다 음력 해를 새로
#: 계산해(한 번에 수 ms) 전 표본을 돌리면 몇 분이 걸립니다. 표본을 고르는 기준은 결과와 무관한 간격뿐입니다.
FLOWING_LUCK_SAMPLE_STEP = 200


@cache
def handover_gaps() -> tuple[tuple[Sample, str, float], ...]:
    """(표본, 성별, 우리 첫 교운 − ``lunar_python`` 첫 교운(일))."""
    rows = []
    for s in samples()[::3]:
        china = from_unix(s.instant) + timedelta(hours=8)
        eight_char = Solar.fromYmdHms(*_ymdhm(china), 0).getLunar().getEightChar()
        for gender, code in (("male", 1), ("female", 0)):
            ours = calculate_four_pillars(*s.wall, gender=gender).luck_pillars
            assert ours is not None
            t = eight_char.getYun(code).getStartSolar()
            theirs = datetime(t.getYear(), t.getMonth(), t.getDay(), t.getHour(), t.getMinute(), tzinfo=UTC)
            gap = ours.pillars[0].start - (theirs - timedelta(hours=8))
            rows.append((s, gender, gap / timedelta(days=1)))
    return tuple(rows)


@cache
def flowing_luck_comparisons() -> tuple[tuple[int, str, str, tuple[str, ...] | None, tuple[str, ...] | None], ...]:
    """(연도, 우리 세운, ``lunar_python`` 세운, 우리 월운 열둘, ``lunar_python`` 월운 열둘).

    세운은 표본마다 ``lunar_python`` 이 내놓는 모든 해를 맞댑니다. 월운은 대운 ``i`` 번의 ``i`` 번째 해만 맞대
    (대운마다 해의 천간이 달라지도록) 시간을 줄이고, 나머지 해는 ``None`` 으로 둡니다.
    """
    rows = []
    for k, s in enumerate(samples()[::FLOWING_LUCK_SAMPLE_STEP]):
        china = from_unix(s.instant) + timedelta(hours=8)
        gender, code = (("male", 1), ("female", 0))[k % 2]
        saju = calculate_four_pillars(*s.wall, gender=gender)
        for i, da_yun in enumerate(
            Solar.fromYmdHms(*_ymdhm(china), 0).getLunar().getEightChar().getYun(code).getDaYun()
        ):
            for j, liu_nian in enumerate(da_yun.getLiuNian()):
                year = liu_nian.getYear()
                months = j == i % 10
                rows.append(
                    (
                        year,
                        get_yearly_luck(saju, year).pillar.hanja,
                        liu_nian.getGanZhi(),
                        tuple(m.pillar.hanja for m in get_monthly_luck(saju, year)) if months else None,
                        tuple(m.getGanZhi() for m in liu_nian.getLiuYue()) if months else None,
                    )
                )
    return tuple(rows)


def test_first_handover_agrees_within_two_double_hours() -> None:
    # given
    rows = handover_gaps()

    # when
    far = [(s, g, gap) for s, g, gap in rows if abs(gap) > LUCK_HANDOVER_TOLERANCE_DAYS]

    # then
    assert (len(rows) > 1_500, far) == (True, [])


def test_yearly_luck_pillars_never_disagree() -> None:
    # given
    rows = flowing_luck_comparisons()

    # when
    disagreements = [(year, ours, theirs) for year, ours, theirs, _, _ in rows if ours != theirs]

    # then
    assert (len(rows) > 800, len({ours for _, ours, _, _, _ in rows}), disagreements) == (True, 60, [])


def test_monthly_luck_pillars_never_disagree() -> None:
    # given
    rows = [(year, ours, theirs) for year, _, _, ours, theirs in flowing_luck_comparisons() if ours is not None]

    # when
    disagreements = [(year, ours, theirs) for year, ours, theirs in rows if ours != theirs]

    # then
    # 인월 간지가 다섯 가지(병인·무인·경인·임인·갑인)면 오호둔 다섯 갈래를 다 본 것입니다
    assert (len(rows) > 80, len({ours[0] for _, ours, _ in rows}), disagreements) == (True, 5, [])


#: 반올림 전 절입이 1900~2015년에 ``lunar_python`` 과 벌어져도 되는 최대 차이(초). 실측은 IAU 2000 세차율
#: 보정이 있을 때 2.8초, 빠지면 8.6초, 부호가 뒤집히면 16.1초라 그 사이에 둡니다.
RAW_OBSERVED_ERA_TOLERANCE_SECONDS = 6.0
#: (1800~1819년 평균 차이) − (2000~2019년 평균 차이)의 한도(초). 세차율이 틀리면 J2000 에서 멀수록 차이가
#: 기울어지므로 이 값이 가장 크게 움직이고, 모든 해에 같은 오프셋(ΔT 스냅샷 갱신 등)에는 둔감합니다.
#: 실측은 보정이 있을 때 −2.2초, 빠지면 +12.4초, 부호가 뒤집히면 +27.0초입니다.
PRECESSION_DRIFT_TOLERANCE_SECONDS = 6.0


def _raw_term_seconds(year: int, index: int) -> float:
    """전체 VSOP87D 로 푼, 분으로 반올림하기 전의 절입 순간(유닉스 초)."""
    target = (285 + 15 * index) % 360
    guess = date(year, 1, 5).toordinal() + 1721424.5 + index * 15.2184
    rough = ephemeris.solve_sun_longitude(target, guess)
    return ephemeris.unix_seconds_from_jd(ephemeris.solve_sun_longitude(target, rough, full_series()))


def _signed_gap(instant: float) -> float:
    """우리 절입 − 가장 가까운 ``lunar_python`` 절입(초)."""
    terms = their_terms()
    i = bisect.bisect(terms, instant)
    return min((instant - t for t in terms[max(i - 1, 0) : i + 1]), key=abs)


def _raw_gaps(years: range) -> list[float]:
    return [_signed_gap(_raw_term_seconds(year, index)) for year in years for index in range(24)]


@requires_vsop87
def test_raw_solar_terms_agree_within_seconds_while_delta_t_is_observed() -> None:
    # when
    gaps = _raw_gaps(range(1900, 2016))

    # then
    assert max(map(abs, gaps)) <= RAW_OBSERVED_ERA_TOLERANCE_SECONDS


@requires_vsop87
def test_solar_term_difference_does_not_drift_away_from_j2000() -> None:
    # when
    drift = statistics.mean(_raw_gaps(range(1800, 1820))) - statistics.mean(_raw_gaps(range(2000, 2020)))

    # then
    assert abs(drift) <= PRECESSION_DRIFT_TOLERANCE_SECONDS


# ---------------------------------------------------------------- 지장간
#
# ``lunar_python`` 의 지장간은 본기를 맨 앞에 두고, 구성은 「연해자평」 又地支藏遁歌 와 같아 왕지(자·묘·오·유)의
# 여기와 해의 무토가 없습니다. 그 다섯은 「삼명통회」 권2 论人元司事 에는 모두 있습니다(자 임·오 병·유 경은 「연해자평」
# 论天干地支暗藏总诀 에도 있습니다). 문헌 대조는 docs/four-pillars.md 의 "지장간" 절.

#: 문헌 표의 차이 — 「삼명통회」 论人元司事 에는 있고 「연해자평」 又地支藏遁歌 에는 없는 (지지, 자리, 천간)
LITERATURE_ONLY_IN_SAMMYEONG: list[tuple[str, str, str]] = [
    ("자", "initial", "임"),
    ("묘", "initial", "갑"),
    ("오", "initial", "병"),
    ("유", "initial", "경"),
    ("해", "initial", "무"),
]
SAME_COMPOSITION = ["축", "인", "진", "사", "미", "신", "술"]


def _theirs(branch: str) -> list[str]:
    """``lunar_python`` 의 지장간(본기가 맨 앞)을 한글로."""
    hidden = LunarUtil.ZHI_HIDE_GAN[EARTHLY_BRANCHES_HANJA[EARTHLY_BRANCHES.index(branch)]]
    return [HEAVENLY_STEMS[HEAVENLY_STEMS_HANJA.index(stem)] for stem in hidden]


def _placed(branch: str) -> list[tuple[str, str]]:
    """우리 지장간을 (자리, 천간)으로 — 없는 자리는 뺍니다."""
    h = get_hidden_stems(branch)
    return [(place, stem) for place, stem in (("initial", h.initial), ("middle", h.middle), ("main", h.main)) if stem]


def test_main_hidden_stem_agrees_for_every_branch() -> None:
    # when
    mismatches = [b for b in EARTHLY_BRANCHES if get_hidden_stems(b).main != _theirs(b)[0]]

    # then
    assert mismatches == []


def test_hidden_stem_composition_agrees_outside_the_five_disputed_branches() -> None:
    # when
    mismatches = [b for b in SAME_COMPOSITION if sorted(get_hidden_stems(b).stems) != sorted(_theirs(b))]

    # then
    assert mismatches == []


def test_hidden_stem_differences_are_exactly_the_literature_differences() -> None:
    # when
    ours_only = [(b, place, stem) for b in EARTHLY_BRANCHES for place, stem in _placed(b) if stem not in _theirs(b)]
    theirs_only = [(b, stem) for b in EARTHLY_BRANCHES for stem in _theirs(b) if stem not in get_hidden_stems(b).stems]

    # then
    assert (ours_only, theirs_only) == (LITERATURE_ONLY_IN_SAMMYEONG, [])


# ---------------------------------------------------------------- 12운성
#
# ``lunar_python`` 의 12운성(``EightChar.get*DiShi``)은 일간 기준 · 양생음사 · 화토동법 하나뿐이라 기본 관법만
# 대조합니다. 음양동생·수토동법은 tests/test_saju.py 에서 규칙과 문헌으로 검증합니다. 절입·자시 관법 차이가
# 끼지 않도록 ``lunar_python`` 이 뽑은 여덟 글자를 그대로 우리 함수에 넣습니다.

#: ``lunar_python`` 의 단계 이름(간체) → 우리 이름. 临官 은 우리 건록, 绝 은 절입니다.
THEIR_STAGE_NAMES = {
    "长生": "장생",
    "沐浴": "목욕",
    "冠带": "관대",
    "临官": "건록",
    "帝旺": "제왕",
    "衰": "쇠",
    "病": "병",
    "死": "사",
    "墓": "묘",
    "绝": "절",
    "胎": "태",
    "养": "양",
}


def _pillar(ganzhi: str) -> Pillar:
    """``lunar_python`` 의 한자 간지 두 글자 → 우리 기둥."""
    return Pillar(
        HEAVENLY_STEMS[HEAVENLY_STEMS_HANJA.index(ganzhi[0])], EARTHLY_BRANCHES[EARTHLY_BRANCHES_HANJA.index(ganzhi[1])]
    )


@cache
def stage_comparisons() -> tuple[tuple[FourPillars, tuple[str, ...], tuple[str, ...]], ...]:
    rows = []
    for s in samples():
        local = from_unix(s.instant, SEOUL)
        standard = local - (local.dst() or timedelta(0))
        eight = Solar.fromYmdHms(*_ymdhm(standard), local.second).getLunar().getEightChar()
        four = FourPillars(*(_pillar(g) for g in (eight.getYear(), eight.getMonth(), eight.getDay(), eight.getTime())))
        chart = get_twelve_stage_chart(four)
        theirs = (eight.getYearDiShi(), eight.getMonthDiShi(), eight.getDayDiShi(), eight.getTimeDiShi())
        rows.append(
            (four, (chart.year, chart.month, chart.day, chart.hour), tuple(THEIR_STAGE_NAMES[t] for t in theirs))
        )
    return tuple(rows)


def test_twelve_stages_of_all_four_branches_agree() -> None:
    # when
    mismatches = [(four, ours, theirs) for four, ours, theirs in stage_comparisons() if ours != theirs]

    # then
    assert mismatches == []


def test_twelve_stage_comparison_covers_every_stem_and_branch_pair() -> None:
    # when
    pairs = {(four.day.heavenly_stem, p.earthly_branch) for four, _, _ in stage_comparisons() for p in four.pillars}

    # then
    assert len(pairs) == len(HEAVENLY_STEMS) * len(EARTHLY_BRANCHES)


# ---------------------------------------------------------------- 태원 · 명궁
#
# ``lunar_python`` 의 ``EightChar.getTaiYuan``·``getMingGong`` 과 맞댑니다. 12운성처럼 ``lunar_python`` 이 뽑은
# 여덟 글자를 그대로 넣어 절입·자시 관법 차이를 뺍니다(태원은 월주, 명궁은 연간·월지·시지만 씀).


@cache
def palace_comparisons() -> tuple[tuple[FourPillars, tuple[str, str], tuple[str, str]], ...]:
    rows = []
    for s in samples():
        local = from_unix(s.instant, SEOUL)
        standard = local - (local.dst() or timedelta(0))
        eight = Solar.fromYmdHms(*_ymdhm(standard), local.second).getLunar().getEightChar()
        four = FourPillars(*(_pillar(g) for g in (eight.getYear(), eight.getMonth(), eight.getDay(), eight.getTime())))
        ours = (
            get_taiwon(four.month.heavenly_stem, four.month.earthly_branch).korean,
            get_myeonggung(four.year.heavenly_stem, four.month.earthly_branch, four.hour.earthly_branch).korean,
        )
        theirs = (_pillar(eight.getTaiYuan()).korean, _pillar(eight.getMingGong()).korean)
        rows.append((four, ours, theirs))
    return tuple(rows)


def test_taiwon_and_myeonggung_agree() -> None:
    # when
    mismatches = [(four, ours, theirs) for four, ours, theirs in palace_comparisons() if ours != theirs]

    # then
    assert mismatches == []


def test_palace_comparison_covers_every_month_hour_pair_and_all_sixty_results() -> None:
    # when
    rows = palace_comparisons()
    coverage = (
        len({(four.month.earthly_branch, four.hour.earthly_branch) for four, _, _ in rows}),
        len({ours[0] for _, ours, _ in rows}),
        len({ours[1] for _, ours, _ in rows}),
    )

    # then
    assert coverage == (144, 60, 60)


# ---------------------------------------------------------------- 납음오행
#
# ``lunar_python`` 의 ``LunarUtil.NAYIN`` 은 60갑자마다 납음 이름(간체)을 한자로 둡니다. 우리 한자 이름과 글자 체계만
# 다르므로(번체·간체, 路旁→路傍·白蜡→白鑞) 간체를 번체로, 두 글자를 우리 표기(「삼명통회」 영인본)로 옮겨 맞댑니다.

SIMPLIFIED_TO_TRADITIONAL = str.maketrans(
    {"炉": "爐", "剑": "劍", "锋": "鋒", "头": "頭", "涧": "澗", "蜡": "鑞", "旁": "傍", "杨": "楊", "雳": "靂",
     "长": "長", "灯": "燈", "驿": "驛", "钗": "釵", "钏": "釧"}
)  # fmt: skip


def test_nayin_names_agree_for_all_sixty_pairs() -> None:
    # when
    mismatches = [
        (gz, ours.hanja, theirs)
        for gz, theirs in LunarUtil.NAYIN.items()
        if (ours := get_nayin(*_pillar(gz).korean)).hanja != theirs.translate(SIMPLIFIED_TO_TRADITIONAL)
    ]

    # then
    assert mismatches == []
    assert len(LunarUtil.NAYIN) == 60


# ---------------------------------------------------------------- 합·충
#
# ``lunar_python`` 의 ``LunarUtil`` 은 천간합(``HE_GAN_5``)·천간충(``CHONG_GAN_4``)·육합(``HE_ZHI_6``)·충(``CHONG``)
# 짝을 글자마다 하나씩 표로 둡니다(천간충은 무·기 자리가 빈 문자열). 합화 오행과 삼합·형·파·해는 없어 짝만 맞댑니다.
# 연·월 두 자리에 글자를 놓고 그 사이에 나온 관계만 봅니다.


def _relation_pairs(kind: str, glyphs: tuple[str, ...], stems: bool) -> set[tuple[str, str]]:
    """``kind`` 관계가 나오는 (연, 월) 글자 쌍 — 순서쌍 전부."""
    found = set()
    for i, j in product(range(len(glyphs)), repeat=2):
        year, month = (
            (Pillar(HEAVENLY_STEMS[i], "축"), Pillar(HEAVENLY_STEMS[j], "축"))
            if stems
            else (Pillar("갑", EARTHLY_BRANCHES[i]), Pillar("갑", EARTHLY_BRANCHES[j]))
        )
        relations = find_relations(FourPillars(year, month, Pillar("갑", "축"), Pillar("갑", "축")))
        if any(r.kind == kind and [p for p, _ in r.members] == ["year", "month"] for r in relations):
            found.add((glyphs[i], glyphs[j]))
    return found


def _their_pairs(table: tuple[str, ...], glyphs: tuple[str, ...], hanja: tuple[str, ...]) -> set[tuple[str, str]]:
    """``lunar_python`` 표의 (글자, 짝) — 빈 칸은 짝이 없는 글자."""
    return {(glyph, glyphs[hanja.index(partner)]) for glyph, partner in zip(glyphs, table, strict=True) if partner}


@pytest.mark.parametrize(
    ("kind", "table", "stems"),
    [
        ("천간합", LunarUtil.HE_GAN_5, True),
        ("천간충", LunarUtil.CHONG_GAN_4, True),
        ("육합", LunarUtil.HE_ZHI_6, False),
        ("충", LunarUtil.CHONG, False),
    ],
)
def test_combination_and_clash_pairs_agree(kind: str, table: tuple[str, ...], stems: bool) -> None:
    # given
    glyphs, hanja = (HEAVENLY_STEMS, HEAVENLY_STEMS_HANJA) if stems else (EARTHLY_BRANCHES, EARTHLY_BRANCHES_HANJA)

    # when
    ours = _relation_pairs(kind, glyphs, stems)
    theirs = _their_pairs(table, glyphs, hanja)

    # then
    assert (sorted(ours - theirs), sorted(theirs - ours)) == ([], [])
