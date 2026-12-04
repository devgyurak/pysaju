"""기둥(柱)과 사주 네 기둥."""

from __future__ import annotations

from dataclasses import dataclass

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import (
    BRANCH_ELEMENT_INDEX,
    EARTHLY_BRANCHES,
    EARTHLY_BRANCHES_HANJA,
    FIVE_ELEMENTS,
    HEAVENLY_STEMS,
    HEAVENLY_STEMS_HANJA,
    STEM_ELEMENT_INDEX,
    YIN_YANG,
)
from pysaju.options import EarthlyBranch, FiveElement, HeavenlyStem, YinYang


@dataclass(frozen=True, slots=True)
class ElementPair:
    """한 기둥의 오행 — 천간 쪽과 지지 쪽."""

    stem: FiveElement
    branch: FiveElement


@dataclass(frozen=True, slots=True)
class YinYangPair:
    """한 기둥의 음양 — 천간 쪽과 지지 쪽."""

    stem: YinYang
    branch: YinYang


@dataclass(frozen=True, slots=True)
class Pillar:
    """천간 하나와 지지 하나로 된 기둥.

    천간·지지가 각각 유효한지만 검사합니다. 갑축처럼 60갑자에 없는 조합도 만들 수는 있고,
    60갑자 인덱스가 필요한 계산(대운 등)에서 오류가 납니다.
    """

    heavenly_stem: HeavenlyStem
    earthly_branch: EarthlyBranch

    def __post_init__(self) -> None:
        require_heavenly_stem(self.heavenly_stem, "heavenly_stem")
        require_earthly_branch(self.earthly_branch, "earthly_branch")

    @property
    def stem_index(self) -> int:
        """천간 인덱스(갑=0 … 계=9)."""
        return HEAVENLY_STEMS.index(self.heavenly_stem)

    @property
    def branch_index(self) -> int:
        """지지 인덱스(자=0 … 해=11)."""
        return EARTHLY_BRANCHES.index(self.earthly_branch)

    @property
    def korean(self) -> str:
        """한글 두 글자(예: ``"갑자"``)."""
        return self.heavenly_stem + self.earthly_branch

    @property
    def hanja(self) -> str:
        """한자 두 글자(예: ``"甲子"``)."""
        return HEAVENLY_STEMS_HANJA[self.stem_index] + EARTHLY_BRANCHES_HANJA[self.branch_index]

    @property
    def element(self) -> ElementPair:
        """천간·지지의 오행."""
        return ElementPair(
            stem=FIVE_ELEMENTS[STEM_ELEMENT_INDEX[self.stem_index]],
            branch=FIVE_ELEMENTS[BRANCH_ELEMENT_INDEX[self.branch_index]],
        )

    @property
    def yin_yang(self) -> YinYangPair:
        """천간·지지의 음양. 인덱스가 짝수면 양입니다."""
        return YinYangPair(
            stem=YIN_YANG[self.stem_index % 2],
            branch=YIN_YANG[self.branch_index % 2],
        )

    def __str__(self) -> str:
        return self.korean


def require_pillar(value: object, name: str) -> Pillar:
    """``Pillar`` 인스턴스인지 확인합니다."""
    if not isinstance(value, Pillar):
        msg = f"{name}에는 Pillar 를 넣어야 합니다: {value!r} ({type(value).__name__})"
        raise TypeError(msg)
    return value


_PILLAR_LABELS = (
    ("year", "연주", "年柱"),
    ("month", "월주", "月柱"),
    ("day", "일주", "日柱"),
    ("hour", "시주", "時柱"),
)


def _labeled(pillars: tuple[Pillar, ...]) -> tuple[tuple[tuple[str, str, str], Pillar], ...]:
    """기둥마다 ``((키, 한글 이름, 한자 이름), 기둥)`` — 연주부터 기둥 수만큼."""
    return tuple(zip(_PILLAR_LABELS[: len(pillars)], pillars, strict=True))


def _to_dict(pillars: tuple[Pillar, ...]) -> dict[str, str]:
    return {key: pillar.korean for (key, _, _), pillar in _labeled(pillars)}


def _to_hanja_dict(pillars: tuple[Pillar, ...]) -> dict[str, dict[str, str]]:
    return {key: {"korean": pillar.korean, "hanja": pillar.hanja} for (key, _, _), pillar in _labeled(pillars)}


