"""런타임이 읽는 데이터 표 네 개를 1차 자료와 천문 계산으로 만듭니다.

- ``src/pysaju/astro/_delta_t_table.py`` — 관측 ΔT(1962년~). ``data/delta_t/observed.csv``(``scripts/fetch_delta_t.py``
  가 받은 IERS·USNO 스냅샷)에서 만들고, 뒤의 절기·음력 계산도 이 표로 합니다.
- ``src/pysaju/lunar/_table.py`` — 음력 1391~2100년. 2050년 11월까지는 한국천문연구원(KASI)
  자료(``data/kasi/lunar_months.csv``, ``scripts/fetch_kasi.py`` 가 받음 — 커밋하지 않으므로 먼저 받아야
  합니다), 그 뒤는 천문 계산
  (:mod:`pysaju.lunar._rules`, 표준시 UTC+9). 두 자료가 겹치는 1912~2050년에서 계산이 KASI 와
  한 달도 다르지 않은지 확인한 뒤에만 이어 붙입니다.
- ``src/pysaju/astro/_terms_table.py`` — 1799~2301년 24절기 절입 시각(분 단위, UTC). 사주 입력은 1800~2300년이고
  양 끝 한 해씩은 범위 끝 출생의 대운(출생 앞뒤 절입)과 시간대 차이를 표 안에서 다루기 위한 여유입니다.
  :mod:`pysaju.astro.ephemeris` 로 계산합니다.
- ``src/pysaju/solar_time/_kst_table.py`` — 한국 시계의 UTC 오프셋 이력. 파이썬 ``zoneinfo`` 의
  IANA tz database(Asia/Seoul)에서 읽습니다.

네트워크를 쓰지 않으며, 같은 입력이면 바이트까지 같은 결과를 냅니다.

사용법::

    uv run python scripts/generate_tables.py           # 생성물 다시 쓰기
    uv run python scripts/generate_tables.py --check   # 지금 생성물과 같은지만 확인
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import cache
from itertools import pairwise
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pysaju.astro import _delta_t_table  # noqa: E402 — src 경로를 먼저 잡습니다
from pysaju.astro._vsop87_file import load_earth_series  # noqa: E402 — 위와 같음
from pysaju.astro.ephemeris import EarthSeries, decimal_year, solve_sun_longitude, unix_seconds_from_jd  # noqa: E402 — 위와 같음
from pysaju.lunar._rules import LunarMonth, compute_months  # noqa: E402 — 위와 같음

KASI_CSV = ROOT / "data" / "kasi" / "lunar_months.csv"
DELTA_T_CSV = ROOT / "data" / "delta_t" / "observed.csv"
DELTA_T_OUT = ROOT / "src" / "pysaju" / "astro" / "_delta_t_table.py"
VSOP87_EARTH = ROOT / "data" / "vsop87" / "VSOP87D.ear"
LUNAR_OUT = ROOT / "src" / "pysaju" / "lunar" / "_table.py"
TERMS_OUT = ROOT / "src" / "pysaju" / "astro" / "_terms_table.py"
KST_OUT = ROOT / "src" / "pysaju" / "solar_time" / "_kst_table.py"
COMMAND = "uv run python scripts/generate_tables.py"

LUNAR_FIRST_YEAR = 1391
LUNAR_LAST_YEAR = 2100
KASI_CHECK_FROM = 1912  # 이 해부터 KASI 도 UTC+9 기준이라 계산과 그대로 비교할 수 있습니다
# 사주 입력(1800~2300년)보다 한 해씩 넓힙니다 — 1800년 초 출생의 역행 대운은 1799년 대설을, 2300년 말 출생의
# 순행 대운은 2301년 소한을 쓰고, 출생지 시간대에 따라 순간이 표 끝 밖에 놓일 수도 있습니다.
TERMS_FIRST_YEAR = 1799
TERMS_LAST_YEAR = 2301
KST_SCAN = (datetime(1880, 1, 1, tzinfo=UTC), datetime(2030, 1, 1, tzinfo=UTC))


class GenerationError(Exception):
    pass


# ================================================================ ΔT


def delta_t_points() -> list[tuple[float, float, str]]:
    """관측 ΔT 스냅샷 → (소수 연도, ΔT 초, 날짜). 키는 런타임 조회와 같도록 엔진의 ``decimal_year`` 로 만듭니다."""
    with DELTA_T_CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    points = []
    for r in rows:
        day = date.fromisoformat(r["date"])
        points.append((decimal_year(day.toordinal() + 1721424.5), float(r["delta_t"]), r["date"]))
    if any(b[0] <= a[0] for a, b in pairwise(points)):
        msg = "ΔT 스냅샷의 날짜가 시간순이 아닙니다"
        raise GenerationError(msg)
    return points


#: 미래 ΔT 의 출발 기울기를 잴 최근 관측 기간(년). 한두 해의 요동이 아니라 지금의 추세를 잡을 만큼 길게 둡니다
RECENT_SLOPE_YEARS = 10


def recent_delta_t_slope(points: list[tuple[float, float, str]]) -> float:
    """마지막 관측과 그 ``RECENT_SLOPE_YEARS`` 년 전(선형 보간)을 잇는 평균 기울기(초/년)."""
    last_year, last_value, _ = points[-1]
    start = last_year - RECENT_SLOPE_YEARS
    (y0, v0, _), (y1, v1, _) = next((a, b) for a, b in pairwise(points) if a[0] <= start < b[0])
    start_value = v0 + (v1 - v0) * (start - y0) / (y1 - y0)
    return (last_value - start_value) / RECENT_SLOPE_YEARS


def render_delta_t(points: list[tuple[float, float, str]]) -> str:
    slope = recent_delta_t_slope(points)
    rows = "\n".join(f"    ({year!r}, {value!r}),  # {day}" for year, value, day in points)
    digest = hashlib.sha256(repr([(y, v) for y, v, _ in points]).encode("ascii")).hexdigest()
    return f'''"""관측 ΔT(= TT − UT1) 표 ({points[0][2]} ~ {points[-1][2]}).

