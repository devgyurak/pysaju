"""세운·월운 — 간지는 공표값과 손으로 적은 오호둔 표, 십신은 십신표 규칙, 대운 연결은 교운 순간 경계에서 봅니다."""

from __future__ import annotations

import dataclasses
from datetime import datetime, timedelta

import pytest

from pysaju import (
    LuckPillar,
    LuckPillarInfo,
    Pillar,
    SajuResult,
    TenGodPair,
    calculate_four_pillars,
    get_monthly_luck,
    get_solar_term,
    get_yearly_luck,
)
from pysaju.options import Gender, TenGod

#: 1987-03-08 07:40(한국) 남성 — 정묘년 생, 일간 병
BIRTH = (1987, 3, 8, 7, 40)
#: 대운 한 칸 = 10 × 365.2425일
DECADE = timedelta(seconds=315_569_520)
#: 절기 달을 여는 절 — 인월 입춘 … 자월 대설, 축월은 다음 해 소한
JEOL_NAMES = ["입춘", "경칩", "청명", "입하", "망종", "소서", "입추", "백로", "한로", "입동", "대설", "소한"]


def _saju(*, gender: Gender | None = "male") -> SajuResult:
    saju = calculate_four_pillars(*BIRTH, gender=gender)
    assert saju.day.heavenly_stem == "병"
    return saju


def _with_luck_starts(*starts: datetime) -> SajuResult:
    """교운 순간만 정해 둔 대운 목록을 붙인 사주 — 대운 연결 규칙만 따로 보기 위한 것."""
    names = (Pillar("갑", "자"), Pillar("을", "축"), Pillar("병", "인"))
    pillars = tuple(LuckPillar(age=1 + 10 * i, pillar=names[i], start=start) for i, start in enumerate(starts))
    info = LuckPillarInfo(forward=True, start_age=1, start_years=0, start_months=0, start_days=0, pillars=pillars)
    return dataclasses.replace(_saju(gender=None), luck_pillars=info)


# ---------------------------------------------------------------- 간지


@pytest.mark.parametrize(("year", "name"), [(1984, "갑자"), (2026, "병오"), (2000, "경진"), (1800, "경신")])
def test_yearly_pillar_matches_the_published_year_name(year: int, name: str) -> None:
    # when
    luck = get_yearly_luck(_saju(), year)

    # then
    assert (luck.year, luck.korean) == (year, name)


@pytest.mark.parametrize("year", [1800, 1984, 2026, 2239])
def test_yearly_pillars_repeat_every_sixty_years(year: int) -> None:
    # given
    saju = _saju()

    # when
    now, later = get_yearly_luck(saju, year), get_yearly_luck(saju, year + 60)

    # then
    assert now.pillar == later.pillar


@pytest.mark.parametrize(
    ("year", "months"),
    [
        # 오호둔 — 갑·기년 병인, 을·경년 무인, 병·신년 경인, 정·임년 임인, 무·계년 갑인부터 차례로
        (1984, "병인 정묘 무진 기사 경오 신미 임신 계유 갑술 을해 병자 정축"),
        (1989, "병인 정묘 무진 기사 경오 신미 임신 계유 갑술 을해 병자 정축"),
        (1985, "무인 기묘 경진 신사 임오 계미 갑신 을유 병술 정해 무자 기축"),
        (1990, "무인 기묘 경진 신사 임오 계미 갑신 을유 병술 정해 무자 기축"),
        (2026, "경인 신묘 임진 계사 갑오 을미 병신 정유 무술 기해 경자 신축"),
        (1991, "경인 신묘 임진 계사 갑오 을미 병신 정유 무술 기해 경자 신축"),
        (1987, "임인 계묘 갑진 을사 병오 정미 무신 기유 경술 신해 임자 계축"),
        (1992, "임인 계묘 갑진 을사 병오 정미 무신 기유 경술 신해 임자 계축"),
        (1988, "갑인 을묘 병진 정사 무오 기미 경신 신유 임술 계해 갑자 을축"),
        (1993, "갑인 을묘 병진 정사 무오 기미 경신 신유 임술 계해 갑자 을축"),
    ],
)
def test_monthly_pillars_follow_the_five_tigers_rule(year: int, months: str) -> None:
    # when
    luck = get_monthly_luck(_saju(), year)

    # then
    assert ([m.month for m in luck], [m.korean for m in luck]) == (list(range(1, 13)), months.split())


@pytest.mark.parametrize("year", [1800, 2026, 2300])
def test_each_month_opens_at_its_jeol(year: int) -> None:
    # given
    expected = [get_solar_term(year, 2 * m) for m in range(1, 12)] + [get_solar_term(year + 1, 0)]

    # when
    terms = [m.term for m in get_monthly_luck(_saju(), year)]

    # then
    assert ([t.name for t in terms], terms) == (JEOL_NAMES, expected)


@pytest.mark.parametrize("year", [1800, 2026, 2300])
def test_yearly_luck_runs_from_lichun_to_the_next_lichun(year: int) -> None:
    # when
    luck = get_yearly_luck(_saju(), year)

    # then
    assert (luck.start, luck.end) == (get_solar_term(year, 2).date, get_solar_term(year + 1, 2).date)


@pytest.mark.parametrize("year", [1800, 2026, 2300])
def test_each_month_ends_when_the_next_one_starts(year: int) -> None:
    # given
    saju = _saju()
    yearly = get_yearly_luck(saju, year)

    # when
    months = get_monthly_luck(saju, year)

    # then
    # 축월의 끝은 다음 해 입춘 — 세운의 끝과 같습니다. 축월도 그 세운의 연도에 듭니다
    assert ([m.end for m in months], {m.year for m in months}) == (
        [m.term.date for m in months[1:]] + [yearly.end],
        {year},
    )


