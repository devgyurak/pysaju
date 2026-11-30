"""테스트용 전체 VSOP87D 지구 급수 로더 (``data/vsop87/VSOP87D.ear``, IMCCE 배포 원본).

sdist 처럼 ``data/`` 가 없는 환경에서는 이 급수를 쓰는 테스트를 건너뜁니다.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import pytest

from pysaju.astro._vsop87_file import load_earth_series
from pysaju.astro.ephemeris import EarthSeries

EARTH_FILE = Path(__file__).resolve().parent.parent / "data" / "vsop87" / "VSOP87D.ear"

requires_vsop87 = pytest.mark.skipif(not EARTH_FILE.is_file(), reason="VSOP87D 원본(data/vsop87/)이 없는 환경")


@cache
def full_series() -> EarthSeries:
    return load_earth_series(EARTH_FILE)