자동 생성 — 직접 수정 금지.
생성: {COMMAND}

출처: ``data/delta_t/observed.csv`` — 1962~1972년은 USNO historic_deltat, 1973년부터는 IERS EOP C04 의
UT1−UTC 와 윤초 표로 계산(받을 때 USNO deltat.data 와 0.01초 안에서 일치함을 확인). 스냅샷을 갱신하면
미래 절입 시각과 2050년 이후 음력이 함께 바뀌므로 릴리스 단위로만 갱신합니다.

``POINTS`` 는 (소수 연도, ΔT 초)이고, 소수 연도는 ``2000 + (JD − 2451545.0) / 365.2425`` 입니다.
:func:`pysaju.astro.ephemeris.delta_t_seconds` 가 선형 보간합니다. ``FUTURE_SLOPE`` 는 마지막 관측
직전 {RECENT_SLOPE_YEARS}년의 평균 기울기(초/년)로, 마지막 관측 뒤 미래 ΔT 곡선의 출발 기울기입니다.

검증: {len(points)}개, sha256 {digest}
"""

from __future__ import annotations

from typing import Final

POINTS: Final[tuple[tuple[float, float], ...]] = (
{rows}
)
FUTURE_SLOPE: Final = {slope!r}
'''


def install_delta_t_table(text: str) -> None:
    """새 ΔT 표를 디스크에 쓰지 않고 메모리의 모듈에만 올려, 뒤의 절기·음력 계산이 그 표를 쓰게 합니다.

    파일은 다른 표와 함께 모든 자기 검증이 끝난 뒤에 씁니다 — 중간에 실패해도 ΔT 표만 새것으로 남지
    않습니다. ``--check`` 도 디스크의 표가 아니라 스냅샷에서 만든 표로 계산하므로, 둘이 다르면 비교에서
    드러납니다.
    """
    exec(compile(text, str(DELTA_T_OUT), "exec"), vars(_delta_t_table))


# ================================================================ 음력


def _kasi_months() -> list[LunarMonth]:
    with KASI_CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: int(r["jd"]))
    starts = [int(r["jd"]) for r in rows]
    months = []
    for i, r in enumerate(rows[:-1]):
        # 달 길이는 다음 달 초하루와의 차이로 잡습니다. KASI 응답의 '그 달 날수' 칸은 1597년 8·9월에서
        # 시작일과 어긋나는데, KASI 의 날짜 변환 결과는 시작일 쪽과 맞습니다.
        months.append(
            LunarMonth(int(r["lunar_year"]), int(r["month"]), r["leap"] == "1", starts[i], starts[i + 1] - starts[i])
        )
    last = rows[-1]
    months.append(
        LunarMonth(int(last["lunar_year"]), int(last["month"]), last["leap"] == "1", starts[-1], int(last["days"]))
    )
    return months


def _utc9(_jd: float) -> float:
    return 9.0


@cache
def full_series() -> EarthSeries:
    """전체 VSOP87D 지구 급수 — 생성물은 모두 이것으로 계산합니다."""
    return load_earth_series(VSOP87_EARTH)


#: 천문 계산으로 만든 달이 "불확실" 한지 볼 때 날짜 경계를 흔드는 폭(분). 합삭 공식(Meeus 49장)과 미래
#: ΔT 의 불확실성이 수십 초라서, 그 몇 배를 둡니다.
UNCERTAINTY_MINUTES = 2


def _utc9_shifted(minutes: int) -> Callable[[float], float]:
    def offset(_jd: float) -> float:
        return 9.0 + minutes / 60

    return offset


def uncertain_months(first_jdn: int) -> list[LunarMonth]:
    """날짜 경계를 ±``UNCERTAINTY_MINUTES`` 분 옮기면 결과가 달라지는 달(``first_jdn`` 이후만)."""
    base = {(m.lunar_year, m.month, m.leap): m for m in compute_months(2050, LUNAR_LAST_YEAR, _utc9, full_series())}
    changed: dict[tuple[int, int, bool], LunarMonth] = {}
    for minutes in (-UNCERTAINTY_MINUTES, UNCERTAINTY_MINUTES):
        shifted = compute_months(2050, LUNAR_LAST_YEAR, _utc9_shifted(minutes), full_series())
        other = {(m.lunar_year, m.month, m.leap): m for m in shifted}
        for key in base.keys() | other.keys():
            a, b = base.get(key), other.get(key)
            if a is None or b is None or (a.start_jdn, a.days) != (b.start_jdn, b.days):
                month = a or b
                assert month is not None
                if month.start_jdn >= first_jdn:
                    changed[key] = month
    return sorted(changed.values(), key=lambda m: m.start_jdn)


def lunar_months() -> list[LunarMonth]:
    kasi = _kasi_months()
    computed = compute_months(KASI_CHECK_FROM, LUNAR_LAST_YEAR, _utc9, full_series())

    kasi_by_key = {(m.lunar_year, m.month, m.leap): m for m in kasi if m.lunar_year >= KASI_CHECK_FROM}
    computed_by_key = {(m.lunar_year, m.month, m.leap): m for m in computed}
    last_kasi = kasi[-1]
    disagreements = [
        key
        for key, m in kasi_by_key.items()
        if (c := computed_by_key.get(key)) is None
        or c.start_jdn != m.start_jdn
        or (m is not last_kasi and c.days != m.days)
    ]
    if disagreements:
        msg = f"천문 계산이 KASI 와 {len(disagreements)}개 달에서 다릅니다(처음: {disagreements[:3]})"
        raise GenerationError(msg)

    tail = [m for m in computed if m.start_jdn > last_kasi.start_jdn]
    return [*kasi[:-1], computed_by_key[(last_kasi.lunar_year, last_kasi.month, last_kasi.leap)], *tail]


@dataclass(frozen=True, slots=True)
class LunarYear:
    year: int
    first_jdn: int
    leap_month: int
    lengths: tuple[int, ...]

    @property
    def bits(self) -> int:
        return sum(1 << i for i, days in enumerate(self.lengths) if days == 30)


def lunar_years(months: list[LunarMonth]) -> list[LunarYear]:
    years: list[LunarYear] = []
    for year in range(LUNAR_FIRST_YEAR, LUNAR_LAST_YEAR + 1):
        ms = [m for m in months if m.lunar_year == year]
        order = [(m.month, m.leap) for m in ms]
        leap = [m.month for m in ms if m.leap]
        expected = [(n, False) for n in range(1, 13)]
        if leap:
            expected.insert(expected.index((leap[0], False)) + 1, (leap[0], True))
        if order != expected or len(leap) > 1:
            msg = f"음력 {year}년의 달 순서가 이상합니다: {order}"
            raise GenerationError(msg)
        if any(a.start_jdn + a.days != b.start_jdn for a, b in pairwise(ms)):
            msg = f"음력 {year}년 안에서 달이 끊깁니다"
            raise GenerationError(msg)
        if any(m.days not in (29, 30) for m in ms):
            msg = f"음력 {year}년에 29·30일이 아닌 달이 있습니다"
            raise GenerationError(msg)
        years.append(LunarYear(year, ms[0].start_jdn, leap[0] if leap else 0, tuple(m.days for m in ms)))
    for a, b in pairwise(years):
        if a.first_jdn + sum(a.lengths) != b.first_jdn:
            msg = f"음력 {a.year}년과 {b.year}년 사이가 끊깁니다"
            raise GenerationError(msg)
    return years


def lunar_checksum(years: list[LunarYear]) -> str:
    text = "\n".join(f"{y.year},{y.first_jdn},{y.leap_month},{y.bits}" for y in years)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def _describe_month(m: LunarMonth) -> str:
    first = date.fromordinal(m.start_jdn - 1721425)
    return f"음력 {m.lunar_year}년 {'윤' if m.leap else ''}{m.month}월(양력 {first.isoformat()} 시작)"


def render_lunar(years: list[LunarYear], uncertain: list[LunarMonth]) -> str:
    rows = "\n".join(f"    ({y.first_jdn}, {y.leap_month}, 0x{y.bits:04x}),  # {y.year}" for y in years)
    listed = "\n".join(f"- {_describe_month(m)}" for m in uncertain) or "- 없음"
    return f'''"""음력 {LUNAR_FIRST_YEAR}~{LUNAR_LAST_YEAR}년의 달력 표.

