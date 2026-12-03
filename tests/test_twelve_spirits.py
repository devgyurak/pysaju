"""12신살 — 기대값은 문헌에서 손으로 옮긴 표, 문헌이 적은 거리, 손으로 따진 원국입니다.

표는 우리 ``pysaju.constants`` 의 삼합 번호 표를 쓰지 않고 한글 글자로 다시 적었습니다. 출처는 docs/four-pillars.md
의 "12신살" 절에 있는 대목입니다(위키문헌 전사본, 스캔본과 미대조).

- 겁살·망신 — 「삼명통회」 권3 论劫煞亡神(「申子辰以巳为劫煞 … 寅午戌以亥为劫煞 … 巳酉丑以寅为劫煞 … 亥卯未以申为劫煞」,
  「申子辰以亥为亡神 … 寅午戌以巳为亡神 … 巳酉丑以申为亡神 … 亥卯未以寅为亡神」), 「오행정기」 권24 论劫殺
- 재살 — 「삼명통회」 권3 论灾煞(겁살 앞, 장성을 충함), 「오행정기」 권28 十二宮驛馬例(「災殺在劫殺前一辰」)
- 천살 — 「오행정기」 권28(「天殺在劫殺前二辰」)
- 연살(함지·도화) — 「삼명통회」 권2 论咸池(「寅午戌卯、已酉丑午、申子辰酉、亥卯未子」)
- 장성·화개 — 「삼명통회」 권2 论将星华盖(삼합의 가운데 자리, 삼합 끝의 고지), 「오행정기」 권20 论華蓋
- 반안 — 「오행정기」 권28(「攀鞍在驛馬後一辰」) / 역마 — 「삼명통회」 권3 论驿马
- 육해 — 「오행정기」 권28 의 육액(「六厄者，在劫殺後二辰」), 「삼명통회」 권3 论六厄
- 지살·연살·월살 — 「격치총서」 제10책 「馬前神殺」(영인본 PDF 32쪽)의 순서와 신·자·진생의 작은 글씨 예
  (아래 ``BOOK_SEQUENCE``). 「오행정기」 의 地殺 은 겁살 앞 5진(우리 월살 자리)이라 고전 사이에서 갈립니다. 표에는
  겁살에서 지지 순서로 센 자리로 적습니다.
"""

from __future__ import annotations

import pytest

from pysaju import (
    EARTHLY_BRANCHES,
    TWELVE_SPIRITS,
    FourPillars,
    Pillar,
    TwelveSpirit,
    calculate_four_pillars,
    get_twelve_spirit,
    get_twelve_spirit_chart,
    get_twelve_stage,
)

# ---------------------------------------------------------------- 문헌에서 옮긴 표

#: 삼합 → 겁살·재살·천살·지살·연살·월살·망신·장성·반안·역마·육해·화개 자리의 지지
LITERATURE_SPIRIT_TABLE = {
    ("신", "자", "진"): ("사", "오", "미", "신", "유", "술", "해", "자", "축", "인", "묘", "진"),
    ("인", "오", "술"): ("해", "자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술"),
    ("사", "유", "축"): ("인", "묘", "진", "사", "오", "미", "신", "유", "술", "해", "자", "축"),
    ("해", "묘", "미"): ("신", "유", "술", "해", "자", "축", "인", "묘", "진", "사", "오", "미"),
}
#: 기준 지지 → 그 지지가 속한 삼합
TRIAD_OF = {branch: triad for triad in LITERATURE_SPIRIT_TABLE for branch in triad}
#: 삼합 오행의 양간 — 신자진 수 임, 해묘미 목 갑, 인오술 화 병, 사유축 금 경
YANG_STEM_OF = {("신", "자", "진"): "임", ("해", "묘", "미"): "갑", ("인", "오", "술"): "병", ("사", "유", "축"): "경"}
#: 열두 자리와 나란한 12운성 — "겁은 절지, 망신은 임관지, 함지는 목욕, 화개는 묘고"
STAGE_OF_SPIRIT = ("절", "태", "양", "장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘")


def _table_mismatches(base: str) -> list[tuple[str, str, str]]:
    row = LITERATURE_SPIRIT_TABLE[TRIAD_OF[base]]
    return [
        (branch, spirit, found)
        for spirit, branch in zip(TWELVE_SPIRITS, row, strict=True)
        if (found := get_twelve_spirit(branch, base_branch=base)) != spirit
    ]


