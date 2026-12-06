# AGENTS.md — pysaju

사주팔자(四柱八字)·음양력 변환·24절기·십신·지장간·12운성·12신살·신살·납음오행·오행 분포·일간 강약·격국·용신·합충형파해·대운·세운·월운·일운·일진·삼재·공망을 계산하는 순수 파이썬 라이브러리.
런타임 의존성 0, 공개 PyPI 로 배포합니다.

**독립 구현입니다.** 계산의 근거는 공개 1차 자료와 우리가 직접 짠 천문 계산뿐입니다.

- 음력: 한국천문연구원(KASI) 천문우주지식정보의 음양력 자료(1391~2050) + 천문 계산(그 뒤 ~2100)
- 절기: VSOP87D 지구 급수(표 생성은 IMCCE 배포 전체 급수, 런타임 즉석 계산은 Meeus 부록 III 축약판)·
  IAU 2000 세차율 보정(IERS Conventions 2010)·IAU 1980 장동·광행차·ΔT(1962년~ IERS·USNO 관측값, 그 밖은 Espenak & Meeus)
- 한국 시계 이력: IANA tz database(Asia/Seoul)

이 문서가 **모든 코딩 에이전트의 단일 규범**입니다. Codex 와 Claude Code 가 각자의
진입점에서 이 파일로 수렴합니다 (`.agents/README.md` 참조).

---

## 1. 출처 — 다른 구현을 가져오지 않습니다

- 다른 사주·만세력 라이브러리의 **코드·데이터 표·테스트 기대값·설명 문장**을 가져오지 마세요.
  표는 1차 자료와 우리 계산에서 생성기로 만들고(§4), 검증은 독립 출처와 맞대서 합니다(§6).
- 다른 구현의 **이름·저장소 주소·패키지 이름·소유자 계정**을 저장소 어디에도 적지 마세요 —
  소스·문서·README·`pyproject.toml`, 파일·브랜치 이름, 커밋 메시지, PR, 릴리스 노트, 배포물
  메타데이터까지입니다.
- 금지 토큰 목록은 저장소에 적지 않습니다(적는 순간 언급이 됩니다). `scripts/check_provenance.py`
  가 로컬에서는 gitignore 된 `.upstream/` 의 git remote·`package.json` 에서, CI 에서는 시크릿
  `PROVENANCE_DENYLIST` 에서 목록을 유도합니다. `.upstream/` 은 이 검사의 토큰 출처로만 쓰고,
  그 안의 코드·데이터를 읽어 구현에 쓰지 않습니다. **커밋·PR 전에 반드시 돌리세요.**
- 이름을 적어도 되는 것: 분야의 일반명사(사주, 만세력, 절기, 대운, 진태양시 …)와 1차 자료·
  문헌·검증 도구 — KASI, IANA tz database, Jean Meeus *Astronomical Algorithms*, VSOP87,
  Espenak & Meeus 의 ΔT, IERS·USNO(관측 ΔT), KASI 역서, 교차검증 도구 `lunar_python`.
- README·독스트링·에러 메시지는 우리 말로 씁니다.

---

## 2. 명령

`uv` 로만 실행합니다. `pip` 이나 맨몸 `python` 을 쓰지 마세요.

```bash
uv sync --all-groups                 # 환경 구성
uv run ruff format                   # 포매팅 (검사 전에 먼저)
uv run ruff check --fix              # 린트
uv run ty check                      # 타입 검사
uv run pytest                        # 테스트 + 커버리지 게이트
uv run python scripts/check_provenance.py   # 출처 검사 (§1)
uv build                             # 배포 아티팩트
```

데이터 표를 다룰 때만:

```bash
uv run python scripts/generate_tables.py           # 표 네 개 다시 만들기 (네트워크 없음)
uv run python scripts/generate_tables.py --check   # 커밋된 표와 같은지 확인 (테스트가 돌림)
uv run python scripts/fetch_kasi.py --check        # KASI 자료가 바뀌었는지 확인 (네트워크)
uv run python scripts/fetch_delta_t.py --check     # 관측 ΔT 가 스냅샷과 같은지 확인 (네트워크)
uv run python scripts/fetch_kasi_almanac.py --check  # KASI 역서 절입 시각이 바뀌었는지 확인 (네트워크)
```

**작업을 끝내기 전에 앞의 다섯 개를 전부 통과시키세요.** 하나라도 실패하면 끝난 게
아닙니다. 실패를 우회(`# noqa`, `# type: ignore`, `--no-cov`, 기대값을 구현 출력에 맞춰 고치기)
하지 말고 원인을 고치세요. 정말 우회가 맞다면 **왜** 인지 같은 줄에 적으세요.

---

## 3. 아키텍처

I/O 가 없는 순수 계산 라이브러리입니다(런타임에 네트워크·파일·시스템 시간대를 쓰지 않음).
계층은 **한 방향으로만** 의존합니다 — 화살표를 거스르는 import 를 추가하지 마세요.

