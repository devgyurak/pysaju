"""일진·일운 — 일진은 KASI 자료와 「조선왕조실록」 기사 머리의 일진, 십신은 손으로 적은 십신표에서 봅니다."""

from __future__ import annotations

from datetime import date, timedelta
from itertools import pairwise

import pytest

from pysaju import (
    SajuResult,
    SolarDate,
    calculate_four_pillars,
    get_daily_luck,
    get_day_pillar,
    lunar_to_solar,
)
from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS
from tests.kasi import kasi_months, requires_kasi

#: 1987-03-08 07:40(한국) — 일간 병
BIRTH = (1987, 3, 8, 7, 40)

#: 일간 병에서 본 천간의 십신 — 십신표(같은 오행 비견·겁재, 내가 생하면 식신·상관, 내가 극하면 편재·정재,
#: 나를 극하면 편관·정관, 나를 생하면 편인·정인, 음양이 같으면 앞쪽)를 손으로 옮긴 것
BYEONG_STEM_TEN_GODS = {
    "갑": "편인",
    "을": "정인",
    "병": "비견",
    "정": "겁재",
    "무": "식신",
    "기": "상관",
    "경": "편재",
    "신": "정재",
    "임": "편관",
    "계": "정관",
}
#: 지지의 본기(정기) — 자 계, 축 기, 인 갑, 묘 을, 진 무, 사 병, 오 정, 미 기, 신 경, 유 신, 술 무, 해 임
MAIN_STEM = dict(zip(EARTHLY_BRANCHES, "계기갑을무병정기경신무임", strict=True))


def _saju() -> SajuResult:
    saju = calculate_four_pillars(*BIRTH)
    assert saju.day.heavenly_stem == "병"
    return saju


def _kasi_mismatches() -> list[tuple[date, str, str]]:
    return [
        (m.first_day, m.iljin, ours)
        for m in kasi_months()
        if (ours := get_day_pillar(m.first_day.year, m.first_day.month, m.first_day.day).korean) != m.iljin
    ]


def _days(start: date, count: int) -> list[date]:
    return [start + timedelta(days=i) for i in range(count)]


# ---------------------------------------------------------------- 일진


@requires_kasi
def test_day_pillar_matches_every_kasi_month_start() -> None:
    # when
    mismatches = _kasi_mismatches()

    # then
    assert (len(kasi_months()), mismatches) == (8162, [])


@pytest.mark.parametrize(
    ("lunar", "name"),
    [
        # 「세종실록」 113권, 세종 28년 9월 29일 갑오 — 훈민정음이 이루어진 기사
        ((1446, 9, 29), "갑오"),
        # 「숙종실록」 35권, 숙종 27년 9월 28일 임자
        ((1701, 9, 28), "임자"),
        # 「고종실록」 33권, 고종 32년 11월 15일 신해 — 태양력으로 바꾸기 이틀 전
        ((1895, 11, 15), "신해"),
    ],
)
def test_day_pillar_matches_the_annals_header(lunar: tuple[int, int, int], name: str) -> None:
    # given
    solar = lunar_to_solar(*lunar)

    # when
    pillar = get_day_pillar(solar.year, solar.month, solar.day)

    # then
    assert pillar.korean == name


def test_day_pillar_advances_one_step_a_day() -> None:
    # given
    days = _days(date(2026, 12, 1), 61)

    # when
    names = [get_day_pillar(d.year, d.month, d.day) for d in days]

    # then
    # 60일 동안 천간·지지가 하루 한 칸씩 나아가 60갑자를 모두 지나고, 61번째 날 처음으로 돌아옵니다
    steps = {
        (
            (HEAVENLY_STEMS.index(b.heavenly_stem) - HEAVENLY_STEMS.index(a.heavenly_stem)) % 10,
            (EARTHLY_BRANCHES.index(b.earthly_branch) - EARTHLY_BRANCHES.index(a.earthly_branch)) % 12,
        )
        for a, b in pairwise(names)
    }
    assert (steps, len(set(names[:60])), names[60]) == ({(1, 1)}, 60, names[0])


@pytest.mark.parametrize("start", [date(1, 1, 1), date(1582, 10, 4), date(9999, 11, 1)], ids=str)
def test_day_pillar_repeats_every_sixty_days_across_the_whole_range(start: date) -> None:
    # given
    # 날짜는 그레고리력을 거슬러 늘린 달력으로 받으므로 1582-10-04 뒤도 하루씩 이어집니다
    later = start + timedelta(days=60)

    # when
    pillars = get_day_pillar(start.year, start.month, start.day), get_day_pillar(later.year, later.month, later.day)

    # then
    assert pillars[0] == pillars[1]


@pytest.mark.parametrize(("year", "month", "day", "hour"), [(2026, 12, 2, 0), (2026, 12, 2, 12), (1987, 5, 20, 1)])
def test_day_pillar_equals_the_day_pillar_of_a_birth_recorded_on_that_date(
    year: int, month: int, day: int, hour: int
) -> None:
    # given
    # 1987-05-20 01:00 은 서머타임 기록이라 표준시로 00:00 — 날짜는 그대로입니다
    saju = calculate_four_pillars(year, month, day, hour, 0)

    # when
    pillar = get_day_pillar(year, month, day)

    # then
    assert pillar == saju.day


def test_a_midnight_hour_record_under_daylight_saving_falls_on_the_previous_day() -> None:
    # given
    # IANA tz database 의 Asia/Seoul — 1987-05-10 ~ 10-11 서머타임(UTC+10). 서머타임 00:30 은 표준시로 전날 23:30
    saju = calculate_four_pillars(1987, 5, 20, 0, 30)

    # when
    previous, recorded = get_day_pillar(1987, 5, 19), get_day_pillar(1987, 5, 20)

    # then
    assert (saju.day == previous, saju.day == recorded) == (True, False)


# ---------------------------------------------------------------- 일운


def test_daily_luck_carries_the_date_and_its_day_pillar() -> None:
    # given
    # 양력 1701-10-29 는 음력 숙종 27년 9월 28일 — 「숙종실록」 기사 머리의 일진은 임자
    saju = _saju()

    # when
    luck = get_daily_luck(saju, 1701, 10, 29)

    # then
    assert (luck.date, luck.korean, luck.pillar == get_day_pillar(1701, 10, 29)) == (
        SolarDate(1701, 10, 29),
        "임자",
        True,
    )


def test_daily_luck_ten_gods_follow_the_ten_god_table() -> None:
    # given
    # 2026-12-01 부터 60일이면 60갑자를 모두 지나 천간 열·지지 열둘을 전부 봅니다
    saju = _saju()
    days = _days(date(2026, 12, 1), 60)

    # when
    lucks = [get_daily_luck(saju, d.year, d.month, d.day) for d in days]

    # then
    wrong = [
        (luck.korean, luck.ten_gods)
        for luck in lucks
        if (luck.ten_gods.stem, luck.ten_gods.branch)
        != (
            BYEONG_STEM_TEN_GODS[luck.pillar.heavenly_stem],
            BYEONG_STEM_TEN_GODS[MAIN_STEM[luck.pillar.earthly_branch]],
        )
    ]
    assert wrong == []
