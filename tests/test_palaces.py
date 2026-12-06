"""태원·명궁 — 「삼명통회」 권2 의 論胎元·論坐命宫 과 간지 산술.

기대값의 출처(우리 ``pysaju.constants`` 를 쓰지 않고 글자로 따로 적음)
- 論胎元: 「戊子生甲寅月往往便以一巳為胎 葢言乙巳是生月前十日」 — 갑인월 → 을사(월간 +1, 월지 +3).
- 論坐命宫: 「從子上起正月亥上二月戌三酉四申五未六午七巳八辰九夘十寅十一丑十二逆行十二位次 将所生之時加於所生之月
  順行十二位逢卯即安命宫」 과 예 「甲子年三月生人得戌時生 … 命坐卯宫 … 甲巳之年丙作首乃丁夘宫也」.
- 천간: 「起月之法」(論遁月時 의 甲己之年丙作首 · 乙庚之嵗戊為頭 · 丙辛之嵗尋庚上 · 丁壬壬位順行流 · 戊癸甲寅).
- 손으로 따진 원국 1987-03-08 07:40(정묘·계묘·병진·임진): 태원 갑오, 명궁은 묘월(이월 → 해 자리)에 진시를 얹어
  순행하면 묘가 술에 닿고, 정년 인 = 임인에서 세어 경술.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from pysaju import (
    InvalidInputError,
    Pillar,
    calculate_four_pillars,
    get_myeonggung,
    get_taiwon,
)

STEMS = "갑을병정무기경신임계"
BRANCHES = "자축인묘진사오미신유술해"
#: 論坐命宫 의 달 자리 — 정월부터 십이월까지 「子 亥 戌 酉 申 未 午 巳 辰 卯 寅 丑」
MONTH_PLACES = "자해술유신미오사진묘인축"
#: 월건 — 정월 인 … 십일월 자, 십이월 축
MONTH_BRANCHES = "인묘진사오미신유술해자축"
#: 起月之法 — 연간 → 그해 인(寅)의 천간(갑기 병, 을경 무, 병신 경, 정임 임, 무계 갑)
FIRST_STEM = dict(zip(STEMS, "병무경임갑병무경임갑", strict=True))


def _sexagenary() -> list[tuple[str, str]]:
    return [(STEMS[i % 10], BRANCHES[i % 12]) for i in range(60)]


def _taiwon_by_letters(stem: str, branch: str) -> str:
    return STEMS[(STEMS.index(stem) + 1) % 10] + BRANCHES[(BRANCHES.index(branch) + 3) % 12]


def _myeonggung_by_procedure(year_stem: str, month_branch: str, hour_branch: str) -> str:
    """論坐命宫 의 절차를 글자 그대로 — 달 자리에 시진을 얹고 한 칸씩 순행해 묘가 닿는 자리를 찾습니다."""
    place = MONTH_PLACES[MONTH_BRANCHES.index(month_branch)]
    position = BRANCHES.index(place)
    label = BRANCHES.index(hour_branch)
    while BRANCHES[label] != "묘":
        position = (position + 1) % 12
        label = (label + 1) % 12
    palace = BRANCHES[position]
    # 그해 인(寅)의 천간에서 지지 순서대로 한 칸에 한 천간씩.
    stem = STEMS[(STEMS.index(FIRST_STEM[year_stem]) + (BRANCHES.index(palace) - BRANCHES.index("인")) % 12) % 10]
    return stem + palace


def test_taiwon_of_jiayin_month_is_yisi_as_the_text_says() -> None:
    # when
    taiwon = get_taiwon("갑", "인")

    # then
    assert taiwon == Pillar("을", "사")


def test_taiwon_moves_month_stem_one_and_month_branch_three_for_all_sixty() -> None:
    # when
    mismatches = [
        (stem, branch, ours)
        for stem, branch in _sexagenary()
        if (ours := get_taiwon(stem, branch).korean) != _taiwon_by_letters(stem, branch)
    ]

    # then
    assert mismatches == []


def test_myeonggung_of_the_worked_example_is_dingmao() -> None:
    # when
    # 갑자년 삼월(진월) 술시 — 「命坐卯宫 … 甲巳之年丙作首乃丁夘宫也」
    palace = get_myeonggung("갑", "진", "술")

    # then
    assert palace == Pillar("정", "묘")


def test_myeonggung_follows_the_text_procedure_for_every_year_month_and_hour() -> None:
    # given
    cases = [(y, m, h) for y in STEMS for m in BRANCHES for h in BRANCHES]

    # when
    mismatches = [
        (y, m, h, ours)
        for y, m, h in cases
        if (ours := get_myeonggung(y, m, h).korean) != _myeonggung_by_procedure(y, m, h)
    ]

    # then
    assert (len(cases), mismatches) == (1440, [])


def test_saju_carries_taiwon_and_myeonggung_of_a_hand_computed_chart() -> None:
    # when
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    assert (saju.taiwon.korean, saju.myeonggung.korean) == ("갑오", "경술")


def test_unknown_birth_time_keeps_taiwon_and_holds_myeonggung() -> None:
    # when
    saju = calculate_four_pillars(1987, 3, 8)

    # then
    assert (saju.taiwon.korean, saju.myeonggung) == ("갑오", None)


def test_myeonggung_follows_the_hour_branch_of_the_chart() -> None:
    # given
    # 같은 날 09:30(사시)은 진시보다 한 시진 뒤 — 묘가 닿는 자리는 한 칸 앞(유)으로 옵니다.
    later = calculate_four_pillars(1987, 3, 8, 9, 30)

    # when
    palace = later.myeonggung

    # then
    assert (later.hour.earthly_branch, palace.korean) == ("사", "기유")


@pytest.mark.parametrize(
    ("call", "error"),
    [
        (lambda: get_taiwon("갑", "축"), InvalidInputError),
        (lambda: get_taiwon("갑", "x"), InvalidInputError),
        (lambda: get_taiwon(1, "인"), TypeError),  # ty: ignore[invalid-argument-type] — 잘못된 타입을 일부러 넘김
        (lambda: get_myeonggung("갑", "진", "x"), InvalidInputError),
        (lambda: get_myeonggung("갑", None, "술"), TypeError),  # ty: ignore[invalid-argument-type] — 일부러 None
    ],
    ids=["not-sexagenary", "bad-branch", "stem-not-str", "bad-hour-branch", "month-branch-none"],
)
def test_invalid_input_is_rejected(call: Callable[[], Pillar], error: type[Exception]) -> None:
    # when & then
    with pytest.raises(error):
        call()
