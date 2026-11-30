"""지원하는 최소 파이썬 버전과 그 런타임 가드."""

from __future__ import annotations

import sys
from typing import Final

#: 지원하는 최소 파이썬 버전. ``pyproject.toml`` 의 ``requires-python``·classifier·CI 매트릭스와
#: 함께 맞춥니다(``tests/test_packaging.py`` 가 강제).
MIN_PYTHON: Final = (3, 11)


def ensure_supported_python(version: tuple[int, ...] | None = None) -> None:
    """지원하지 않는 파이썬에서 import 하면 원인이 분명한 오류를 냅니다."""
    current = tuple(sys.version_info[:2]) if version is None else tuple(version[:2])
    if current < MIN_PYTHON:
        need = ".".join(map(str, MIN_PYTHON))
        have = ".".join(map(str, current))
        msg = f"pysaju 는 파이썬 {need} 이상이 필요합니다 (현재 {have})."
        raise RuntimeError(msg)