자동 생성 — 직접 수정 금지.
생성: {COMMAND}

출처: 음력 2050년 11월까지는 한국천문연구원(KASI) 천문우주지식정보의 음양력 자료, 그 뒤는
천문 계산(합삭·중기, 표준시 UTC+9, 태양은 전체 VSOP87D). 두 자료가 겹치는 1912~2050년에서 계산과
KASI 가 모든 달에서 같음을 생성 때 확인했습니다.

천문 계산 구간에서 날짜 경계를 ±{UNCERTAINTY_MINUTES}분 옮기면 결과가 달라지는 달 — 합삭이나 중기가 한국 자정에
바짝 붙어 있어, 미래 ΔT 와 합삭 공식의 오차(수십 초) 안에서 초하루가 하루 갈릴 수 있습니다:

{listed}

해마다 ``(1월 1일의 율리우스 적일, 윤달 번호(없으면 0), 달 길이 비트)`` 입니다. 달 길이 비트는
그해의 달을 순서대로(윤달은 제 번호 평달 바로 뒤) 셀 때 i 번째 달이 30일이면 ``1 << i`` 가
켜집니다.

검증: {len(years)}해, sha256 {lunar_checksum(years)}
"""

from __future__ import annotations

from typing import Final

FIRST_YEAR: Final = {LUNAR_FIRST_YEAR}

YEARS: Final = (
{rows}
)
'''


# ================================================================ 절기


def _term_seconds(year: int, index: int) -> float:
    # 번호 0 = 소한(285°) … 23 = 동지(270°). 소한은 1월 5일 무렵이고 15.22일 간격입니다.
    # 축약 급수로 먼저 좁힌 뒤 전체 급수로 마무리합니다(전체 급수는 항이 2천 개라 느립니다).
    target = (285 + 15 * index) % 360
    guess = date(year, 1, 5).toordinal() + 1721424.5 + index * 15.2184
    return unix_seconds_from_jd(solve_sun_longitude(target, solve_sun_longitude(target, guess), full_series()))


@dataclass(frozen=True, slots=True)
class Terms:
    minutes: tuple[int, ...]
    margin_seconds: float


def solar_terms() -> Terms:
    minutes: list[int] = []
    margin = math.inf
    for year in range(TERMS_FIRST_YEAR, TERMS_LAST_YEAR + 1):
        for index in range(24):
            exact = _term_seconds(year, index) / 60
            rounded = math.floor(exact + 0.5)
            margin = min(margin, abs(exact - math.floor(exact) - 0.5) * 60)
            minutes.append(rounded)
    if any(b <= a for a, b in pairwise(minutes)):
        msg = "절입 시각이 시간순이 아닙니다"
        raise GenerationError(msg)
    return Terms(tuple(minutes), margin)


def terms_checksum(minutes: tuple[int, ...]) -> str:
    return hashlib.sha256(",".join(map(str, minutes)).encode("ascii")).hexdigest()


def render_terms(terms: Terms) -> str:
    deltas = [b - a for a, b in zip(terms.minutes, terms.minutes[1:], strict=False)]
    lines = "\n".join("    " + " ".join(f"{d}," for d in deltas[i : i + 16]) for i in range(0, len(deltas), 16))
    return f'''"""24절기 절입 시각 표 ({TERMS_FIRST_YEAR}~{TERMS_LAST_YEAR}년).