```
__init__.py           공개 API 재수출(__all__) — 로직 없음
   │
saju.py               calculate_four_pillars · four_pillars_to_string
   │
features/             ten_gods · hidden_stems · twelve_stages · relations · twelve_spirits · spirits · nayin · strength · gyeokguk · yongsin · void_branches · luck_pillars · yearly_monthly_luck · daily_luck · three_disasters
   │
pillars.py            네 기둥(연·월·일·시)
   │
   ├── solar_time/    civil · true_solar_time · _kst_table(생성물)   (기록 시각 → UTC 순간·출생지 시각)
   ├── lunar/         convert · calendar_table · _table(생성물) · _rules(생성·검증 전용)
   └── astro/         ephemeris · _vsop87 · solar_terms · sun · _terms_table·_delta_t_table(생성물) · _moon(생성·검증 전용)
   │
elements.py · ganji.py      오행·음양 조회, 60갑자 산술
   │
models/               불변 결과 모델(frozen dataclass)
   │
_validation.py        입력 검증 헬퍼
   │
constants.py · options.py · exceptions.py · _compat.py
                      ← 누구나 의존 가능, 아무에게도(표준 라이브러리 외) 의존 안 함
```

- `solar_time` 은 `astro`(균시차)를 import 할 수 있습니다. 반대는 안 됩니다. `lunar` 와 `astro`
  사이에서는 `lunar/_rules.py`(생성·검증 전용)만 `astro` 를 씁니다.
- `calendar`·`time` 은 표준 라이브러리와 겹치므로 서브패키지 이름으로 쓰지 않습니다(그래서
  `lunar/`·`solar_time/`). ruff `A005` 가 막습니다.

### 지켜야 할 규칙

1. **모델은 불변 + 완성 상태.** 결과는 전부 `@dataclass(frozen=True, slots=True)` 입니다.
   만든 뒤 필드를 채우는 코드(`obj.x = ...`, `object.__setattr__`)는 금지. 파생값(오행·음양·
   한자 문자열)은 `@property` 로 계산하거나 생성 전에 계산해 넘기세요.
2. **컬렉션 필드는 `tuple`.** `list` 를 돌려주면 호출자가 결과를 바꿀 수 있습니다.
3. **`Enum` 대신 `Final` 문자열 상수 + `Literal` 별칭** (`options.py`). `str` 혼합 `Enum` 은
   파이썬 버전마다 `str()` 결과가 달라 출력 문자열이 조용히 바뀝니다.
4. **생성물은 손으로 고치지 않습니다** — §4.
5. **공개 API 는 `__init__.py` 의 `__all__` 이 정의합니다.** 내부 모듈(`_` 접두사)이나
   서브패키지 경로를 문서에서 import 하게 하지 마세요.
6. **캐시는 모듈 수준 `functools.cache` 로**, 그리고 입력 검증을 **마친 뒤에** 캐시된 함수를
   부르세요. `functools.cache` 는 `2000` 과 `2000.0` 을 같은 키로 보므로, 검증 전에 캐시하면
   `float` 가 캐시를 타고 검증을 건너뜁니다.

---

## 4. 데이터와 정확도 — 가장 위험한 부분

사주는 경계값(절입 1분, 자정, 자시 23시, 초하루)에서 결과가 뒤집히는 도메인이라, 작은 오차가
에러가 아니라 **조용히 틀린 사주**로 나타납니다.

### 4.1 생성물 네 개

런타임은 아래 표만 읽고, 무거운 계산(절입 1만 2천 개, 합삭)은 생성 때 한 번만 합니다.

| 생성물 | 내용 | 근거 |
| --- | --- | --- |
| `lunar/_table.py` | 음력 1391~2100년, 해마다 (1월 1일 율리우스 적일, 윤달, 달 길이 비트) | `data/kasi/lunar_months.csv`(KASI, 음력 2050-11 까지) + `lunar/_rules.py`(그 뒤, UTC+9) |
| `astro/_terms_table.py` | 1800~2300년 절입 시각(분, UTC) | `astro/ephemeris.py` + `data/vsop87/VSOP87D.ear`(전체 급수) |
| `solar_time/_kst_table.py` | 한국 시계의 UTC 오프셋 전이 | 파이썬 `zoneinfo` 의 IANA Asia/Seoul |
| `astro/_delta_t_table.py` | 관측 ΔT, 1962년 ~ 스냅샷 마지막 날 (연 1회) | `data/delta_t/observed.csv`(IERS EOP C04·USNO) |

- 헤더에 "자동 생성 — 직접 수정 금지" 와 생성 명령, 체크섬이 있어야 하고 `tests/test_tables.py`
  가 체크섬과 `generate_tables.py --check` 로 고정합니다.
