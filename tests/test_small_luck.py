"""소운(小運) — 「삼명통회」 권2 論小運(위키문헌 사고전서본, 판 761691)의 두 법.

기대값은 원문의 절차를 이 파일에 글자로 따로 적어 도출합니다(우리 상수·구현을 쓰지 않음).

- 시주법(醉醒子): 「男女小運皆由時生而行之 逆順亦以年定 如陽命陽年甲子時生 堕地即行乙丑 二嵗丙寅 一位一年週而復始
  隂命陽年逆行亦然」 — 시주에서 한 해 한 칸, 1세가 시주의 다음(순행)·앞(역행). 방향은 대운처럼 연간 음양 × 남녀.
- 고정 시작: 「男起丙寅順行 女起壬申逆行 一定而不可易也」 — 1세가 남 병인·여 임신.
- 손으로 따진 원국 1987-03-08 07:40(정묘·계묘·병진·임진): 정묘는 음년이라 남자 역행(1세 신묘), 여자 순행(1세 계사).
"""

from __future__ import annotations

from functools import cache

import pytest

from pysaju import (
    Gender,
    InvalidInputError,
    SajuResult,
    calculate_four_pillars,
    get_small_luck,
)

#: 60갑자를 글자로 — 천간 열과 지지 열둘을 함께 한 칸씩
STEMS = "갑을병정무기경신임계"
BRANCHES = "자축인묘진사오미신유술해"
CYCLE: list[str] = [STEMS[i % 10] + BRANCHES[i % 12] for i in range(60)]
#: 양간 — 대운과 같은 순역(양간 남·음간 여 순행)
YANG_STEMS = "갑병무경임"
#: 원문의 예와 같은 원국 — 1984 갑자년(양년), 1984-03-11 00:30 은 갑진일 갑자시
TEXT_EXAMPLE = (1984, 3, 11, 0, 30)
#: 시주법 전수 대조의 표본 — 연간 열(1984~1993) × 날 열 × 시진 열둘
SAMPLE_BIRTHS = [(1984 + y, 3 + y % 5, 10 + d, h, 30) for y in range(10) for d in range(10) for h in range(0, 24, 2)]
#: 한 바퀴(60)를 넘겨 「週而復始」 까지 보는 나이
AGES = range(1, 62)


def _step(pillar: str, steps: int) -> str:
    return CYCLE[(CYCLE.index(pillar) + steps) % 60]


def _hour_rule(saju: SajuResult, gender: str, age: int) -> str:
    """원문 시주법을 글자로 — 1세가 시주의 다음(순행)·앞(역행)."""
    forward = (saju.year.heavenly_stem in YANG_STEMS) == (gender == "male")
    return _step(saju.hour.korean, age if forward else -age)


def _fixed_rule(gender: str, age: int) -> str:
    """원문 고정 시작을 글자로 — 남 병인 순행, 여 임신 역행."""
    return _step("병인", age - 1) if gender == "male" else _step("임신", -(age - 1))


@cache
def _hour_mismatches() -> list[tuple[tuple[int, ...], str, int, str, str]]:
    found = []
    for birth in SAMPLE_BIRTHS:
        for gender in ("male", "female"):
            saju = calculate_four_pillars(*birth, gender=gender)
            found += [
                (birth, gender, age, ours, expected)
                for age in AGES
                if (ours := get_small_luck(saju, age).korean) != (expected := _hour_rule(saju, gender, age))
            ]
    return found


def test_text_example_starts_from_the_hour_pillar_in_a_yang_year() -> None:
    # given
    saju = calculate_four_pillars(*TEXT_EXAMPLE, gender="male")
    assert (saju.year.korean, saju.hour.korean) == ("갑자", "갑자")

    # when
    first_two = [get_small_luck(saju, age).korean for age in (1, 2)]

    # then
    # 「如陽命陽年甲子時生 堕地即行乙丑 二嵗丙寅」
    assert first_two == ["을축", "병인"]


def test_text_example_runs_backward_for_a_woman_in_a_yang_year() -> None:
    # given
    saju = calculate_four_pillars(*TEXT_EXAMPLE, gender="female")

    # when
    first_two = [get_small_luck(saju, age).korean for age in (1, 2)]

    # then
    # 「隂命陽年逆行亦然」 — 갑자에서 거꾸로
    assert first_two == ["계해", "임술"]


