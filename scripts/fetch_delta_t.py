"""관측된 ΔT(= TT − UT1)를 내려받아 스냅샷 CSV 로 저장합니다.

ΔT 표(`src/pysaju/astro/_delta_t_table.py`, 생성물)의 1차 자료입니다. 생성기는 네트워크 없이 이
스냅샷만 읽습니다. **스냅샷을 갱신하면 미래 절입 시각과 2050년 이후 음력이 함께 움직이므로, 갱신은
릴리스 단위로 의도해서만 하세요.**

- 1962~1972년: USNO ``historic_deltat.data`` 의 1월 1일 값(그 시절 UTC 는 윤초가 아닌 연속 조정이라
  IERS 값에서 간단히 구할 수 없습니다).
- 1973년~: IERS EOP C04 의 UT1−UTC 와 IERS 윤초 표로 ΔT = 32.184 + (TAI−UTC) − (UT1−UTC) 를 매년 1월
  1일과 자료의 마지막 날에 계산합니다. 같은 날의 USNO ``deltat.data`` 값과 0.01초 안에서 맞는지 확인합니다.

저장: ``data/delta_t/observed.csv`` (date, delta_t, source) 와 교차검증용 USNO 월별 원본
``data/delta_t/usno_deltat.data``.

사용법::

    uv run python scripts/fetch_delta_t.py            # 스냅샷 다시 쓰기
    uv run python scripts/fetch_delta_t.py --check    # 지금 스냅샷과 같은지만 확인
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "delta_t"
OBSERVED = OUT_DIR / "observed.csv"
USNO_MONTHLY = OUT_DIR / "usno_deltat.data"
URLS = {
    "c04": "https://hpiers.obspm.fr/iers/eop/eopc04/eopc04.1962-now",
    "leap": "https://hpiers.obspm.fr/iers/bul/bulc/Leap_Second.dat",
    "usno": "https://maia.usno.navy.mil/ser7/deltat.data",
    "usno_hist": "https://maia.usno.navy.mil/ser7/historic_deltat.data",
}
USER_AGENT = "pysaju-table-builder"
FIRST_YEAR = 1962
IERS_FROM = 1973
MAX_IERS_USNO_GAP = 0.01


class FetchError(Exception):
    pass


def _get(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response:
        return response.read().decode("ascii", "replace")


def _leap_seconds(text: str) -> list[tuple[float, int]]:
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 5 and not line.lstrip().startswith("#"):
            rows.append((float(parts[0]), int(parts[4])))
    return rows


def _c04(text: str) -> dict[date, tuple[float, float]]:
    """날짜 → (MJD, UT1−UTC). 열 순서: 연 월 일 시 MJD x y UT1−UTC …"""
    table = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) > 7 and re.fullmatch(r"\d{4}", parts[0]):
            table[date(int(parts[0]), int(parts[1]), int(parts[2]))] = (float(parts[4]), float(parts[7]))
    return table


def _usno_monthly(text: str) -> dict[date, float]:
    table = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0].isdigit():
            table[date(int(parts[0]), int(parts[1]), int(parts[2]))] = float(parts[3])
    return table


def _usno_historic(text: str) -> dict[float, float]:
    table = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.fullmatch(r"\d{4}\.\d+", parts[0]):
            table[float(parts[0])] = float(parts[1])
    return table


def build() -> tuple[str, str]:
    raw = {key: _get(url) for key, url in URLS.items()}
    leaps = _leap_seconds(raw["leap"])
    c04 = _c04(raw["c04"])
    usno = _usno_monthly(raw["usno"])
    historic = _usno_historic(raw["usno_hist"])

    def iers_delta_t(day: date) -> float:
        mjd, ut1_utc = c04[day]
        tai_utc = max((n for start, n in leaps if mjd >= start), default=None)
        if tai_utc is None:
            msg = f"{day} 의 TAI−UTC 를 윤초 표에서 찾지 못했습니다"
            raise FetchError(msg)
        return 32.184 + tai_utc - ut1_utc

    rows: list[tuple[str, str, str]] = []
    for year in range(FIRST_YEAR, IERS_FROM):
        rows.append((date(year, 1, 1).isoformat(), f"{historic[float(year)]:.3f}", "USNO historic_deltat"))
    last = max(c04)
    days = [date(year, 1, 1) for year in range(IERS_FROM, last.year + 1)] + [last]
    for day in days:
        value = iers_delta_t(day)
        if day in usno and abs(value - usno[day]) > MAX_IERS_USNO_GAP:
            msg = f"{day}: IERS {value:.4f}s 와 USNO {usno[day]:.4f}s 가 {MAX_IERS_USNO_GAP}s 넘게 다릅니다"
            raise FetchError(msg)
        rows.append((day.isoformat(), f"{value:.4f}", "IERS EOP C04"))

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("date", "delta_t", "source"))
    writer.writerows(rows)
    return buffer.getvalue(), raw["usno"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="관측 ΔT 스냅샷을 내려받습니다.")
    parser.add_argument("--check", action="store_true", help="파일을 쓰지 않고 지금 스냅샷과 같은지만 확인")
    args = parser.parse_args(argv)
    try:
        observed, usno = build()
    except FetchError as exc:
        print(f"실패: {exc}", file=sys.stderr)
        return 1
    if args.check:
        same = OBSERVED.is_file() and OBSERVED.read_text(encoding="utf-8") == observed
        print("관측 ΔT 가 스냅샷과 같습니다." if same else "관측 ΔT 가 스냅샷과 다릅니다(새 관측이 더해졌을 수 있음).")
        return 0 if same else 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OBSERVED.write_text(observed, encoding="utf-8")
    USNO_MONTHLY.write_text(usno, encoding="utf-8")
    print(
        f"썼음: {OBSERVED.relative_to(ROOT)} ({observed.count(chr(10)) - 1}개 시점), {USNO_MONTHLY.relative_to(ROOT)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