자동 생성 — 직접 수정 금지.
생성: {COMMAND}

태양 겉보기 황경이 285° + 15°×번호(번호 0 = 소한 … 23 = 동지)가 되는 순간을
:mod:`pysaju.astro.ephemeris` 에 전체 VSOP87D 지구 급수(``data/vsop87/VSOP87D.ear``)를 넣어 구하고
(IAU 2000 세차율 보정·장동 IAU 1980·광행차·ΔT), 가장 가까운 분(UTC)으로 반올림했습니다.
반올림 전 값이 30초 경계에서 가장 가까웠던 것도 {terms.margin_seconds * 1000:.1f} ms 떨어져 있어,
계산 플랫폼의 부동소수점 차이로 표가 바뀌지 않습니다.

정확도: 1900~2015년에서 독립 구현과의 차이는 3초 안쪽입니다. 그래서 반올림 전 값이 30초 경계 근처인
절입은 다른 계산과 1분 다를 수 있고, 2050년 이후는 ΔT 외삽의 불확실성(수십 초~수 분)이 더 큽니다.

``FIRST_MINUTE`` 는 {TERMS_FIRST_YEAR}년 소한의 1970-01-01T00:00Z 기준 분이고, ``DELTAS`` 는 이어지는 절기 사이의
분 간격입니다.

