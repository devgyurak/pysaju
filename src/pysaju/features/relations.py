"""합·충·형·파·해.

기둥 사이에 놓인 천간합·천간충·육합·삼합·반합·방합·충·형·파·해를 찾습니다. **관계가 있는지만** 내고, 해석·길흉과
합화가 실제로 이뤄지는지(월령·투간 등)는 판정하지 않습니다. 관계표는 :mod:`pysaju.constants` 에 있고, 근거 문헌은
docs/four-pillars.md 의 "합·충·형·파·해" 절에 있습니다.

규칙은 다음과 같습니다.

- 기둥 사이 거리를 따지지 않고 위치 조합(두 개·세 개)을 전부 훑습니다.
- 한 쌍이 여러 관계면 각각 따로 냅니다(인해 = 육합·파, 사신 = 육합·형·파).
- 반합은 기본이 왕지가 낀 두 글자이고, 세 글자 삼합이 나온 위치 안의 반합은 내지 않습니다.
- 인사신·축술미는 두 글자도 형이고, 세 글자가 모이면 세 글자 형을 하나 더 냅니다(두 글자 형은 그대로 둠).
- 방합은 세 글자가 다 있을 때만입니다.
"""

from __future__ import annotations

from collections.abc import Mapping
from itertools import combinations
from typing import Final

from pysaju._validation import require_half_combination, require_labeled_items, require_punishment_rule
from pysaju.constants import (
    BRANCH_BREAKS,
    BRANCH_CLASHES,
    BRANCH_HARMS,
    DIRECTIONAL_COMBINATIONS,
    EARTHLY_BRANCHES,
    FIVE_ELEMENTS,
    HEAVENLY_STEMS,
    MUTUAL_PUNISHMENT,
    PUNISHMENT_TRIPLES,
    SELF_PUNISHMENT_BRANCHES,
    SIX_COMBINATIONS,
    STEM_CLASHES,
    STEM_COMBINATIONS,
    THREE_COMBINATIONS,
)
from pysaju.models import FourPillars, Pillar, Relation, ThreePillars, labeled_pillars, require_pillar, require_pillars
from pysaju.options import (
    HALF_ANY,
    HALF_CARDINAL,
    PILLAR_POSITIONS,
    PUNISHMENT_PAIR,
    RELATION_BREAK,
    RELATION_CLASH,
    RELATION_DIRECTIONAL_COMBINATION,
    RELATION_HALF_COMBINATION,
    RELATION_HARM,
    RELATION_KINDS,
    RELATION_PUNISHMENT,
    RELATION_SIX_COMBINATION,
    RELATION_STEM_CLASH,
    RELATION_STEM_COMBINATION,
    RELATION_THREE_COMBINATION,
    FiveElement,
    HalfCombinationRule,
    PunishmentRule,
    RelationKind,
)

_Pair = frozenset[int]

_STEM_COMBINATION: Final[dict[_Pair, int]] = {frozenset((a, b)): element for a, b, element in STEM_COMBINATIONS}
_STEM_CLASH: Final[frozenset[_Pair]] = frozenset(frozenset(pair) for pair in STEM_CLASHES)
_SIX_COMBINATION: Final[dict[_Pair, int | None]] = {frozenset((a, b)): element for a, b, element in SIX_COMBINATIONS}
_BRANCH_CLASH: Final[frozenset[_Pair]] = frozenset(frozenset(pair) for pair in BRANCH_CLASHES)
_BRANCH_BREAK: Final[frozenset[_Pair]] = frozenset(frozenset(pair) for pair in BRANCH_BREAKS)
_BRANCH_HARM: Final[frozenset[_Pair]] = frozenset(frozenset(pair) for pair in BRANCH_HARMS)
#: 세 글자 삼합·방합·형 — 지지 집합 → 오행(형은 ``None``)
_THREE_COMBINATION: Final[dict[_Pair, int]] = {frozenset(group[:3]): group[3] for group in THREE_COMBINATIONS}
_DIRECTIONAL: Final[dict[_Pair, int]] = {frozenset(group[:3]): group[3] for group in DIRECTIONAL_COMBINATIONS}
_PUNISHMENT_TRIPLE: Final[frozenset[_Pair]] = frozenset(frozenset(group) for group in PUNISHMENT_TRIPLES)
#: 세 글자 형에서 나오는 두 글자 형(인사·인신·사신·축술·축미·술미)
_PUNISHMENT_PAIR: Final[frozenset[_Pair]] = frozenset(
    frozenset(pair) for group in PUNISHMENT_TRIPLES for pair in combinations(group, 2)
)
_MUTUAL_PUNISHMENT: Final[_Pair] = frozenset(MUTUAL_PUNISHMENT)


