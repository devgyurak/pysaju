"""납음오행(納音五行).

60갑자를 두 개씩 묶은 서른 쌍마다 오행과 이름이 하나씩 붙습니다(갑자·을축 해중금, 병인·정묘 노중화 …).
쌍의 번호는 60갑자 번호를 2 로 나눈 몫이라 규칙은 산술 하나이고, 이름 서른은
:data:`pysaju.constants.NAYIN` 의 표입니다. 이름의 마지막 글자가 그 쌍의 오행입니다.

기둥이 60갑자에 없는 짝(갑축처럼 홀짝이 다른 조합)이면 :class:`~pysaju.exceptions.InvalidInputError` 입니다.
근거는 docs/four-pillars.md 의 "납음오행" 절에 있습니다.
"""

from __future__ import annotations

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import EARTHLY_BRANCHES, FIVE_ELEMENTS, HEAVENLY_STEMS, NAYIN, NAYIN_HANJA
from pysaju.ganji import sexagenary_index
from pysaju.models import FourPillars, Nayin, NayinChart, Pillar, ThreePillarNayinChart, ThreePillars

#: 납음 서른 쌍을 한 번 만들어 나눠 씁니다 — 모델은 불변이라 공유해도 안전합니다.
_NAYINS = tuple(
    Nayin(name, hanja, FIVE_ELEMENTS["목화토금수".index(name[-1])])
    for name, hanja in zip(NAYIN, NAYIN_HANJA, strict=True)
)


def _nayin(stem_index: int, branch_index: int) -> Nayin:
    return _NAYINS[sexagenary_index(stem_index, branch_index) // 2]


def get_nayin(stem: str, branch: str) -> Nayin:
    """간지 ``stem``·``branch`` 의 납음(이름·한자·오행). 60갑자에 없는 짝이면 ``InvalidInputError``."""
    return _nayin(
        HEAVENLY_STEMS.index(require_heavenly_stem(stem)), EARTHLY_BRANCHES.index(require_earthly_branch(branch))
    )


def pillar_nayin(pillar: Pillar) -> Nayin:
    """기둥 하나의 납음."""
    return _nayin(pillar.stem_index, pillar.branch_index)


def get_nayin_chart(pillars: FourPillars) -> NayinChart:
    """네 기둥(연주·월주·일주·시주) 각각의 납음오행.

    :class:`~pysaju.models.SajuResult` 도 :class:`~pysaju.models.FourPillars` 이므로 그대로 넘길 수 있습니다.
    """
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return NayinChart(*(pillar_nayin(p) for p in pillars.pillars))


def three_pillar_nayin_chart(pillars: ThreePillars) -> ThreePillarNayinChart:
    """세 기둥의 납음오행 — :class:`~pysaju.models.ThreePillarsResult` 를 채우는 데 씁니다."""
    return ThreePillarNayinChart(*(pillar_nayin(p) for p in pillars.pillars))