- **생성기는 자기 검증을 통과해야만 씁니다.** KASI 와 천문 계산이 겹치는 1912~2050년에서 한
  달이라도 다르면 실패합니다. 이 검사를 끄거나 범위를 줄여 통과시키지 마세요 — 계산 엔진이나
  규칙이 틀렸다는 신호입니다.
- KASI 자료 자체는 `scripts/fetch_kasi.py` 로만 받습니다. 손으로 고치지 마세요. 이용 조건(공공누리
  표시 없음)을 확인할 때까지 `data/kasi/` 의 CSV 는 **커밋하지 않습니다**(gitignore). 그래서 KASI 대조
  테스트와 `generate_tables.py --check` 는 자료를 받은 로컬에서만 돌고 CI 에서는 건너뜁니다 — 생성물을
  바꾸는 변경은 로컬에서 자료를 받아 확인하세요. KASI 응답의
  "그 달 날수" 칸이 1597년 8·9월에서 시작일과 어긋나는데, KASI 의 날짜 변환과 맞는 시작일 쪽을
  따릅니다(생성기 주석).
- **ΔT 스냅샷**(`data/delta_t/observed.csv`)은 `scripts/fetch_delta_t.py` 로만 받습니다. 런타임과
  생성기가 같은 `_delta_t_table.py` 를 읽습니다. 마지막 관측 뒤의 ΔT 는 마지막 관측의 값·기울기(최근
  10년 평균)에서 2150년 장기 포물선의 값·기울기로 잇는 3차 곡선이라는 가정이라, **스냅샷을 갱신하면 그 뒤의 절입·음력이 다시 움직입니다.**
  갱신은 릴리스 단위로 의도해서만 하고, 바뀐 절입·달 개수와 첫 사례를 보고하세요. 특히 음력 2096년
  11·12월은 2097년 합삭이 한국 자정 1초 안쪽이라 스냅샷마다 초하루가 01-13 과 01-14 를 오갈 수 있으니,
  **릴리스 노트에 불확실한 달(표 머리말 목록)이 바뀌었는지 매번 적습니다**.

### 4.2 결정성

- 절입 표는 반올림 전 값이 30초 경계에서 최소 0.5 ms 떨어져 있어, 플랫폼의 부동소수점(libm)
  차이(마이크로초 이하)로 표가 바뀌지 않습니다. 생성기를 고쳐 이 여유가 줄면 헤더와 보고에 남기세요.
- "분 단위" 는 반올림 단위이지 정확도가 아닙니다. 반올림 전 값은 독립 구현과 몇 초 다르므로 30초 경계
  근처 절입은 계산마다 1분 갈립니다. 문서에 "분 단위로 정확하다" 고 쓰지 마세요.
- 음력의 천문 계산 구간(2050-12 ~ 2100)에서 날짜 경계를 ±2분 흔들면 바뀌는 달을 생성기가 찾아 표 머리말에
  적습니다(합삭이 자정에 붙은 경우). 목록이 바뀌면 보고하세요.
- 런타임의 즉석 계산(1800 이전·2300 이후 절기, 균시차)은 플랫폼에 따라 마지막 비트가 다를 수
  있습니다. 그래서 분 단위 결과를 표로 고정한 범위(1800~2300)만 사주 입력으로 받습니다.

### 4.3 천문 계산을 고칠 때

- 공식은 출처(Meeus 의 장·식 번호, Espenak & Meeus 의 구간, IERS Conventions 의 절)를 독스트링에 적고, 상수·계수는
  출처의 자릿수 그대로 둡니다.
- 고친 뒤에는 `tests/test_ephemeris.py`(Meeus 풀이 예제), `tests/test_crossvalidation.py`
  (`lunar_python` 과 절입 90초·1900~2015년 40초 이내, 반올림 전 1900~2015년 6초·1800년대와 2000년대의 평균
  차이 차 ±6초 이내), 생성기의 KASI 대조가 모두 통과해야 합니다. 표가 바뀌었다면
  **바뀐 절입·달 개수와 첫 사례**를 보고하세요 — 같은 생년월일시에 다른 사주가 나오는 변경입니다.

---

## 5. Python 규약

- **최소 버전 3.11.** `requires-python`·`_compat.MIN_PYTHON`·classifier·CI 매트릭스를
  함께 맞춥니다(`tests/test_packaging.py` 가 강제). 3.11 에 없는 문법(`type` 문,
  3.12 제네릭, `@override`)을 쓰지 마세요.
- **런타임 의존성 0.** `dependencies = []` 를 유지합니다. 검증 도구(`lunar_python`,
  Windows 용 `tzdata`)는 dev 그룹에만. `actionlint-py` 는 wheel 이 없어 설치마다 GitHub 에서 바이너리를 받으므로
  따로 `workflows` 그룹에 두고(`default-groups` 라 로컬 `uv sync` 에는 들어감), 테스트·릴리스 게이트 잡은
  `--no-group workflows` 로 빼서 그 다운로드가 실패해도 깨지지 않게 합니다. 이 동기화 뒤의 `uv run` 은 반드시
  `--no-sync` 를 붙입니다 — 없으면 `uv run` 이 기본 그룹을 다시 동기화해 actionlint-py 를 되살립니다(`tests/test_packaging.py` 가 강제).