@pytest.mark.parametrize("base", EARTHLY_BRANCHES)
def test_every_branch_gets_the_spirit_of_the_literature_table(base: str) -> None:
    # when
    mismatches = _table_mismatches(base)

    # then
    assert mismatches == []


def test_literature_table_rows_cover_all_twelve_branches_once() -> None:
    # when
    rows = [sorted(row) for row in LITERATURE_SPIRIT_TABLE.values()]

    # then
    assert rows == [sorted(EARTHLY_BRANCHES)] * 4


# ---------------------------------------------------------------- 문헌의 자리 — 삼합마다


@pytest.mark.parametrize(
    ("base", "branch"),
    [("자", "사"), ("오", "해"), ("유", "인"), ("묘", "신")],
)
def test_geopsal_sits_where_the_triad_element_is_cut_off(base: str, branch: str) -> None:
    # when & then
    assert get_twelve_spirit(branch, base_branch=base) == "겁살"


@pytest.mark.parametrize(
    ("base", "branch"),
    [("자", "해"), ("오", "사"), ("유", "신"), ("묘", "인")],
)
def test_mangsin_sits_at_the_rok_branch_of_the_triad(base: str, branch: str) -> None:
    # when & then
    assert get_twelve_spirit(branch, base_branch=base) == "망신"


@pytest.mark.parametrize(
    ("base", "branch"),
    [("자", "오"), ("오", "자"), ("유", "묘"), ("묘", "유")],
)
def test_jaesal_clashes_with_the_janseong_of_the_triad(base: str, branch: str) -> None:
    # when & then
    # 「삼명통회」 论灾煞: 申子辰将星在子，午却去冲子 …
    assert get_twelve_spirit(branch, base_branch=base) == "재살"


@pytest.mark.parametrize(
    ("base", "branch"),
    [("자", "묘"), ("오", "유"), ("유", "자"), ("묘", "오")],
)
def test_yukhae_sits_where_the_triad_element_dies(base: str, branch: str) -> None:
    # when & then
    # 「삼명통회」 论六厄: 申子辰水局，水死在卯；寅午戌火局，火死在酉；亥卯未木局，木死在午；巳酉丑金局，金死在子
    assert get_twelve_spirit(branch, base_branch=base) == "육해"


#: 「오행정기」 권28 十二宮驛馬例 가 겁살에서 센 거리(앞 = 지지 순서 방향)
LITERATURE_STEPS_FROM_GEOPSAL = [("재살", 1), ("천살", 2), ("망신", 6), ("장성", 7), ("육해", -2)]


@pytest.mark.parametrize(("spirit", "steps"), LITERATURE_STEPS_FROM_GEOPSAL)
@pytest.mark.parametrize("base", EARTHLY_BRANCHES)
def test_spirits_sit_the_literature_distance_from_geopsal(base: str, spirit: str, steps: int) -> None:
    # given
    geopsal = LITERATURE_SPIRIT_TABLE[TRIAD_OF[base]][0]

    # when
    branch = EARTHLY_BRANCHES[(EARTHLY_BRANCHES.index(geopsal) + steps) % 12]

    # then
    assert get_twelve_spirit(branch, base_branch=base) == spirit


@pytest.mark.parametrize(("spirit", "steps"), [("반안", -1), ("장성", -2), ("육해", 1)])
@pytest.mark.parametrize("base", EARTHLY_BRANCHES)
def test_spirits_sit_the_literature_distance_from_yeokma(base: str, spirit: str, steps: int) -> None:
    # given
    # 「오행정기」: 攀鞍在驛馬後一辰, 將星者在馬後二辰 / 「삼명통회」 论六厄: 常居马前一辰
    yeokma = LITERATURE_SPIRIT_TABLE[TRIAD_OF[base]][9]

    # when
    branch = EARTHLY_BRANCHES[(EARTHLY_BRANCHES.index(yeokma) + steps) % 12]

    # then
    assert get_twelve_spirit(branch, base_branch=base) == spirit


# ---------------------------------------------------------------- 「격치총서」 「馬前神殺」 의 신·자·진생 예

