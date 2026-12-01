"""합·충·형·파·해 관계."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju.options import FiveElement, RelationKind


@dataclass(frozen=True, slots=True)
class Relation:
    """기둥 사이의 관계 하나.

    - ``kind`` — 관계의 종류(``"천간합"``·``"천간충"``·``"육합"``·``"삼합"``·``"반합"``·``"방합"``·``"충"``·
      ``"형"``·``"파"``·``"해"``)
    - ``members`` — 관계를 이루는 ``(위치, 글자)`` 들. 위치는 ``"year"``·``"month"``·``"day"``·``"hour"``
      또는 ``extra`` 에 준 이름이고, 글자는 천간 관계면 천간, 지지 관계면 지지입니다. 기둥 순서로 놓입니다.
    - ``result`` — 합의 명목 오행(천간합·육합·삼합·반합·방합). 충·형·파·해와 오행을 두지 않는 오미 육합은
      ``None``. 합화가 실제로 이뤄지는지(월령 등)는 판정하지 않습니다.
    """

    kind: RelationKind
    members: tuple[tuple[str, str], ...]
    result: FiveElement | None