- **모든 모듈은 `from __future__ import annotations` 로 시작.**
- **공개 함수·메서드는 전부 타입 힌트.** `Any` 는 쓰지 않습니다(입력 검증 헬퍼의
  `object` 인자로 충분합니다).
- **입력 검증**: 타입이 틀리면 `TypeError`(정수 자리는 `int` 만, `bool`·`float` 거부, 문자열 자리는 `str` 만), 값이
  안 되면 `InvalidInputError`(`ValueError` 하위). `_validation.py` 의 헬퍼를 쓰세요. 새 선택 옵션이면 문자열이 아닌 값은
  `TypeError`, 모르는 문자열은 `InvalidInputError` — 헬퍼가 이미 그렇게 나눕니다.
- **시각**: 공개 경계는 시간대가 붙은 `datetime`(naive 는 `TypeError`). 내부는 UTC 초(정수)와
  율리우스일(소수)을 쓰고, 날짜는 율리우스 적일(`date.toordinal() + 1721425`)로 셉니다.
- **텍스트 파일 I/O 는 `encoding="utf-8"` 명시** — `tests/test_style.py` 가 AST 로 강제.
- **유닉스 초 → `datetime` 에 `fromtimestamp` 를 쓰지 않습니다.** 윈도우는 1970년 이전(음수)에서 `OSError` 를
  냅니다. 기준 시각 + `timedelta` 로 만드세요(테스트는 `tests/clock.py` 의 `from_unix`). `tests/test_style.py` 가 강제.
- **줄바꿈은 LF** — `.gitattributes` 가 모든 플랫폼에서 LF 로 체크아웃시킵니다(LICENSE·생성물 체크섬이 윈도우에서도 같도록).
- **주석은 "무엇"이 아니라 "왜".** 천문 상수·관례(자시 시작, 반올림 방향)를 고른 이유를 남기세요.
- **문서화 문자열은 한국어**, 코드 식별자는 영어.
- 설정은 `pyproject.toml` 안에만. 줄 길이 120, 포매터가 결정. `ruff format` →
  `ruff check --fix` → `ty check` 순서. 규칙은 통째로 끄지 말고 `per-file-ignores` 로.

---

## 6. 테스트 — 강제 규약

### 6.1 제어 흐름 금지

**테스트 함수 안에 `if` / `for` / `while` 문을 쓰지 마세요.** `tests/test_style.py` 가
AST 로 강제합니다.

- 케이스가 여러 개면 → `@pytest.mark.parametrize`
- 대량 대조(KASI 8천여 달 등)면 → 컴프리헨션으로 **불일치 목록을 만들어 빈 리스트와 비교**.
  반복이 필요한 준비 코드는 테스트 밖의 헬퍼 함수로 뺍니다.

```python
def test_every_kasi_month_start_converts_to_lunar_first_day() -> None:
    # when
    mismatches = [
        (m, ours)
        for m in kasi_months()
        if (ours := solar_to_lunar(*m.first_day.timetuple()[:3])) != LunarDate(m.lunar_year, m.month, 1, m.leap)
    ]

    # then
    assert mismatches == []
```

### 6.2 Given–When–Then

`# when` 과 `# then` 은 필수, `# given` 은 준비 코드가 있을 때만, 실행과 검증이 한
덩어리면 `# when & then`. 순서는 given → when → then. 단계 주석은 **그 줄에 그것만** 씁니다
(설명은 다음 줄에). `tests/test_style.py` 가 강제합니다.

### 6.3 커버리지 90% 하한

`pytest` 가 `--cov-fail-under=90` (branch 포함)으로 돕니다. 게이트를 낮추거나 우회하지
마세요.

### 6.4 기대값은 독립 출처에서

**기대값을 우리 구현을 돌려서 얻지 마세요** — 그건 테스트가 아니라 스냅샷입니다. 기대값의
출처는 다음뿐입니다.