#: 「격치총서」 제10책 32쪽 오른쪽 면의 순서 — 「驛馬 六害 華蓋 劫殺 災殺 天殺 地殺 年殺 月殺 亡神 將星 扳鞍」.
#: 작은 글씨의 「如申子辰生人，馬在寅，卽起驛馬，(每)宮順行」 에 따라 인에서 역마를 시작해 궁(지지)마다 한 칸씩
#: 순행합니다.
BOOK_SEQUENCE = ("역마", "육해", "화개", "겁살", "재살", "천살", "지살", "연살", "월살", "망신", "장성", "반안")
BOOK_START = "인"  # 「馬在寅」
BOOK_BASES = ("신", "자", "진")  # 「申子辰生人」


def book_example() -> dict[str, str]:
    """원문 예를 글자 그대로 따라 센 지지 → 신살."""
    start = EARTHLY_BRANCHES.index(BOOK_START)
    return {EARTHLY_BRANCHES[(start + i) % 12]: name for i, name in enumerate(BOOK_SEQUENCE)}


@pytest.mark.parametrize("base", BOOK_BASES)
def test_the_book_example_gives_all_twelve_places_for_shin_ja_jin_births(base: str) -> None:
    # when
    ours = {branch: get_twelve_spirit(branch, base_branch=base) for branch in EARTHLY_BRANCHES}

    # then
    assert ours == book_example()


@pytest.mark.parametrize(("spirit", "branch"), [("지살", "신"), ("연살", "유"), ("월살", "술")])
@pytest.mark.parametrize("base", BOOK_BASES)
def test_the_three_places_the_book_example_gives_independently(spirit: str, branch: str, base: str) -> None:
    # when
    placed = get_twelve_spirit(branch, base_branch=base)

    # then
    # 인(역마)에서 순행해 일곱째 신·여덟째 유·아홉째 술 — 「地殺·年殺·月殺」 의 차례
    assert placed == spirit


@pytest.mark.parametrize(
    ("base", "year"),
    [("신", Pillar("경", "신")), ("자", Pillar("경", "자")), ("진", Pillar("경", "진"))],
    ids=BOOK_BASES,
)
def test_the_year_branch_chart_of_a_shin_ja_jin_year_matches_the_book_example(base: str, year: Pillar) -> None:
    # given
    # 연지가 신·자·진인 사주 — 연지 기준(기본)에서 네 지지의 신살이 원문 예와 같다.
    # 일지 기준은 이 예가 뒷받침하지 않는다
    chart = get_twelve_spirit_chart(FourPillars(year, Pillar("임", "오"), Pillar("갑", "술"), Pillar("을", "해")))

    # when
    placed = (chart.year, chart.month, chart.day, chart.hour)

    # then
    example = book_example()
    assert placed == (example[base], example["오"], example["술"], example["해"])


def test_the_five_phases_collection_places_ji_sal_five_steps_before_geopsal_unlike_the_book_example() -> None:
    # given
    # 「오행정기」 권28 의 「地殺在劫殺前五辰」: 신자진생의 겁살은 사이고 앞(지지 순서) 다섯 칸은 술.
    # 「격치총서」 예에서 술은 월살이고 지살은 신이므로 두 문헌이 이 이름의 자리를 다르게 적는다 —
    # 우리는 「격치총서」 쪽이다
    five_before = "술"

    # when
    ours_there = get_twelve_spirit(five_before, base_branch="자")

    # then
    assert (ours_there, book_example()[five_before]) == ("월살", "월살")


# ---------------------------------------------------------------- 삼합 신살 넷(#8 의 표)

SAMHAP_FOUR = {
    # 역마 — 신자진→인, 인오술→신, 사유축→해, 해묘미→사
    "역마": {"자": "인", "오": "신", "유": "해", "묘": "사"},
    # 연살(도화·함지) — 인오술→묘, 사유축→오, 신자진→유, 해묘미→자
    "연살": {"오": "묘", "유": "오", "자": "유", "묘": "자"},
    # 화개 — 인오술→술, 사유축→축, 신자진→진, 해묘미→미
    "화개": {"오": "술", "유": "축", "자": "진", "묘": "미"},
    # 장성 — 인오술→오, 사유축→유, 신자진→자, 해묘미→묘
    "장성": {"오": "오", "유": "유", "자": "자", "묘": "묘"},
}


@pytest.mark.parametrize(
    ("spirit", "base", "branch"),
    [(spirit, base, branch) for spirit, row in SAMHAP_FOUR.items() for base, branch in row.items()],
)
def test_samhap_spirits_sit_on_the_known_branches(spirit: str, base: str, branch: str) -> None:
    # when & then
    assert get_twelve_spirit(branch, base_branch=base) == spirit