@pytest.mark.parametrize(
    ("gender", "expected"),
    [("male", ["신묘", "경인", "기축", "무자", "정해"]), ("female", ["계사", "갑오", "을미", "병신", "정유"])],
)
def test_hand_worked_chart_in_a_yin_year(gender: Gender, expected: list[str]) -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender=gender)

    # when
    first_five = [get_small_luck(saju, age).korean for age in range(1, 6)]

    # then
    # 정묘(음년)·시주 임진 — 남자는 역행, 여자는 순행
    assert first_five == expected


def test_hour_method_matches_the_text_procedure_over_every_sample() -> None:
    # when
    mismatches = _hour_mismatches()

    # then
    assert mismatches == []


@pytest.mark.parametrize(
    ("gender", "expected"),
    [("male", ["병인", "정묘", "무진"]), ("female", ["임신", "신미", "경오"])],
)
def test_fixed_method_starts_at_byeongin_or_imsin(gender: Gender, expected: list[str]) -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender=gender)

    # when
    first_three = [get_small_luck(saju, age, method="fixed").korean for age in (1, 2, 3)]

    # then
    # 「男起丙寅順行 女起壬申逆行」
    assert first_three == expected


@pytest.mark.parametrize("gender", ["male", "female"])
@pytest.mark.parametrize("birth", [TEXT_EXAMPLE, (1987, 3, 8, 7, 40), (1990, 7, 1, 13, 0)], ids=str)
def test_fixed_method_does_not_depend_on_the_chart(birth: tuple[int, ...], gender: Gender) -> None:
    # given
    saju = calculate_four_pillars(*birth, gender=gender)

    # when
    pillars = [get_small_luck(saju, age, method="fixed").korean for age in AGES]

    # then
    # 「一定而不可易也」 — 원국과 상관없이 남녀로만 정해짐
    assert pillars == [_fixed_rule(gender, age) for age in AGES]


def test_cycle_returns_after_sixty_years() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="female")

    # when
    pair = (get_small_luck(saju, 1).korean, get_small_luck(saju, 61).korean)

    # then
    # 「一位一年週而復始」
    assert pair[0] == pair[1]


def test_small_luck_carries_age_ten_gods_and_method() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="female")

    # when
    luck = get_small_luck(saju, 1)

    # then
    # 일간 병 — 계(음수)는 정관, 사(정기 병)는 비견
    assert (luck.age, luck.korean, luck.ten_gods.stem, luck.ten_gods.branch, luck.method) == (
        1,
        "계사",
        "정관",
        "비견",
        "hour",
    )


def test_unknown_birth_time_has_no_hour_pillar_to_start_from() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, gender="male")

    # when & then
    with pytest.raises(InvalidInputError, match="fixed"):
        get_small_luck(saju, 1)


def test_unknown_birth_time_can_use_the_fixed_start() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, gender="female")

    # when
    luck = get_small_luck(saju, 2, method="fixed")

    # then
    assert luck.korean == "신미"


@pytest.mark.parametrize("birth", [(1987, 3, 8, 7, 40), (1987, 3, 8)], ids=["four-pillars", "three-pillars"])
def test_chart_without_gender_is_rejected(birth: tuple[int, ...]) -> None:
    # given
    saju = calculate_four_pillars(*birth)

    # when & then
    with pytest.raises(InvalidInputError, match="gender"):
        get_small_luck(saju, 1, method="fixed")


@pytest.mark.parametrize(
    ("kwargs", "error", "match"),
    [
        ({"age": 0}, InvalidInputError, "age"),
        ({"age": 121}, InvalidInputError, "age"),
        ({"age": 1.0}, TypeError, "age"),
        ({"age": True}, TypeError, "age"),
        ({"age": 1, "method": "daewoon"}, InvalidInputError, "method"),
        ({"age": 1, "method": None}, TypeError, "method"),
    ],
)
def test_invalid_arguments_are_rejected(kwargs: dict[str, object], error: type[Exception], match: str) -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="male")

    # when & then
    with pytest.raises(error, match=match):
        get_small_luck(saju, **kwargs)  # ty: ignore[invalid-argument-type] — 잘못된 값을 일부러 넘김


def test_age_out_of_range_explains_the_counting_age() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="male")

    # when & then
    with pytest.raises(InvalidInputError, match="세는나이"):
        get_small_luck(saju, 0)


def test_saju_must_be_a_result() -> None:
    # when & then
    with pytest.raises(TypeError, match="saju"):
        get_small_luck("정묘", 1)  # ty: ignore[invalid-argument-type] — 잘못된 타입을 일부러 넘김