def _to_hanja_string(pillars: tuple[Pillar, ...]) -> str:
    return ", ".join(pillar.hanja + hanja for (_, _, hanja), pillar in _labeled(pillars))


def _to_string(pillars: tuple[Pillar, ...]) -> str:
    return ", ".join(pillar.korean + korean for (_, korean, _), pillar in _labeled(pillars))


@dataclass(frozen=True, slots=True)
class FourPillars:
    """사주팔자의 네 기둥(연주·월주·일주·시주).

    ``str()`` 은 ``"경진연주, 무인월주, 갑자일주, 갑자시주"`` 형식입니다.
    """

    year: Pillar
    month: Pillar
    day: Pillar
    hour: Pillar

    def __post_init__(self) -> None:
        require_pillar(self.year, "year")
        require_pillar(self.month, "month")
        require_pillar(self.day, "day")
        require_pillar(self.hour, "hour")

    @property
    def pillars(self) -> tuple[Pillar, Pillar, Pillar, Pillar]:
        """연·월·일·시 순서의 튜플."""
        return (self.year, self.month, self.day, self.hour)

    def to_dict(self) -> dict[str, str]:
        """``{"year": "경진", "month": …, "day": …, "hour": …}`` — 새 dict 를 돌려줍니다."""
        return _to_dict(self.pillars)

    def to_hanja_dict(self) -> dict[str, dict[str, str]]:
        """``{"year": {"korean": "경진", "hanja": "庚辰"}, …}``."""
        return _to_hanja_dict(self.pillars)

    def to_hanja_string(self) -> str:
        """``"庚辰年柱, 戊寅月柱, 甲子日柱, 甲子時柱"`` 형식."""
        return _to_hanja_string(self.pillars)

    def __str__(self) -> str:
        return _to_string(self.pillars)


@dataclass(frozen=True, slots=True)
class ThreePillars:
    """생시를 모를 때의 세 기둥(연주·월주·일주) — 삼주(三柱).

    ``hour`` 는 늘 ``None`` 이고 ``pillars`` 는 연·월·일 세 기둥입니다. ``str()`` 은
    ``"정묘연주, 계묘월주, 병진일주"`` 형식으로 실제 세 기둥만 적습니다.
    """

    year: Pillar
    month: Pillar
    day: Pillar

    def __post_init__(self) -> None:
        require_pillar(self.year, "year")
        require_pillar(self.month, "month")
        require_pillar(self.day, "day")

    @property
    def hour(self) -> None:
        """시주 — 생시를 모르므로 늘 ``None``."""
        return None

    @property
    def pillars(self) -> tuple[Pillar, Pillar, Pillar]:
        """연·월·일 순서의 튜플."""
        return (self.year, self.month, self.day)

    def to_dict(self) -> dict[str, str]:
        """``{"year": "정묘", "month": "계묘", "day": "병진"}`` — 새 dict 를 돌려줍니다."""
        return _to_dict(self.pillars)

    def to_hanja_dict(self) -> dict[str, dict[str, str]]:
        """``{"year": {"korean": "정묘", "hanja": "丁卯"}, …}``."""
        return _to_hanja_dict(self.pillars)

    def to_hanja_string(self) -> str:
        """``"丁卯年柱, 癸卯月柱, 丙辰日柱"`` 형식."""
        return _to_hanja_string(self.pillars)

    def __str__(self) -> str:
        return _to_string(self.pillars)


def require_pillars(value: object, name: str = "pillars") -> FourPillars | ThreePillars:
    """:class:`FourPillars` 또는 :class:`ThreePillars`(그 하위 결과 모델 포함)인지 확인합니다."""
    if not isinstance(value, FourPillars | ThreePillars):
        msg = f"{name}: FourPillars 또는 ThreePillars 가 와야 하는데 {type(value).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return value


def labeled_pillars(pillars: FourPillars | ThreePillars) -> tuple[tuple[str, Pillar], ...]:
    """기둥마다 ``(위치 이름, 기둥)`` — 네 기둥이면 연·월·일·시, 세 기둥이면 연·월·일."""
    return tuple((key, pillar) for (key, _, _), pillar in _labeled(pillars.pillars))