# ---------------------------------------------------------------- 산술의 성질


@pytest.mark.parametrize("base", EARTHLY_BRANCHES)
def test_spirits_run_parallel_to_the_twelve_stages_of_the_triad_yang_stem(base: str) -> None:
    # given
    yang = YANG_STEM_OF[TRIAD_OF[base]]

    # when
    mismatches = [
        (branch, spirit, stage)
        for branch in EARTHLY_BRANCHES
        if STAGE_OF_SPIRIT[TWELVE_SPIRITS.index(spirit := get_twelve_spirit(branch, base_branch=base))]
        != (stage := get_twelve_stage(yang, branch))
    ]

    # then
    assert mismatches == []


def test_bases_in_the_same_triad_give_the_same_spirits() -> None:
    # when
    differing = [
        (base, other, branch)
        for triad in LITERATURE_SPIRIT_TABLE
        for base in triad
        for other in triad
        for branch in EARTHLY_BRANCHES
        if get_twelve_spirit(branch, base_branch=base) != get_twelve_spirit(branch, base_branch=other)
    ]

    # then
    assert differing == []


def test_the_base_branch_itself_is_always_jisal_jangseong_or_hwagae() -> None:
    # when
    own = {base: get_twelve_spirit(base, base_branch=base) for base in EARTHLY_BRANCHES}

    # then
    # 생지는 지살, 왕지는 장성, 고지는 화개
    assert own == {
        "신": "지살", "자": "장성", "진": "화개", "해": "지살", "묘": "장성", "미": "화개",
        "인": "지살", "오": "장성", "술": "화개", "사": "지살", "유": "장성", "축": "화개",
    }  # fmt: skip


@pytest.mark.parametrize("base", EARTHLY_BRANCHES)
def test_each_base_names_every_spirit_exactly_once(base: str) -> None:
    # when
    spirits = sorted(get_twelve_spirit(branch, base_branch=base) for branch in EARTHLY_BRANCHES)

    # then
    assert spirits == sorted(TWELVE_SPIRITS)


# ---------------------------------------------------------------- 사주의 차트

#: 1987-03-08 07:40 은 정묘·계묘·병진·임진(test_saju.py 의 원국)


def test_saju_result_carries_the_twelve_spirits_seen_from_the_year_branch() -> None:
    # when
    # 연지 묘 → 해묘미: 묘는 가운데 자리라 장성, 진은 그다음 반안
    spirits = calculate_four_pillars(1987, 3, 8, 7, 40).twelve_spirits

    # then
    assert (spirits.year, spirits.month, spirits.day, spirits.hour) == ("장성", "장성", "반안", "반안")


def test_day_base_reads_the_chart_from_the_day_branch() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when
    # 일지 진 → 신자진: 겁살 사에서 세면 묘는 열한째 육해, 진은 열두째 화개
    chart = get_twelve_spirit_chart(saju, base="day")

    # then
    assert (chart.year, chart.month, chart.day, chart.hour) == ("육해", "육해", "화개", "화개")


def test_twelve_spirit_chart_of_a_saju_equals_its_field() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when & then
    assert get_twelve_spirit_chart(saju) == get_twelve_spirit_chart(saju, base="year") == saju.twelve_spirits


def test_chart_keeps_each_pillar_in_its_place() -> None:
    # given
    # 연지 오(인오술): 자 재살, 신 역마, 해 겁살
    four = FourPillars(Pillar("갑", "오"), Pillar("병", "자"), Pillar("경", "신"), Pillar("정", "해"))

    # when
    chart = get_twelve_spirit_chart(four)

    # then
    assert (chart.year, chart.month, chart.day, chart.hour) == ("장성", "재살", "역마", "겁살")


@pytest.mark.parametrize(
    ("spirit", "expected"),
    [("장성", ("year", "month")), ("반안", ("day", "hour")), ("역마", ())],
)
def test_positions_lists_the_pillars_holding_the_spirit_in_order(
    spirit: TwelveSpirit, expected: tuple[str, ...]
) -> None:
    # given
    chart = calculate_four_pillars(1987, 3, 8, 7, 40).twelve_spirits

    # when & then
    assert chart.positions(spirit) == expected
