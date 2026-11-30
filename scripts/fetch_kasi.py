"""한국천문연구원(KASI) 천문우주지식정보의 음양력 자료를 내려받아 CSV 로 저장합니다.

음력 표(`src/pysaju/lunar/_table.py`)의 1차 자료입니다. 내려받은 CSV 는 저장소에 두고
(`data/kasi/lunar_months.csv`), 표 생성기(`scripts/generate_tables.py`)는 네트워크 없이 이
파일만 읽습니다. 다시 받을 일은 KASI 가 자료를 고쳤을 때뿐입니다.

음력 달마다(평달 1~12월, 윤달) 1일의 양력 날짜·율리우스일·그 달의 날수·일진을 한 줄로 적습니다.
요청은 (월, 윤달 여부)마다 한 번씩 모두 24번이고, 요청 사이에 잠시 쉽니다.

사용법::

    uv run python scripts/fetch_kasi.py            # data/kasi/lunar_months.csv 다시 쓰기
    uv run python scripts/fetch_kasi.py --check    # 받은 자료가 지금 파일과 같은지만 확인
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "kasi" / "lunar_months.csv"
ENDPOINT = "https://astro.kasi.re.kr/life/lunc/between"
FIRST_YEAR = 1391
LAST_YEAR = 2050  # KASI 가 음력 자료를 주는 마지막 해(음력 2050-11-18 까지)
HEADER = ("lunar_year", "month", "leap", "solar_date", "jd", "days", "iljin")
USER_AGENT = "pysaju-table-builder"
PAUSE_SECONDS = 1.0


def _fetch(month: int, leap: bool) -> list[dict[str, str]]:
    query = urllib.parse.urlencode(
        {
            "start_yyyy": FIRST_YEAR,
            "end_yyyy": LAST_YEAR,
            "mm": f"{month:02d}",
            "dd": "01",
            "isLeap": "1" if leap else "0",
        }
    )
    request = urllib.request.Request(f"{ENDPOINT}?{query}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read().decode("utf-8")
    return json.loads(body) if body.strip() else []


def _row(item: dict[str, str], month: int, leap: bool) -> tuple[str, ...]:
    if int(item["LUNC_MM"]) != month or (item["LUNC_LEAP_MM"] == "윤") != leap or int(item["LUNC_DD"]) != 1:
        msg = f"요청과 다른 응답: {item}"
        raise ValueError(msg)
    solar = f"{int(item['SOLC_YYYY']):04d}-{int(item['SOLC_MM']):02d}-{int(item['SOLC_DD']):02d}"
    return (
        str(int(item["LUNC_YYYY"])),
        str(month),
        "1" if leap else "0",
        solar,
        str(int(item["SOLC_JD"])),
        str(int(item["LUNC_EN_DD"])),
        item["LUNC_ILJIN"].split("(")[0],
    )


def download() -> str:
    rows: list[tuple[str, ...]] = []
    for month in range(1, 13):
        for leap in (False, True):
            items = _fetch(month, leap)
            rows.extend(_row(item, month, leap) for item in items)
            print(f"{month:2d}월 {'윤달' if leap else '평달'}: {len(items)}건", file=sys.stderr)
            time.sleep(PAUSE_SECONDS)
    rows.sort(key=lambda r: int(r[4]))  # 율리우스일 순 = 시간 순
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return buffer.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KASI 음양력 자료를 내려받습니다.")
    parser.add_argument("--check", action="store_true", help="파일을 쓰지 않고 지금 파일과 같은지만 확인")
    args = parser.parse_args(argv)

    text = download()
    if args.check:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("KASI 자료가 저장된 파일과 같습니다." if same else "KASI 자료가 저장된 파일과 다릅니다.")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"썼음: {OUT.relative_to(ROOT)} ({text.count(chr(10)) - 1}개 달)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
