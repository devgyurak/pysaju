"""한국천문연구원(KASI) 역서 PDF 에서 24절기 절입 시각을 뽑아 CSV 로 저장합니다.

역서는 KASI 가 해마다 간행하는 책으로, 앞부분 "24기" 표에 절기마다 태양 황경과 한국표준시(KST)의
월·일·시·분이 있습니다(역서 범례: NASA JPL 천체위치표로 계산). 이 값은 절기 표
(`src/pysaju/astro/_terms_table.py`)를 검증하는 독립 기준으로만 씁니다 — 표를 만드는 데 쓰지 않습니다.

- 저장: ``data/kasi/almanac_solar_terms.csv`` (연도, 절기 번호, 이름, 황경, 월, 일, 시, 분)
- 대상: kasi.re.kr 발행물 > 역서에 올라온 판 가운데 표를 글자로 뽑을 수 있는 판. 2014~2017년판은
  표가 열 단위로 쪼개져 추출되어 건너뜁니다(보고만 합니다).
- PDF 는 임시 폴더에 받았다가 지웁니다. PDF 파싱의 ``pypdf`` 는 dev 그룹에만 있습니다(런타임 의존성 아님)::

    uv run python scripts/fetch_kasi_almanac.py
    uv run python scripts/fetch_kasi_almanac.py --check   # 저장된 파일과 같은지만 확인
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "kasi" / "almanac_solar_terms.csv"
LIST_URL = "https://www.kasi.re.kr/kor/publication/post/publication?clsf_cd=pub005&cPage={page}"
FILE_URL = "https://www.kasi.re.kr/file/{name}"
USER_AGENT = "pysaju-table-builder"
PAUSE_SECONDS = 1.0
NAMES = [
    "소한",
    "대한",
    "입춘",
    "우수",
    "경칩",
    "춘분",
    "청명",
    "곡우",
    "입하",
    "소만",
    "망종",
    "하지",
    "소서",
    "대서",
    "입추",
    "처서",
    "백로",
    "추분",
    "한로",
    "상강",
    "입동",
    "소설",
    "대설",
    "동지",
]
HEADER = ("year", "index", "name", "longitude", "month", "day", "hour", "minute")
_ROW = re.compile(r"([가-힣])\s*([가-힣])\s+(\d{1,3})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})")


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def list_almanacs() -> dict[int, str]:
    """역서 판 연도 → 첨부 파일 이름."""
    found: dict[int, str] = {}
    for page in (1, 2, 3):
        html = re.sub(r"\s+", " ", _get(LIST_URL.format(page=page)).decode("utf-8", "replace"))
        for name, label in re.findall(r"downLocation\('([^']+\.pdf)','([^']+)'\)", html):
            year = re.search(r"(\d{4})", label)
            if year and "역서" in label:
                found.setdefault(int(year[1]), name)
        time.sleep(PAUSE_SECONDS)
    return found


def extract_terms(pdf_path: Path) -> dict[int, tuple[int, int, int, int, int]]:
    """역서 PDF → {절기 번호: (황경, 월, 일, 시, 분)}. 24개를 다 찾지 못하면 찾은 만큼."""
    from pypdf import PdfReader  # noqa: PLC0415 — dev 그룹 전용 의존성이라 쓸 때만 불러옵니다

    found: dict[int, tuple[int, int, int, int, int]] = {}
    for page in PdfReader(pdf_path).pages[:30]:
        text = re.sub(r"\s+", " ", page.extract_text() or "")
        if "24기" not in text:
            continue
        for match in _ROW.finditer(text):
            name = match[1] + match[2]
            if name not in NAMES:
                continue
            index = NAMES.index(name)
            longitude, month, day, hour, minute = (int(v) for v in match.groups()[2:])
            if longitude == (285 + 15 * index) % 360:  # 표의 황경이 절기 정의와 맞는 줄만
                found[index] = (longitude, month, day, hour, minute)
        if len(found) == 24:
            break
    return found


def build() -> tuple[str, list[str]]:
    notes: list[str] = []
    rows: list[tuple[object, ...]] = []
    with tempfile.TemporaryDirectory() as tmp:
        for year, name in sorted(list_almanacs().items()):
            pdf = Path(tmp) / f"{year}.pdf"
            pdf.write_bytes(_get(FILE_URL.format(name=name)))
            time.sleep(PAUSE_SECONDS)
            terms = extract_terms(pdf)
            if len(terms) != 24:
                notes.append(f"{year}년판: 24기 표를 읽지 못함({len(terms)}개) — 건너뜀")
                continue
            rows.extend((year, i, NAMES[i], *terms[i]) for i in range(24))
            notes.append(f"{year}년판: 24개")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return buffer.getvalue(), notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KASI 역서에서 24절기 절입 시각을 뽑습니다.")
    parser.add_argument("--check", action="store_true", help="파일을 쓰지 않고 저장된 파일과 같은지만 확인")
    args = parser.parse_args(argv)
    text, notes = build()
    for note in notes:
        print(note, file=sys.stderr)
    if args.check:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("역서 자료가 저장된 파일과 같습니다." if same else "역서 자료가 저장된 파일과 다릅니다.")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"썼음: {OUT.relative_to(ROOT)} ({text.count(chr(10)) - 1}개 절기)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