검증: {len(terms.minutes)}개, sha256 {terms_checksum(terms.minutes)}
"""

from __future__ import annotations

from typing import Final

FIRST_YEAR: Final = {TERMS_FIRST_YEAR}
LAST_YEAR: Final = {TERMS_LAST_YEAR}
FIRST_MINUTE: Final = {terms.minutes[0]}

DELTAS: Final = (
{lines}
)
'''


# ================================================================ 한국 표준시 이력


@dataclass(frozen=True, slots=True)
class Transition:
    utc_seconds: int
    offset_seconds: int
    dst: bool


def _state(zone: ZoneInfo, moment: datetime) -> tuple[int, bool]:
    local = moment.astimezone(zone)
    offset = local.utcoffset()
    dst = local.dst()
    if offset is None or dst is None:
        msg = "시간대 오프셋을 읽을 수 없습니다"
        raise GenerationError(msg)
    return int(offset.total_seconds()), bool(dst)


_UNIX_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _unix_seconds(moment: datetime) -> int:
    """정각(초 단위)인 aware ``datetime`` → 유닉스 초. ``timestamp()`` 의 부동소수점을 거치지 않습니다."""
    delta = moment - _UNIX_EPOCH
    return delta.days * 86_400 + delta.seconds


def kst_transitions() -> tuple[int, list[Transition]]:
    zone = ZoneInfo("Asia/Seoul")
    start, end = KST_SCAN
    initial, _ = _state(zone, start)
    transitions: list[Transition] = []
    previous = _state(zone, start)
    t = start
    step = timedelta(hours=1)
    while t < end:
        nxt = t + step
        state = _state(zone, nxt)
        if state != previous:
            # 정수 초로 좁힙니다. datetime 의 중간값으로 좁히면 소수 초가 남고, 음수(1970년 전) timestamp 에 int() 를
            # 쓰면 0 쪽(늦은 쪽)으로 잘려 전이가 1초 늦게 적힙니다(1908년 서울 지방평균시 → UTC+8:30).
            lo, hi = _unix_seconds(t), _unix_seconds(nxt)  # lo 는 이전 상태, hi 는 새 상태
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if _state(zone, _UNIX_EPOCH + timedelta(seconds=mid)) == previous:
                    lo = mid
                else:
                    hi = mid
            transitions.append(Transition(hi, state[0], state[1]))
            previous = state
        t = nxt
    return initial, transitions


def _utc_label(utc_seconds: int) -> str:
    # fromtimestamp 는 윈도우에서 1970년 이전(음수)을 받지 않으므로 기준 시각 + timedelta 로 만듭니다
    return f"{datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=utc_seconds):%Y-%m-%dT%H:%MZ}"


def render_kst(initial: int, transitions: list[Transition]) -> str:
    rows = "\n".join(
        f"    ({t.utc_seconds}, {t.offset_seconds}, {t.dst}),  # "
        f"{_utc_label(t.utc_seconds)} → UTC{'+' if t.offset_seconds >= 0 else '-'}"
        f"{abs(t.offset_seconds) // 3600}:{abs(t.offset_seconds) % 3600 // 60:02d}{' 서머타임' if t.dst else ''}"
        for t in transitions
    )
    digest = hashlib.sha256(repr((initial, transitions)).encode("ascii")).hexdigest()
    return f'''"""한국 시계의 UTC 오프셋 이력.

