"""삼재 — 「동국세시기」 정월 원일 조의 삼재법을 한글로 옮긴 표와 「숙종실록」의 사례에서 봅니다."""

from __future__ import annotations

import pytest

from pysaju import (
    THREE_DISASTER_STAGES,
    get_three_disaster,
    get_three_disaster_branches,
    get_twelve_spirit,
)
from pysaju.constants import EARTHLY_BRANCHES

#: 「동국세시기」(홍석모, 1849) 정월 원일 조 — "三災法巳酉丑生亥子丑年 申子辰生寅卯辰年 亥卯未生巳午未年
#: 寅午戌生申酉戌年". 태어난 해의 지지 셋씩 묶어 삼재가 드는 해의 지지 셋을 적은 것을 그대로 옮겼습니다.
#: 우리 :data:`pysaju.constants.THREE_COMBINATIONS` 와 따로 적습니다.
DONGGUK_SESIGI = {
    "사유축": "해자축",
    "신자진": "인묘진",
    "해묘미": "사오미",
    "인오술": "신유술",
}
LITERATURE = {born: tuple(years) for group, years in DONGGUK_SESIGI.items() for born in group}


@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_three_disaster_years_match_the_dongguk_sesigi_table(branch: str) -> None:
    # when
    years = get_three_disaster_branches(branch)

    # then
    assert years == LITERATURE[branch]


def test_the_annals_case_of_1701_is_the_first_year() -> None:
    # given
    # 「숙종실록」 35권, 숙종 27년(1701, 신사년) 9월 28일 — 그해 정월 무녀가 "금년에 기해생에게 삼재가 있다"
    # (今年己亥生有三災)고 했다는 진술. 기해생의 지지는 해, 1701년의 지지는 사
    born, year = "해", 1701

    # when
    stage = get_three_disaster(born, year)

    # then
    assert stage == "들삼재"


@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_three_consecutive_years_are_named_in_order_and_the_other_nine_are_free(branch: str) -> None:
    # given
    # 1984 갑자년부터 열두 해면 지지 열둘을 한 번씩 지납니다
    years = range(1984, 1996)

    # when
    stages = {EARTHLY_BRANCHES[(y - 1984) % 12]: get_three_disaster(branch, y) for y in years}

    # then
    # 「동국세시기」의 "生年隔九而入三災" — 세 해 삼재 뒤 아홉 해를 건너 다시 듭니다
    first, second, third = LITERATURE[branch]
    free = {b: None for b in EARTHLY_BRANCHES if b not in LITERATURE[branch]}
    assert stages == {first: "들삼재", second: "눌삼재", third: "날삼재", **free}


@pytest.mark.parametrize(("born", "years"), [("자", (2022, 2023, 2024)), ("오", (2028, 2029, 2030))])
def test_the_stages_fall_on_consecutive_calendar_years(born: str, years: tuple[int, int, int]) -> None:
    # when
    stages = tuple(get_three_disaster(born, y) for y in (years[0] - 1, *years, years[-1] + 1))

    # then
    # 2022 임인·2023 계묘·2024 갑진 / 2028 무신·2029 기유·2030 경술
    assert stages == (None, *THREE_DISASTER_STAGES, None)


@pytest.mark.parametrize("year", [13, 1701, 2026, 9999])
def test_three_disaster_repeats_every_twelve_years(year: int) -> None:
    # when
    now = [get_three_disaster(b, year) for b in EARTHLY_BRANCHES]
    earlier = [get_three_disaster(b, year - 12) for b in EARTHLY_BRANCHES]

    # then
    assert now == earlier


@pytest.mark.parametrize("branch", EARTHLY_BRANCHES)
def test_three_disaster_years_are_the_horse_harm_and_canopy_spirits_of_the_year_branch(branch: str) -> None:
    # when
    spirits = tuple(get_twelve_spirit(b, base_branch=branch) for b in get_three_disaster_branches(branch))

    # then
    # 삼재는 생지와 충하는 자리부터 세 해 — 연지 기준 12신살로는 역마·육해·화개입니다
    assert spirits == ("역마", "육해", "화개")