| 출처 | 파일 | 무엇을 |
| --- | --- | --- |
| **KASI 자료** | `tests/test_lunar_calendar.py`, `tests/test_daily_luck.py` (`tests/kasi.py`) | 음력 달 전수(양방향 변환·달 길이·윤달·일진, `get_day_pillar` 의 일진 포함), 천문 규칙의 KASI 재현. 자료는 커밋하지 않으므로 받은 로컬에서만 돕니다 |
| **문헌의 풀이 예제** | `tests/test_ephemeris.py` | Meeus 의 지구 위치·겉보기 황경·장동·균시차·합삭, ΔT 기준값 |
| **IANA tz database** | `tests/test_civil_time.py`, `tests/test_daily_luck.py` | 한국 벽시계 → UTC (서머타임 건너뜀·겹침 포함), 생성물의 전이 28개가 `zoneinfo` 의 오프셋이 바뀌는 바로 그 초인지(앞 초는 이전, 그 초부터 새 오프셋), 서머타임 시기 0시대 기록의 일주가 전날 일진이 되는 경우(1987-05-20 00:30) |
| **규칙·산술** | `tests/test_solar_terms.py`, `tests/test_saju.py`, `tests/test_yearly_monthly_luck.py`, `tests/test_daily_luck.py` | 오호둔·오자둔·육갑공망·십신표(세운·월운·일운 간지와 십신 포함, 일진은 하루 한 칸·60일 주기, 세운은 공표값 1984 갑자·2026 병오와 60년 주기), 교운 순간(사흘 = 365.2425일 비례, 0.5초 반올림)과 대운 연결의 교운 ±1초 경계, 지장간표(`docs/four-pillars.md` 의 문헌 대조), 12운성(문헌의 장생지·사지·녹지와 십이궁 순서로 옮긴 10×12 표, 음양동생·수토동법은 행 대응 규칙), 절입 경계 ±1초, 경도 1°=4분 |
| **규칙·KASI 역서·IANA(생시 미상)** | `tests/test_unknown_birth_time.py` | 생시를 모를 때의 삼주: 간지 산술(연주·오호둔·일진 60일 주기)로 따진 세 기둥과 오행 분포(1987-03-08 목 2·화 2·토 1·금 0·수 1, 같은 날 0시 신약·12시 신강), KASI 역서의 절입(2021 입춘 2월 3일 23:59 → 그날 연주·월주 오류·다음 날 신축·경인, 2025 경칩 3월 5일 월주 오류, 2025 춘분은 월주 그대로), 절기 표에서 0시 정각에 드는 절 둘(2141 청명·2286 경칩 — 전제를 테스트 안에서 확인, ΔT 스냅샷 갱신 때 다시 찾음), IANA 서머타임(1987-05-20·10-11 일주 오류, 05-10 건너뜀은 정상, 하루 길이 23·25시간)과 1946~1990년 하루하루를 `zoneinfo` 와 `get_solar_term` 으로 다시 따진 판정과의 전수 일치. 정해진 시각과 맞댈 때는 시주에 기대지 않는 칸만 비교 |
| **문헌의 관계표** | `tests/test_relations.py` | 합·충·형·파·해: 「삼명통회」·「오행대의」·「육임대전」·「연해자평」 에서 한글로 옮긴 표(`docs/four-pillars.md` 의 "관계표의 근거 문헌" — 우리 `pysaju.constants` 의 번호 표와 따로 적음. **육합의 합화 오행 다섯(자축 토·인해 목·묘술 화·진유 금·사신 수)은 문헌이 아니라 통설에서 온 값이고 오미는 오행 없음(`None`)**)와 간지 산술(천간합 차 5, 천간충 차 6·무기 제외, 충 차 6, 육합 번호 합 ≡ 1 mod 12, 삼합 차 4, 방합 한 계절의 연속 세 지지), 손으로 따진 원국(1987-03-08 07:40)과 `extra` 사례, 반합 억제·세 글자 형·관법 옵션 |
| **문헌의 신살표** | `tests/test_twelve_spirits.py` | 12신살: 「삼명통회」 권2·권3 과 「오행정기」 권20·24·28 에서 한글로 옮긴 4×12 표(`docs/four-pillars.md` 의 "12신살의 근거 문헌" — 우리 `THREE_COMBINATIONS` 와 따로 적음), 문헌이 적은 거리(겁살 앞 1·2·6·7진, 겁살 뒤 2진, 역마 뒤 1·2진, 역마 앞 1진), 삼합 신살 넷(역마·연살·화개·장성)의 표, 손으로 따진 원국(1987-03-08 07:40, 연지·일지 기준), 삼합 오행 양간의 12운성과 나란함. 지살·연살·월살 세 자리는 「격치총서」 제10책 「馬前神殺」(영인본 PDF 32쪽)의 신자진생 순서(인에서 역마를 시작해 순행)에서 독립적으로 얻은 값으로 고정 — **직접 뒷받침하는 범위는 연지 기준의 신자진 예**이고 일지 기준의 근거가 아님. 「오행정기」 의 地殺 은 겁살 앞 5진(우리 월살 자리)이라 고전 사이에서 갈림. `lunar_python` 에 원국 12신살이 없어 독립 구현 대조 없음 |
| **문헌의 신살표(신살)** | `tests/test_spirits.py` | 괴강·천을귀인·양인·월덕·문창: 「삼명통회」 권3·권6, 「성학대성」 권1, 「연해자평」, 「오행정기」 권13, 「고금도서집성」 예술전 권557 에서 한글로 옮긴 표(`docs/four-pillars.md` 의 "신살의 근거 문헌" — 우리 `pysaju.constants` 의 번호 표와 따로 적음)로 일주 60 × 월주 60 × 시주 12 원국(연주는 60갑자를 돌림)을 옵션 여덟 조합마다 전수 대조, 문헌이 이름 붙인 일귀(정유·정해·계사·계묘)·일인(병오·무오·임자)과 괴강 네 일주(「獨除甲干」), 월덕의 「從寅上起丙甲壬庚」 순환, 양간 양인 = 12운성 제왕, 손으로 따진 원국(1987-12-09 03:30 다섯 신살, 음력 2020 윤4월 15일 괴강과 경 귀인 이문, 1987-03-08 07:40 없음). **월덕 사유축월은 경**(간체 전사본의 癸 는 따르지 않음), **문창 신(辛)은 술**(통용 표의 자는 근거를 찾지 못한 통설로 `literary_xin="rat"` 옵션에만 둠). `lunar_python` 의 신살 목록은 판본을 알 수 없어 대조하지 않음 |
| **문헌의 삼재법·사서의 일진** | `tests/test_three_disasters.py`, `tests/test_daily_luck.py` | 삼재: 「동국세시기」 정월 원일 조의 삼재법 네 구절(「三災法巳酉丑生亥子丑年 …」)을 한글로 옮긴 표(`docs/four-pillars.md` 의 "삼재의 근거 문헌" — 우리 `THREE_COMBINATIONS` 와 따로 적음), 「生年隔九而入三災」(세 해 뒤 아홉 해 쉼)와 12년 주기, 「숙종실록」 숙종 27년(1701 신사) 9월 28일의 「今年己亥生有三災」 → 들삼재, 연지 기준 12신살 역마·육해·화개와 나란함. 세 해의 이름(들·눌·날삼재)은 「한국민족문화대백과사전」·「조선왕조실록사전」. 일진: 「조선왕조실록」 기사 머리의 일진 셋(세종 28년 9월 29일 갑오, 숙종 27년 9월 28일 임자, 고종 32년 11월 15일 신해 — 음력 날짜를 `lunar_to_solar` 로 바꿔 대조). `lunar_python` 에 삼재가 없어 독립 구현 대조 없음 |
| **문헌의 납음표·독립 구현** | `tests/test_nayin.py`, `tests/test_crossvalidation.py` | 납음오행: 60갑자 서른 쌍의 이름을 우리 `NAYIN` 과 따로 한글 쌍으로 적은 표, 이름 마지막 글자와 오행수 암산법(통용 검산법)으로 오행 60개 검산, 60갑자 주기, `lunar_python` 의 60갑자 납음 한자와 번체·간체 변환 뒤 전수 일치. **이름 서른은 「삼명통회」 권1 영인본 한 판과 대조 — 갑신·을유만 井泉水 이문**(`docs/four-pillars.md` 의 "납음오행") |
| **규칙의 정의·현대 문헌** | `tests/test_strength.py` | 오행 분포·통근·투출·일간 강약: 상생(목→화→토→금→수→목)에서 "일간을 돕는 오행"(같은 오행·일간을 생하는 오행)의 정의로 일간 10 × 월지 12(득령)·일지 12(득지) 전수, 손으로 따진 원국(1987-03-08 07:40·1987-12-09 03:30·1992-10-24 05:30)의 분포·통근·투출·강약, 두 방법이 갈리는 사례 둘(득령·득지 없음/있음), 실제 원국 2003-10-30 16:15(통근은 있으나 표면 강약은 신약). 득령·득지·득세의 정의는 이영은(2026) 2.1절(인쇄면 111, 김만태 2022:386 **간접 인용**)과 같고, `"gains"` 의 「둘 이상」 은 聚賢館 삼심법과 분류 비율만 같으며(득실의 정의는 다름), `"majority"`·오행 개수는 이 라이브러리의 정책. 통근의 중요성은 「자평진전」 論十干有得時不旺失時不弱(영인본 PDF 21쪽 직접 읽음)·「적천수천미」 衰旺. `lunar_python` 에 강약 판정이 없어 독립 구현 대조 없음 |
| **규칙의 정의(격국)** | `tests/test_gyeokguk.py` | 격국: 십간록(갑 인·을 묘·병·무 사·정·기 오·경 신·신 유·임 해·계 자)과 양인(건록 앞 한 칸)을 우리 상수와 따로 글자로 적은 표, 일간 10 × 월지 12 전수(투출 없는 원국에서 정기의 십신·건록·양인·월겁), 투출 우선·정기 우선·비견 투출 무시의 손으로 따진 원국. 「자평진전」 영인본(論雜氣如何取用 PDF 41쪽의 「透乙則用月刦」·「一透則一用，兼透則兼用」, 論陽刃 PDF 86쪽의 「祿前一位，惟六陽有之」)을 직접 읽어 갑진월의 무·계·을 단독 투출(인위적 fixture)과 실제 원국 1995-04-13 06:00 을 회귀 테스트로 고정. 진·술·축·미월 전체·비견까지의 확장은 해석(B), 정기·중기·여기 대표 순서는 정책(C), 복수 투출은 `candidates` 로 모두 보존. 나머지는 통용 해설(「專求月令」·「木生寅卯 … 另取用神」 은 간체 2차 인용)(`docs/four-pillars.md` 의 "격국"). `lunar_python` 에 격국이 없어 독립 구현 대조 없음 |
| **독립 기대값·문헌 첫 대목** | `tests/test_yongsin.py`, `tests/yongsin_expectations.py`, `tests/yongsin_quotes.py` | 용신: 「궁통보감」(欄江網, 위키문헌 oldid 2294674) 일간 10 × 월 12 칸의 **본문 전체를 읽고 프로덕션 상수를 보지 않고** 먼저 도출한 120칸 기대값(결정한 문장·이유·계절 개요 표시·판단/순서 불확실 표지)과 상수의 전수 대조 — 이 대조로 12칸의 어긋남을 찾아 고침(癸 酉월은 상수에서 丙이 빠진 데이터 실수, 정화 酉·子월은 빈 칸이 아님). 첫 대목 120개로 순서·첫 천간, 보조로만 나온 천간 43칸이 표에 없는지, 문서 표와 상수의 일치를 검사. 억부용신은 상생·상극을 따로 적은 정의로 일간 10 × 신강·신약과 `method` 보존, 실제 원국 2003-10-30 16:15. **기대값은 문헌이 준 정답이 아니라 명시한 추출 정책의 독립 적용 결과**이고 한 판만 읽었음(`docs/four-pillars.md` 의 "용신"). `lunar_python` 에 용신이 없어 독립 구현 대조 없음 |
| **KASI 역서** | `tests/test_solar_terms.py` (`tests/kasi.py`) | 2018~2027년판 24기 표 240개: 전부 1분 이내, 분 단위 불일치 4% 이하(예외 목록 없이). 이용 조건을 확인할 때까지 자료는 커밋하지 않고 로컬에만 둡니다 — 없으면 건너뜁니다 |
| **IERS·USNO 관측 ΔT** | `tests/test_ephemeris.py` | USNO 월별 ΔT 와 0.1초 이내 |
| **독립 구현** | `tests/test_crossvalidation.py` | `lunar_python` 과 네 기둥(일·시주 불일치 0, 연·월주 ≥98%), 대운(방향·간지 불일치 0, 시작 시점 두 시진 안), 절입 90초(1900~2015년 40초) 이내, 반올림 전 절입 6초(1900~2015년)와 세차율 점검(1800년대−2000년대 평균 차 ±6초), 음력 ≥95%, 지장간(정기 12지지 일치, 축·인·진·사·미·신·술 구성 일치, 나머지 차이는 자·묘·오·유의 여기와 해의 무토 — 문헌 표에서 적은 기대값), 12운성(기본 관법만: `lunar_python` 의 여덟 글자를 넣어 네 지지 불일치 0, 천간×지지 120쌍을 모두 지남), 교운 순간(`getStartSolar` 와 20일 안 — 달력 연도·세는나이 단위라 대운 연결은 그대로 맞대지 않음), 세운·월운 간지(불일치 0), 일진(1900~2099년 이레 간격 10,436일 불일치 0), 합·충 짝(천간합·천간충·육합·충의 글자 쌍 불일치 0 — 합화 오행과 삼합·형·파·해는 `lunar_python` 에 없음) |
| **손으로 따진 원국·KASI(구조 변환)** | `tests/test_serialization.py` | JSON 직렬화: 손으로 따진 원국(1987-03-08 07:40 정묘·계묘·병진·임진, 공망 자·축, 정인격)과 KASI 의 음력(1987년 2월 9일)·역서 절입(2025 춘분 한국 18:01 = UTC 09:01)을 JSON 쪽 값으로 적은 기대값, 키 목록은 `docs/reference.md` 의 필드 순서를 따로 적은 것. 세 기둥 결과의 키·순서가 네 기둥 결과와 같은지, 판정 보류 자리가 `null` 인지, 문자열로 적은 뒤 다시 읽어 같은지 |
| **생성물 고정** | `tests/test_tables.py` | 체크섬, 생성기 재실행 결과와 대조 |