자동 생성 — 직접 수정 금지.
생성: {COMMAND}

출처: IANA tz database 의 Asia/Seoul (파이썬 ``zoneinfo`` 로 {KST_SCAN[0]:%Y}~{KST_SCAN[1]:%Y}년을 훑음).
첫 전이 전은 서울 지방평균시(LMT)입니다.

``TRANSITIONS`` 는 ``(전이 순간의 UTC 초, 그 뒤의 오프셋 초, 서머타임 여부)`` 입니다.

검증: 전이 {len(transitions)}개, sha256 {digest}
"""

from __future__ import annotations

from typing import Final

INITIAL_OFFSET_SECONDS: Final = {initial}

TRANSITIONS: Final = (
{rows}
)
'''


# ================================================================ 실행


def build() -> tuple[dict[Path, str], list[str]]:
    notes: list[str] = []
    points = delta_t_points()
    delta_t_text = render_delta_t(points)
    install_delta_t_table(delta_t_text)
    notes.append(f"ΔT 관측 {len(points)}개 시점({points[0][2]} ~ {points[-1][2]})")
    months = lunar_months()
    years = lunar_years(months)
    uncertain = uncertain_months(_kasi_months()[-1].start_jdn + 1)
    notes.append(f"음력 {len(years)}해 sha256 {lunar_checksum(years)}")
    notes.append("천문 계산 구간의 불확실한 달: " + (", ".join(_describe_month(m) for m in uncertain) or "없음"))
    terms = solar_terms()
    margin_ms = terms.margin_seconds * 1000
    notes.append(f"절기 {len(terms.minutes)}개 sha256 {terms_checksum(terms.minutes)}, 반올림 여유 {margin_ms:.1f} ms")
    initial, transitions = kst_transitions()
    notes.append(f"한국 표준시 전이 {len(transitions)}개")
    outputs = {
        DELTA_T_OUT: delta_t_text,
        LUNAR_OUT: render_lunar(years, uncertain),
        TERMS_OUT: render_terms(terms),
        KST_OUT: render_kst(initial, transitions),
    }
    return outputs, notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="관측 ΔT·음력·절기·한국 표준시 표를 만듭니다.")
    parser.add_argument("--check", action="store_true", help="생성물을 쓰지 않고 지금 파일과 같은지만 확인")
    args = parser.parse_args(argv)
    try:
        outputs, notes = build()
    except GenerationError as exc:
        print(f"생성 실패: {exc}", file=sys.stderr)
        return 1
    for note in notes:
        print(note)
    if args.check:
        stale = [p for p, text in outputs.items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
        for path in stale:
            print(f"생성물이 다시 만든 결과와 다릅니다: {path.relative_to(ROOT)}", file=sys.stderr)
        return 1 if stale else 0
    for path, text in outputs.items():
        path.write_text(text, encoding="utf-8")
        print(f"썼음: {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