def _half_combinations(rule: HalfCombinationRule) -> dict[_Pair, int]:
    # 삼합 (생지, 왕지, 묘지) 에서 두 글자를 고릅니다. 왕지가 낀 쌍은 생왕·왕묘, "any" 면 생묘까지.
    table: dict[_Pair, int] = {}
    for birth, peak, grave, element in THREE_COMBINATIONS:
        table[frozenset((birth, peak))] = element
        table[frozenset((peak, grave))] = element
        if rule == HALF_ANY:
            table[frozenset((birth, grave))] = element
    return table


_HALF_COMBINATION: Final[Mapping[HalfCombinationRule, dict[_Pair, int]]] = {
    HALF_CARDINAL: _half_combinations(HALF_CARDINAL),
    HALF_ANY: _half_combinations(HALF_ANY),
}
_KIND_ORDER: Final[dict[str, int]] = {kind: order for order, kind in enumerate(RELATION_KINDS)}

#: 찾은 관계 하나 — (종류, 위치 번호들, 오행 번호)
_Found = tuple[RelationKind, tuple[int, ...], int | None]


def _element(index: int | None) -> FiveElement | None:
    return None if index is None else FIVE_ELEMENTS[index]


def _stem_relations(stems: tuple[int, ...]) -> list[_Found]:
    found: list[_Found] = []
    for i, j in combinations(range(len(stems)), 2):
        pair = frozenset((stems[i], stems[j]))
        if pair in _STEM_COMBINATION:
            found.append((RELATION_STEM_COMBINATION, (i, j), _STEM_COMBINATION[pair]))
        if pair in _STEM_CLASH:
            found.append((RELATION_STEM_CLASH, (i, j), None))
    return found


def _branch_pair_relations(branches: tuple[int, ...], punishment: PunishmentRule) -> list[_Found]:
    found: list[_Found] = []
    for i, j in combinations(range(len(branches)), 2):
        a, b = branches[i], branches[j]
        pair = frozenset((a, b))
        if pair in _SIX_COMBINATION:
            found.append((RELATION_SIX_COMBINATION, (i, j), _SIX_COMBINATION[pair]))
        if pair in _BRANCH_CLASH:
            found.append((RELATION_CLASH, (i, j), None))
        if (
            (punishment == PUNISHMENT_PAIR and pair in _PUNISHMENT_PAIR)
            or pair == _MUTUAL_PUNISHMENT
            or (a == b and a in SELF_PUNISHMENT_BRANCHES)
        ):
            found.append((RELATION_PUNISHMENT, (i, j), None))
        if pair in _BRANCH_BREAK:
            found.append((RELATION_BREAK, (i, j), None))
        if pair in _BRANCH_HARM:
            found.append((RELATION_HARM, (i, j), None))
    return found


def _branch_triple_relations(branches: tuple[int, ...]) -> list[_Found]:
    found: list[_Found] = []
    for positions in combinations(range(len(branches)), 3):
        group = frozenset(branches[p] for p in positions)
        if group in _THREE_COMBINATION:
            found.append((RELATION_THREE_COMBINATION, positions, _THREE_COMBINATION[group]))
        if group in _DIRECTIONAL:
            found.append((RELATION_DIRECTIONAL_COMBINATION, positions, _DIRECTIONAL[group]))
        if group in _PUNISHMENT_TRIPLE:
            found.append((RELATION_PUNISHMENT, positions, None))
    return found