`data/` 가 없는 환경(sdist)에서는 KASI 자료를 쓰는 테스트가 건너뜁니다. 테스트 이름은 행동을
말해야 합니다(`test_year_pillar_switches_at_the_lichun_minute`).

---

## 7. CI/CD · PyPI

- **브랜치 모델** — 작업 PR 은 `develop` 으로, 릴리스 PR(`develop` → `main`)만 `main` 으로.
  태그는 `main` 에서 밉니다.
- **CI** (`.github/workflows/ci.yml`) — 린트·타입, Python 3.11–3.15 테스트(Linux·macOS·Windows),
  빌드·설치 확인(wheel 을 새 venv 에 깔아 `import pysaju`), 출처 검사(`PROVENANCE_DENYLIST`
  시크릿; 시크릿이 없으면 실패 — 조용히 건너뛰지 않습니다). `ci-ok` 하나를 필수 체크로 둡니다.
  예외는 포크에서 온 PR 하나입니다 — GitHub 가 시크릿을 넘기지 않아 출처 검사를 돌릴 수 없으므로 그 잡만 건너뛰고
  `ci-ok` 가 경고를 남깁니다. **그런 PR 은 머지 전에 메인테이너가 로컬에서 출처 검사를 돌립니다**(`CONTRIBUTING.md`).
  머지 뒤 `develop` 의 CI 가 다시 검사하지만, 그때는 이미 이력에 들어간 뒤입니다.