def test_first_month_starts_with_the_year() -> None:
    # given
    saju = _saju()

    # when
    year, months = get_yearly_luck(saju, 2026), get_monthly_luck(saju, 2026)

    # then
    assert (months[0].term.date, months[-1].term.date < year.end) == (year.start, True)


# ---------------------------------------------------------------- 십신


@pytest.mark.parametrize(
    ("year", "gods"),
    [
        # 일간 병(양화). 지지는 본기로 셉니다 — 자 계, 오 정, 미 기, 유 신
        (1984, ("편인", "정관")),  # 갑자
        (2026, ("비견", "겁재")),  # 병오
        (2027, ("겁재", "상관")),  # 정미
        (2029, ("상관", "정재")),  # 기유
        (2032, ("편관", "정관")),  # 임자
    ],
)
def test_yearly_ten_gods_are_counted_from_the_day_master(year: int, gods: tuple[TenGod, TenGod]) -> None:
    # when
    luck = get_yearly_luck(_saju(), year)

    # then
    assert luck.ten_gods == TenGodPair(*gods)


@pytest.mark.parametrize(
    ("month", "gods"),
    [
        # 2026 병오년, 일간 병. 인 본기 갑, 사 병, 술 무, 축 기
        (1, ("편재", "편인")),  # 경인
        (4, ("정관", "비견")),  # 계사
        (9, ("식신", "식신")),  # 무술
        (12, ("정재", "상관")),  # 신축
    ],
)
def test_monthly_ten_gods_are_counted_from_the_day_master(month: int, gods: tuple[TenGod, TenGod]) -> None:
    # when
    luck = get_monthly_luck(_saju(), 2026)[month - 1]

    # then
    assert luck.ten_gods == TenGodPair(*gods)


# ---------------------------------------------------------------- 걸린 대운


@pytest.mark.parametrize(("offset", "expected"), [(-1, "을축"), (0, "을축"), (1, "갑자")])
def test_yearly_luck_pillar_switches_at_the_exact_handover_second(offset: int, expected: str) -> None:
    # given
    lichun = get_solar_term(2026, 2).date
    saju = _with_luck_starts(lichun - DECADE / 2, lichun + timedelta(seconds=offset))

    # when
    luck = get_yearly_luck(saju, 2026).luck_pillar

    # then
    assert luck is not None
    assert luck.korean == expected


@pytest.mark.parametrize(("offset", "expected"), [(-1, "을축"), (0, "을축"), (1, "갑자")])
def test_monthly_luck_pillar_switches_at_the_exact_handover_second(offset: int, expected: str) -> None:
    # given
    mangjong = get_solar_term(2026, 10).date
    saju = _with_luck_starts(mangjong - DECADE / 2, mangjong + timedelta(seconds=offset))

    # when
    months = get_monthly_luck(saju, 2026)

    # then
    assert [m.luck_pillar.korean if m.luck_pillar else None for m in months[3:6]] == ["갑자", expected, "을축"]


@pytest.mark.parametrize(("offset", "expected"), [(0, None), (1, "갑자")])
def test_luck_pillar_ends_ten_years_after_its_start(offset: int, expected: str | None) -> None:
    # given
    lichun = get_solar_term(2026, 2).date
    saju = _with_luck_starts(lichun - DECADE + timedelta(seconds=offset))

    # when
    luck = get_yearly_luck(saju, 2026).luck_pillar

    # then
    assert (luck.korean if luck else None) == expected


def test_luck_pillar_is_absent_without_gender() -> None:
    # given
    saju = _saju(gender=None)

    # when
    year, months = get_yearly_luck(saju, 2026), get_monthly_luck(saju, 2026)

    # then
    assert [year.luck_pillar, *(m.luck_pillar for m in months)] == [None] * 13


def test_luck_pillar_is_absent_before_the_first_handover() -> None:
    # given
    # 경칩(3월 6일) 1.82일 뒤 출생, 정묘년 남성이라 역행 — 첫 교운은 1.82 / 3 ≈ 0.61년(222일) 뒤인 10월 중순
    # (한로와 입동 사이)
    saju = _saju()
    assert saju.luck_pillars is not None
    first = saju.luck_pillars.pillars[0]

    # when
    year, months = get_yearly_luck(saju, 1987), get_monthly_luck(saju, 1987)

    # then
    assert (year.luck_pillar, [m.luck_pillar for m in months]) == (None, [None] * 9 + [first] * 3)


def test_luck_pillar_is_absent_after_the_last_one_ends() -> None:
    # given
    # 대운 열 개의 마지막은 2077년 10월 교운이라 2087년 10월에 끝납니다
    saju = _saju()
    assert saju.luck_pillars is not None
    last = saju.luck_pillars.pillars[-1]

    # when
    inside, outside = get_yearly_luck(saju, 2087).luck_pillar, get_yearly_luck(saju, 2088).luck_pillar

    # then
    assert (last.start.year, inside, outside) == (2077, last, None)


def test_yearly_luck_pillar_of_2026_is_the_fourth_one() -> None:
    # given
    # 첫 교운은 1987년 10월(경칩 1.82일 뒤 출생 → 약 0.61년 뒤)이라 2026년 2월 입춘은 30년 뒤 교운(2017년 10월)에 든
    # 네 번째 대운 안입니다. 월주 계묘에서 역행 네 칸 — 임인·신축·경자·기해. 나이는 1 + 30
    saju = _saju()

    # when
    luck = get_yearly_luck(saju, 2026).luck_pillar

    # then
    assert luck is not None
    assert (luck.korean, luck.age, luck.start.year, luck.start.month) == ("기해", 31, 2017, 10)
