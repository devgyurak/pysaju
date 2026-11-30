"""천간·지지 한 글자의 음양과 오행."""

from __future__ import annotations

from pysaju._validation import require_earthly_branch, require_heavenly_stem
from pysaju.constants import (
    BRANCH_ELEMENT_INDEX,
    EARTHLY_BRANCHES,
    FIVE_ELEMENTS,
    HEAVENLY_STEMS,
    STEM_ELEMENT_INDEX,
    YIN_YANG,
)
from pysaju.options import FiveElement, YinYang


def get_heavenly_stem_yin_yang(stem: str) -> YinYang:
    """천간의 음양 — 갑·병·무·경·임이 양."""
    return YIN_YANG[HEAVENLY_STEMS.index(require_heavenly_stem(stem)) % 2]


def get_heavenly_stem_element(stem: str) -> FiveElement:
    """천간의 오행."""
    return FIVE_ELEMENTS[STEM_ELEMENT_INDEX[HEAVENLY_STEMS.index(require_heavenly_stem(stem))]]


def get_earthly_branch_yin_yang(branch: str) -> YinYang:
    """지지의 음양 — 자·인·진·오·신·술이 양."""
    return YIN_YANG[EARTHLY_BRANCHES.index(require_earthly_branch(branch)) % 2]


def get_earthly_branch_element(branch: str) -> FiveElement:
    """지지의 오행."""
    return FIVE_ELEMENTS[BRANCH_ELEMENT_INDEX[EARTHLY_BRANCHES.index(require_earthly_branch(branch))]]