- **Release** (`.github/workflows/release.yml`) — `v*` 태그에서 동작. 태그와 패키지 버전
  대조 → 전 버전 게이트 → 출처 검사(**sdist·wheel 내용과 메타데이터까지**) → PyPI
  **Trusted Publishing**(OIDC, `pypi` environment, API 토큰 없음). `workflow_dispatch` 는
  TestPyPI 로 올리는 리허설입니다. 절차는 `release` 스킬.
- **버전은 git 태그가 유일한 출처** (hatch-vcs). `pyproject.toml`·`__init__.py` 어디에도
  숫자를 적지 마세요. 계산 값이 바뀌는 수정(생성물 변경 포함)은 **minor** 이상입니다.
- PyPI 업로드는 되돌릴 수 없습니다(같은 버전 번호는 삭제 후에도 재사용 불가). 그래서 첫
  공개 전에 반드시 TestPyPI 리허설을 거칩니다.
- **Site** (`.github/workflows/site.yml`) — `site/`·`README.md`·`docs/`·`assets/` 가 바뀌면 사이트를 빌드하고
  내부 링크·앵커를 검사합니다(경로 필터라 필수 체크 아님). 배포는 Cloudflare Workers Builds 가 하므로 저장소에
  자격 증명이 없습니다. 사이트 페이지는 `README.md`·`docs/` 에서 만들어지니 `site/` 에서 고치지 마세요. 절차는
  `docs/site.md`.
