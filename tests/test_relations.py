"""합·충·형·파·해 — 기대값은 문헌에서 손으로 옮긴 표, 간지 산술, 손으로 따진 사례입니다.

표는 우리 ``pysaju.constants`` 의 번호 표를 쓰지 않고 한글 글자로 다시 적었습니다. 출처는 docs/four-pillars.md
의 "합·충·형·파·해" 절에 있는 대목입니다.

- 천간합과 합화 오행 — 「삼명통회」 권2 论十干化气(「丁壬化木 … 戊癸化火 … 乙庚化金 … 甲己化土 … 丙辛化水」)
- 천간충 — 「오행대의」 권2 论衝破 의 「甲庚衝破。乙辛衝破。丙壬衝破。丁癸衝破」(무·기가 낀 것은 넣지 않는 관례)
- 육합 짝 — 「오행대의」 권2 论合(합화 오행은 근거 미확인인 통설, 오미는 오행 없음)
- 삼합 — 「삼명통회」 권2 论支元三合·论地支, 「연해자평」 / 방합 — 「연해자평」 碧渊赋
- 충 — 「오행대의」 권2 论衝破 / 형 — 「오행대의」 권2 论刑
- 파 — 「육임대전」 권6 冲破課 / 해 — 「삼명통회」 권2 论六害
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from itertools import product

import pytest

from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    RELATION_KINDS,
    FourPillars,
    InvalidInputError,
    Pillar,
    Relation,
    calculate_four_pillars,
    find_relations,
)

# ---------------------------------------------------------------- 문헌에서 옮긴 표

#: 천간합 → 합화 오행
LITERATURE_STEM_COMBINATIONS = {
    ("갑", "기"): "토",
    ("을", "경"): "금",
    ("병", "신"): "수",
    ("정", "임"): "목",
    ("무", "계"): "화",
}
LITERATURE_STEM_CLASHES = [("갑", "경"), ("을", "신"), ("병", "임"), ("정", "계")]
#: 육합 → 합화 오행(오미는 ``None``)
LITERATURE_SIX_COMBINATIONS = {
    ("자", "축"): "토",
    ("인", "해"): "목",
    ("묘", "술"): "화",
    ("진", "유"): "금",
    ("사", "신"): "수",
    ("오", "미"): None,
}
#: 삼합 (생지, 왕지, 묘지) → 오행
LITERATURE_THREE_COMBINATIONS = {
    ("신", "자", "진"): "수",
    ("해", "묘", "미"): "목",
    ("인", "오", "술"): "화",
    ("사", "유", "축"): "금",
}
LITERATURE_DIRECTIONAL = {
    ("인", "묘", "진"): "목",
    ("사", "오", "미"): "화",
    ("신", "유", "술"): "금",
    ("해", "자", "축"): "수",
}
LITERATURE_CLASHES = [("자", "오"), ("축", "미"), ("인", "신"), ("묘", "유"), ("진", "술"), ("사", "해")]
#: 「子刑在卯。卯刑在子。丑刑在戌。戌刑在未。未刑在丑。寅刑在巳。巳刑在申。申刑在寅。辰午酉亥各自刑」
LITERATURE_PUNISHMENTS = [
    ("자", "묘"), ("묘", "자"), ("축", "술"), ("술", "미"), ("미", "축"), ("인", "사"), ("사", "신"), ("신", "인"),
    ("진", "진"), ("오", "오"), ("유", "유"), ("해", "해"),
]  # fmt: skip
#: 「午破卯酉破子 … 辰破丑 … 戍破未 … 亥破寅申破已」
LITERATURE_BREAKS = [("오", "묘"), ("유", "자"), ("진", "축"), ("술", "미"), ("해", "인"), ("신", "사")]
LITERATURE_HARMS = [("자", "미"), ("축", "오"), ("인", "사"), ("묘", "진"), ("신", "해"), ("유", "술")]

#: 천간 관계를 따질 때 일·시 자리만 채우는 기둥 — 대조는 연·월 두 자리 사이의 관계만 봅니다.
FILLER = Pillar("갑", "자")


def branch_filler(a: str, b: str) -> Pillar:
    """``a``·``b`` 와 삼합을 이루지 않는 지지의 기둥.

    삼합은 지지 번호를 4로 나눈 나머지가 같은 셋이라(신자진 0, 사유축 1, 인오술 2, 해묘미 3), 나머지가 다른 지지를
    고르면 채운 자리가 연·월의 두 글자를 삼합으로 묶어 반합을 가리지 않습니다.
    """
    groups = {EARTHLY_BRANCHES.index(a) % 4, EARTHLY_BRANCHES.index(b) % 4}
    return Pillar("갑", EARTHLY_BRANCHES[next(i for i in range(12) if i % 4 not in groups)])


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """타입 힌트를 벗겨, 잘못된 타입을 일부러 넘기는 검증 테스트가 타입 검사에 걸리지 않게 합니다."""
    return fn


def _pillar(stem: str, branch: str) -> Pillar:
    """한글 천간·지지 글자 → 기둥(글자는 공개 상수에서 다시 골라 ``Literal`` 타입으로 맞춥니다)."""
    return Pillar(HEAVENLY_STEMS[HEAVENLY_STEMS.index(stem)], EARTHLY_BRANCHES[EARTHLY_BRANCHES.index(branch)])


def _four(*ganzhi: str) -> FourPillars:
    """``"정묘"`` 같은 두 글자 넷 → 네 기둥."""
    return FourPillars(*(_pillar(g[0], g[1]) for g in ganzhi))


def _positions(relation: Relation) -> tuple[str, ...]:
    return tuple(position for position, _ in relation.members)


def _relations(four: FourPillars, **options: object) -> tuple[Relation, ...]:
    """관법 값을 ``str`` 변수로 넘기는 테스트용 — ``find_relations`` 를 그대로 부릅니다."""
    found = _loose(find_relations)(four, **options)
    assert isinstance(found, tuple)
    return found


def _between_year_and_month(four: FourPillars, half_combination: str) -> set[tuple[str, str | None]]:
    return {
        (r.kind, r.result)
        for r in _relations(four, half_combination=half_combination)
        if _positions(r) == ("year", "month")
    }


def stem_pair(a: str, b: str) -> set[tuple[str, str | None]]:
    """연간 ``a`` 와 월간 ``b`` 사이의 (종류, 오행)."""
    return _between_year_and_month(FourPillars(_pillar(a, "자"), _pillar(b, "자"), FILLER, FILLER), "cardinal")


def branch_pair(a: str, b: str, half_combination: str = "cardinal") -> set[tuple[str, str | None]]:
    """연지 ``a`` 와 월지 ``b`` 사이의 (종류, 오행)."""
    filler = branch_filler(a, b)
    return _between_year_and_month(FourPillars(_pillar("갑", a), _pillar("갑", b), filler, filler), half_combination)


def pairs_of(kind: str, pair_relations: dict[tuple[str, str], set[tuple[str, str | None]]]) -> set[frozenset[str]]:
    return {frozenset(pair) for pair, found in pair_relations.items() if any(k == kind for k, _ in found)}


STEM_PAIRS = {(a, b): stem_pair(a, b) for a, b in product(HEAVENLY_STEMS, repeat=2)}
BRANCH_PAIRS = {(a, b): branch_pair(a, b) for a, b in product(EARTHLY_BRANCHES, repeat=2)}

#: 출력 순서를 따질 때의 위치 순서 — 연·월·일·시, 이어서 ``extra`` 를 넣은 순서
POSITION_ORDER = ["year", "month", "day", "hour", "luck", "year_luck"]


def order_key(relation: Relation) -> tuple[int, list[int]]:
    return RELATION_KINDS.index(relation.kind), [POSITION_ORDER.index(p) for p in _positions(relation)]


# ---------------------------------------------------------------- 두 글자 관계: 문헌 표와 대조


@pytest.mark.parametrize(
    ("kind", "literature"),
    [
        ("천간합", list(LITERATURE_STEM_COMBINATIONS)),
        ("천간충", LITERATURE_STEM_CLASHES),
    ],
)
def test_stem_relations_are_exactly_the_literature_pairs(kind: str, literature: list[tuple[str, str]]) -> None:
    # when
    found = pairs_of(kind, STEM_PAIRS)

    # then
    assert found == {frozenset(pair) for pair in literature}


@pytest.mark.parametrize(
    ("kind", "literature"),
    [
        ("육합", list(LITERATURE_SIX_COMBINATIONS)),
        ("충", LITERATURE_CLASHES),
        ("형", LITERATURE_PUNISHMENTS),
        ("파", LITERATURE_BREAKS),
        ("해", LITERATURE_HARMS),
    ],
)
def test_branch_pair_relations_are_exactly_the_literature_pairs(kind: str, literature: list[tuple[str, str]]) -> None:
    # when
    found = pairs_of(kind, BRANCH_PAIRS)

    # then
    assert found == {frozenset(pair) for pair in literature}


@pytest.mark.parametrize(("pair", "element"), list(LITERATURE_STEM_COMBINATIONS.items()))
def test_stem_combination_result_is_the_transformed_element(pair: tuple[str, str], element: str) -> None:
    # when & then
    assert ("천간합", element) in stem_pair(*pair) & stem_pair(*reversed(pair))


@pytest.mark.parametrize(("pair", "element"), list(LITERATURE_SIX_COMBINATIONS.items()))
def test_six_combination_result_is_the_nominal_element(pair: tuple[str, str], element: str | None) -> None:
    # when & then
    assert ("육합", element) in branch_pair(*pair) & branch_pair(*reversed(pair))


def test_clashes_punishments_breaks_and_harms_carry_no_element() -> None:
    # when
    results = {
        result
        for found in (*STEM_PAIRS.values(), *BRANCH_PAIRS.values())
        for kind, result in found
        if kind in ("천간충", "충", "형", "파", "해")
    }

    # then
    assert results == {None}


# ---------------------------------------------------------------- 두 글자 관계: 간지 산술


def test_stem_combinations_are_five_stems_apart() -> None:
    # when
    gaps = {
        (HEAVENLY_STEMS.index(a) - HEAVENLY_STEMS.index(b)) % 10
        for (a, b), found in STEM_PAIRS.items()
        if any(k == "천간합" for k, _ in found)
    }

    # then
    assert gaps == {5}


def test_stem_clashes_are_six_stems_apart_and_leave_out_earth() -> None:
    # when
    clashing = [(a, b) for (a, b), found in STEM_PAIRS.items() if any(k == "천간충" for k, _ in found)]

    # then
    assert {(HEAVENLY_STEMS.index(a) - HEAVENLY_STEMS.index(b)) % 10 for a, b in clashing} == {4, 6}
    assert {a for pair in clashing for a in pair} == set(HEAVENLY_STEMS) - {"무", "기"}


def test_branch_clashes_are_six_branches_apart() -> None:
    # when
    gaps = {
        (EARTHLY_BRANCHES.index(a) - EARTHLY_BRANCHES.index(b)) % 12
        for (a, b), found in BRANCH_PAIRS.items()
        if any(k == "충" for k, _ in found)
    }

    # then
    assert gaps == {6}


def test_six_combination_indices_sum_to_one_modulo_twelve() -> None:
    # when
    sums = {
        (EARTHLY_BRANCHES.index(a) + EARTHLY_BRANCHES.index(b)) % 12
        for (a, b), found in BRANCH_PAIRS.items()
        if any(k == "육합" for k, _ in found)
    }

    # then
    assert sums == {1}


def test_every_branch_has_exactly_one_clash_and_one_six_combination_partner() -> None:
    # when
    clash_partners = [
        sum(any(k == "충" for k, _ in BRANCH_PAIRS[a, b]) for b in EARTHLY_BRANCHES) for a in EARTHLY_BRANCHES
    ]
    union_partners = [
        sum(any(k == "육합" for k, _ in BRANCH_PAIRS[a, b]) for b in EARTHLY_BRANCHES) for a in EARTHLY_BRANCHES
    ]

    # then
    assert clash_partners == [1] * 12
    assert union_partners == [1] * 12


# ---------------------------------------------------------------- 한 쌍의 여러 관계


@pytest.mark.parametrize(
    ("pair", "expected"),
    [
        (("인", "해"), {("육합", "목"), ("파", None)}),
        (("사", "신"), {("육합", "수"), ("형", None), ("파", None)}),
        (("인", "사"), {("형", None), ("해", None)}),
        (("술", "미"), {("형", None), ("파", None)}),
        (("자", "유"), {("파", None)}),
        (("자", "자"), set()),
        (("진", "진"), {("형", None)}),
    ],
)
def test_a_pair_with_several_relations_yields_each_one(pair: tuple[str, str], expected: set[tuple[str, None]]) -> None:
    # when & then
    assert branch_pair(*pair, half_combination="off") == expected


# ---------------------------------------------------------------- 세 글자 관계


@pytest.mark.parametrize(("group", "element"), list(LITERATURE_THREE_COMBINATIONS.items()))
def test_three_combination_needs_all_three_branches(group: tuple[str, str, str], element: str) -> None:
    # given
    birth, peak, grave = group
    four = _four("갑" + birth, "갑" + peak, "갑" + grave, "갑" + peak)

    # when
    found = [(r.kind, _positions(r), r.result) for r in find_relations(four) if r.kind == "삼합"]

    # then
    assert found == [("삼합", ("year", "month", "day"), element), ("삼합", ("year", "day", "hour"), element)]


@pytest.mark.parametrize(("group", "element"), list(LITERATURE_THREE_COMBINATIONS.items()))
def test_three_combination_branches_are_four_apart(group: tuple[str, str, str], element: str) -> None:
    # when
    indices = [EARTHLY_BRANCHES.index(b) for b in group]

    # then
    assert [(indices[1] - indices[0]) % 12, (indices[2] - indices[1]) % 12] == [4, 4]
    assert element in ("목", "화", "금", "수")


@pytest.mark.parametrize(("group", "element"), list(LITERATURE_DIRECTIONAL.items()))
def test_directional_combination_needs_all_three_branches(group: tuple[str, str, str], element: str) -> None:
    # given
    first, second, third = group
    whole = _four("갑" + first, "갑" + second, "갑" + third, "갑" + first)
    two = _four("갑" + first, "갑" + second, "갑" + first, "갑" + second)

    # when
    found = [(_positions(r), r.result) for r in find_relations(whole) if r.kind == "방합"]
    missing = [r for r in find_relations(two) if r.kind == "방합"]

    # then
    assert found == [(("year", "month", "day"), element), (("month", "day", "hour"), element)]
    assert missing == []


@pytest.mark.parametrize("group", list(LITERATURE_DIRECTIONAL))
def test_directional_combination_is_three_consecutive_branches_of_one_season(group: tuple[str, str, str]) -> None:
    # when
    indices = [EARTHLY_BRANCHES.index(b) for b in group]

    # then
    assert [(i - indices[0]) % 12 for i in indices] == [0, 1, 2]
    assert indices[0] % 3 == 2


# ---------------------------------------------------------------- 반합


@pytest.mark.parametrize(
    ("pair", "cardinal", "any_"),
    [
        (("신", "자"), {("반합", "수")}, {("반합", "수")}),
        (("자", "진"), {("반합", "수")}, {("반합", "수")}),
        (("신", "진"), set(), {("반합", "수")}),
        (("해", "미"), set(), {("반합", "목")}),
        (("오", "술"), {("반합", "화")}, {("반합", "화")}),
        (("사", "축"), set(), {("반합", "금")}),
        (("유", "축"), {("반합", "금")}, {("반합", "금")}),
    ],
)
def test_half_combination_rule_decides_which_two_branches_count(
    pair: tuple[str, str],
    cardinal: set[tuple[str, str]],
    any_: set[tuple[str, str]],
) -> None:
    # when
    by_rule = {
        rule: {found for found in branch_pair(*pair, half_combination=rule) if found[0] == "반합"}
        for rule in ("cardinal", "any", "off")
    }

    # then
    assert by_rule == {"cardinal": cardinal, "any": any_, "off": set()}


@pytest.mark.parametrize("rule", ["cardinal", "any"])
def test_half_combination_inside_a_three_combination_is_not_repeated(rule: str) -> None:
    # given
    four = _four("경신", "병자", "갑진", "병오")
    extra = {"x": Pillar("갑", "술")}

    # when
    found = [
        (r.kind, r.members, r.result)
        for r in _relations(four, extra=extra, half_combination=rule)
        if r.kind in ("삼합", "반합")
    ]

    # then
    assert found == [
        ("삼합", (("year", "신"), ("month", "자"), ("day", "진")), "수"),
        ("반합", (("hour", "오"), ("x", "술")), "화"),
    ]


def test_half_combination_off_keeps_the_three_combination() -> None:
    # given
    four = _four("경신", "병자", "갑진", "병오")

    # when
    kinds = [r.kind for r in find_relations(four, extra={"x": Pillar("갑", "술")}, half_combination="off")]

    # then
    assert ("삼합" in kinds, "반합" in kinds) == (True, False)


# ---------------------------------------------------------------- 형


@pytest.mark.parametrize("group", [("인", "사", "신"), ("축", "술", "미")])
def test_three_branch_punishment_keeps_the_pairs_by_default(group: tuple[str, str, str]) -> None:
    # given
    four = _four("갑" + group[0], "갑" + group[1], "갑" + group[2], "갑자")

    # when
    found = [_positions(r) for r in find_relations(four) if r.kind == "형"]

    # then
    assert found == [("year", "month"), ("year", "month", "day"), ("year", "day"), ("month", "day")]


@pytest.mark.parametrize("group", [("인", "사", "신"), ("축", "술", "미")])
def test_triple_punishment_rule_drops_the_pairs(group: tuple[str, str, str]) -> None:
    # given
    whole = _four("갑" + group[0], "갑" + group[1], "갑" + group[2], "갑자")
    two = _four("갑" + group[0], "갑" + group[1], "갑자", "갑자")

    # when
    found = [_positions(r) for r in find_relations(whole, punishment="triple") if r.kind == "형"]
    missing = [r for r in find_relations(two, punishment="triple") if r.kind == "형"]

    # then
    assert found == [("year", "month", "day")]
    assert missing == []


@pytest.mark.parametrize(("pair", "positions"), [(("자", "묘"), ("year", "month")), (("오", "오"), ("year", "month"))])
def test_mutual_and_self_punishment_ignore_the_triple_rule(pair: tuple[str, str], positions: tuple[str, str]) -> None:
    # given
    four = _four("갑" + pair[0], "갑" + pair[1], "갑인", "갑인")

    # when
    found = [_positions(r) for r in find_relations(four, punishment="triple") if r.kind == "형"]

    # then
    assert found == [positions]


def test_self_punishment_needs_the_same_branch_twice() -> None:
    # given
    four = _four("갑진", "을오", "병유", "정해")

    # when
    found = [r for r in find_relations(four) if r.kind == "형"]

    # then
    assert found == []


# ---------------------------------------------------------------- 손으로 따진 사주


#: 1987-03-08 07:40 — 정묘·계묘·병진·임진. 천간은 정(연)·계(월)·병(일)·임(시), 지지는 묘·묘·진·진.
#: 정임 합(목), 정계·병임 충, 진진 자형, 묘진 해 넷. 묘묘는 관계가 없고, 묘·진은 인묘진 방합의 두 글자뿐이라
#: 방합이 아닙니다.
EXPECTED_1987 = (
    Relation("천간합", (("year", "정"), ("hour", "임")), "목"),
    Relation("천간충", (("year", "정"), ("month", "계")), None),
    Relation("천간충", (("day", "병"), ("hour", "임")), None),
    Relation("형", (("day", "진"), ("hour", "진")), None),
    Relation("해", (("year", "묘"), ("day", "진")), None),
    Relation("해", (("year", "묘"), ("hour", "진")), None),
    Relation("해", (("month", "묘"), ("day", "진")), None),
    Relation("해", (("month", "묘"), ("hour", "진")), None),
)


def test_relations_of_a_hand_checked_chart() -> None:
    # when
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # then
    assert saju.relations == EXPECTED_1987


def test_saju_relations_match_find_relations_with_defaults() -> None:
    # given
    saju = calculate_four_pillars(2000, 1, 1, 0, 0)

    # when
    found = find_relations(saju)

    # then
    assert found == saju.relations


def test_extra_pillars_join_the_chart_and_each_other() -> None:
    # given
    # 대운 기해, 세운 병오: 해는 원국의 묘 둘과 반합(목), 병은 시간 임과 충, 오는 묘 둘과 파.
    # 기해와 병오 사이(기·병, 해·오)에는 관계가 없습니다.
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)
    extra = {"luck": Pillar("기", "해"), "year_luck": Pillar("병", "오")}

    # when
    found = find_relations(saju, extra=extra)

    # then
    assert found == (
        Relation("천간합", (("year", "정"), ("hour", "임")), "목"),
        Relation("천간충", (("year", "정"), ("month", "계")), None),
        Relation("천간충", (("day", "병"), ("hour", "임")), None),
        Relation("천간충", (("hour", "임"), ("year_luck", "병")), None),
        Relation("반합", (("year", "묘"), ("luck", "해")), "목"),
        Relation("반합", (("month", "묘"), ("luck", "해")), "목"),
        Relation("형", (("day", "진"), ("hour", "진")), None),
        Relation("파", (("year", "묘"), ("year_luck", "오")), None),
        Relation("파", (("month", "묘"), ("year_luck", "오")), None),
        *EXPECTED_1987[4:],
    )


def test_relations_between_extra_pillars_are_found() -> None:
    # given
    extra = {"a": Pillar("갑", "자"), "b": Pillar("경", "오")}

    # when
    found = [
        r for r in find_relations(_four("무진", "무진", "무진", "무진"), extra=extra) if _positions(r) == ("a", "b")
    ]

    # then
    assert found == [
        Relation("천간충", (("a", "갑"), ("b", "경")), None),
        Relation("충", (("a", "자"), ("b", "오")), None),
    ]


def test_output_follows_kind_order_then_pillar_order() -> None:
    # given
    extra = {"luck": Pillar("기", "해"), "year_luck": Pillar("병", "오")}

    # when
    keys = [order_key(r) for r in find_relations(calculate_four_pillars(1987, 3, 8, 7, 40), extra=extra)]

    # then
    assert keys == sorted(keys)


def test_relation_kinds_are_the_ten_kinds_in_order() -> None:
    # when & then
    assert RELATION_KINDS == ("천간합", "천간충", "육합", "삼합", "반합", "방합", "충", "형", "파", "해")


def test_relation_is_frozen() -> None:
    # given
    relation = EXPECTED_1987[0]

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(relation, "kind", "충")  # noqa: B010  # 불변인지 보려고 일부러 대입합니다


# ---------------------------------------------------------------- 입력 검증


@pytest.mark.parametrize("pillars", [None, "정묘 계묘 병진 임진", (Pillar("갑", "자"),) * 4])
def test_rejects_non_four_pillars(pillars: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="pillars"):
        _loose(find_relations)(pillars)


@pytest.mark.parametrize(
    "extra",
    [
        [("luck", Pillar("갑", "자"))],
        "luck",
        {1: Pillar("갑", "자")},
        {"luck": "갑자"},
        {"luck": None},
    ],
)
def test_rejects_extra_of_the_wrong_type(extra: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="extra"):
        _loose(find_relations)(_four("갑자", "갑자", "갑자", "갑자"), extra=extra)


@pytest.mark.parametrize("key", ["", "year", "month", "day", "hour"])
def test_rejects_empty_or_reserved_extra_keys(key: str) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match="extra"):
        find_relations(_four("갑자", "갑자", "갑자", "갑자"), extra={key: Pillar("갑", "자")})


@pytest.mark.parametrize(
    "options",
    [
        {"half_combination": "all"},
        {"half_combination": "Cardinal"},
        {"punishment": "pairs"},
    ],
)
def test_rejects_unknown_option_strings(options: dict[str, object]) -> None:
    # when & then
    with pytest.raises(InvalidInputError, match=next(iter(options))):
        _loose(find_relations)(_four("갑자", "갑자", "갑자", "갑자"), **options)


@pytest.mark.parametrize(
    "options", [{"half_combination": None}, {"half_combination": 1}, {"punishment": True}], ids=repr
)
def test_rejects_non_string_options_with_type_error(options: dict[str, object]) -> None:
    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(find_relations)(_four("갑자", "갑자", "갑자", "갑자"), **options)


def test_empty_extra_is_the_same_as_none() -> None:
    # given
    four = _four("정묘", "계묘", "병진", "임진")

    # when & then
    assert find_relations(four, extra={}) == find_relations(four)
