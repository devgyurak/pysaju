"""VSOP87D 원본 파일(IMCCE 배포 형식) 읽기 — 표 생성기와 그 검증에서만 씁니다.

파일은 ``data/vsop87/VSOP87D.ear``(지구)입니다. 각 블록 머리줄에 변수(1 = 황경 L, 2 = 황위 B,
3 = 거리 R)와 τ 의 차수가 있고, 항마다 줄 끝의 세 수가 ``A·cos(B + C·τ)`` 의 A·B·C 입니다.
겉보기 황경에는 L 과 R 만 필요합니다.
"""

from __future__ import annotations

import re
from pathlib import Path

from pysaju.astro._vsop87 import Term
from pysaju.astro.ephemeris import EarthSeries

_HEADER = re.compile(r"VSOP87 VERSION D\d\s+EARTH\s+VARIABLE (\d) \(LBR\)\s+\*T\*\*(\d)\s+(\d+) TERMS")


def load_earth_series(path: Path) -> EarthSeries:
    """VSOP87D 지구 파일 → 전체 급수(계수 단위 라디안·AU)."""
    blocks: dict[int, dict[int, list[Term]]] = {1: {}, 3: {}}
    declared: dict[tuple[int, int], int] = {}
    variable = power = -1
    with path.open(encoding="ascii") as f:
        for line in f:
            header = _HEADER.search(line)
            if header:
                variable, power = int(header[1]), int(header[2])
                declared[variable, power] = int(header[3])
                continue
            if variable in blocks and line.strip():
                a, b, c = (float(v) for v in line.split()[-3:])
                blocks[variable].setdefault(power, []).append((a, b, c))
    if not blocks[1] or not blocks[3]:
        msg = f"VSOP87D 지구 급수를 읽지 못했습니다: {path}"
        raise ValueError(msg)
    # 잘리거나 항이 빠진 파일이 조용히 통과하지 않도록 머리줄의 항 개수와 맞춰 봅니다
    short = [
        (v, p, len(blocks[v].get(p, [])), n)
        for (v, p), n in declared.items()
        if v in blocks and len(blocks[v].get(p, [])) != n
    ]
    if short:
        msg = f"VSOP87D 블록의 항 개수가 머리줄과 다릅니다(변수, 차수, 읽음, 선언): {short}"
        raise ValueError(msg)
    longitude = tuple(tuple(blocks[1][p]) for p in range(max(blocks[1]) + 1))
    radius = tuple(tuple(blocks[3][p]) for p in range(max(blocks[3]) + 1))
    return EarthSeries(longitude, radius, 1.0)