- 워크플로를 고쳤으면 `uv run actionlint .github/workflows/*.yml`.

---

## 8. 작업 흐름

1. 고치기 전에 **읽으세요** — 우리 코드와, 천문 계산을 건드린다면 해당 공식의 출처를.
2. 요청받은 범위만 하세요. 계산 값이 바뀌는 변경과 구조 정리를 한 변경에 섞지 마세요 — 어느
   쪽이 사주를 바꿨는지 가를 수 없습니다.
3. **바꾼 것을 설명하는 문서를 같은 변경에서 전부 고칩니다**(`docs-sync` 스킬의 "바꾼 것 → 고칠 문서" 표).
   예외 없이 매번입니다 — 코드·자료·생성물·설정·규범 어느 것을 바꿨든 표를 한 번 걷고, 문서의 숫자는
   바꾼 뒤의 코드로 다시 잽니다. "문서는 나중에" 는 없습니다.
4. 게이트 다섯 개 전부 통과(`verify` 스킬).
5. 무엇을 바꿨고 무엇을 검증했는지 사실대로 보고하세요. 불일치는 개수와 첫 사례를 그대로
   말하세요.

### 커밋 · PR · 브랜치 이름

`<PREFIX>: <요약>` — `ADD:` · `FIX:` · `REF:` · `DEL:` · `DOCS:` · `UPT:`. 브랜치는
`<접두사 소문자>/<요약-kebab>`, `develop` 에서 따서 `develop` 으로. 세부는 `commit` 스킬.
**커밋 메시지에도 §1 이 적용됩니다.**

### 하지 말 것

- 다른 구현의 코드·데이터·테스트 기대값·문장을 가져오거나, 그 이름·주소를 적기 (§1).
- `.upstream/` 의 파일을 수정·커밋하거나 구현에 쓰기.
- 생성물·KASI 자료를 손으로 고치기, 생성기의 KASI 대조를 약하게 만들기 (§4).
- 기대값을 구현 출력에 맞춰 고치기, 불일치를 걸러내 테스트를 통과시키기 (§6.4).
- 커버리지 게이트나 린트 규칙 낮추기.
- 검증 없이 "끝났습니다" 라고 보고하기.
- 문서를 다음 변경으로 미루기, 앞 문서의 숫자를 다시 재지 않고 옮겨 적기 (§8 의 3).