def _half_relations(branches: tuple[int, ...], rule: HalfCombinationRule, triples: list[_Found]) -> list[_Found]:
    table = _HALF_COMBINATION.get(rule)
    if table is None:
        return []
    # 세 글자 삼합이 나온 위치 안의 두 글자는 이미 그 삼합의 일부라 반합으로 다시 내지 않습니다.
    covered = [set(positions) for kind, positions, _ in triples if kind == RELATION_THREE_COMBINATION]
    found: list[_Found] = []
    for i, j in combinations(range(len(branches)), 2):
        pair = frozenset((branches[i], branches[j]))
        if pair in table and not any({i, j} <= group for group in covered):
            found.append((RELATION_HALF_COMBINATION, (i, j), table[pair]))
    return found


def _relations(
    slots: tuple[tuple[str, Pillar], ...],
    half_combination: HalfCombinationRule,
    punishment: PunishmentRule,
) -> tuple[Relation, ...]:
    stems = tuple(pillar.stem_index for _, pillar in slots)
    branches = tuple(pillar.branch_index for _, pillar in slots)
    triples = _branch_triple_relations(branches)
    found = [
        *_stem_relations(stems),
        *_branch_pair_relations(branches, punishment),
        *triples,
        *_half_relations(branches, half_combination, triples),
    ]
    found.sort(key=lambda item: (_KIND_ORDER[item[0]], item[1]))
    return tuple(
        Relation(
            kind=kind,
            members=tuple(
                (
                    slots[p][0],
                    HEAVENLY_STEMS[stems[p]]
                    if kind in (RELATION_STEM_COMBINATION, RELATION_STEM_CLASH)
                    else EARTHLY_BRANCHES[branches[p]],
                )
                for p in positions
            ),
            result=_element(element),
        )
        for kind, positions, element in found
    )


def find_relations(
    pillars: FourPillars | ThreePillars,
    *,
    extra: Mapping[str, Pillar] | None = None,
    half_combination: HalfCombinationRule = HALF_CARDINAL,
    punishment: PunishmentRule = PUNISHMENT_PAIR,
) -> tuple[Relation, ...]:
    """네 기둥(과 ``extra`` 의 기둥들) 사이의 합·충·형·파·해.

    :class:`~pysaju.models.SajuResult` 도 :class:`~pysaju.models.FourPillars` 이므로 그대로 넘길 수 있습니다.
    생시를 모르는 세 기둥(:class:`~pysaju.models.ThreePillars`·:class:`~pysaju.models.ThreePillarsResult`)도 받고,
    그때는 연·월·일 사이에서만 찾습니다(``"hour"`` 는 그래도 ``extra`` 의 키로 쓸 수 없습니다).

    - ``extra`` — 함께 볼 기둥들. 키는 위치 이름(예: ``"luck"``·``"year_luck"``)이고 값은
      :class:`~pysaju.models.Pillar` 입니다. 원국과 한데 모아 조합하므로 ``extra`` 끼리의 관계도 나옵니다.
    - ``half_combination`` — 반합의 범위: ``"cardinal"``(왕지가 낀 두 글자, 기본)·``"any"``(생지+묘지까지)·``"off"``.
    - ``punishment`` — 인사신·축술미의 형: ``"pair"``(두 글자도 형, 기본)·``"triple"``(세 글자 모두일 때만).

    결과는 :data:`~pysaju.options.RELATION_KINDS` 순서이고, 같은 종류 안에서는 구성원 위치를 기둥 순서(연·월·일·시,
    이어서 ``extra`` 를 넣은 순서)로 놓고 사전식으로 비교한 순서입니다.

    ``pillars`` 가 ``FourPillars``·``ThreePillars`` 가 아니거나 ``extra`` 가 ``Mapping`` 이 아니거나 키가 ``str`` 이
    아니거나 값이 ``Pillar`` 가 아니면 ``TypeError``, 키가 빈 문자열이거나 ``"year"``·``"month"``·``"day"``·``"hour"``
    와 겹치거나 모르는 옵션 값이면 :class:`~pysaju.exceptions.InvalidInputError`.
    """
    chart = require_pillars(pillars)
    half = require_half_combination(half_combination)
    rule = require_punishment_rule(punishment)
    added = (
        ()
        if extra is None
        else tuple(
            (key, require_pillar(value, f"extra[{key!r}]"))
            for key, value in require_labeled_items(extra, PILLAR_POSITIONS, "extra")
        )
    )
    slots = (*labeled_pillars(chart), *added)
    return _relations(slots, half, rule)
