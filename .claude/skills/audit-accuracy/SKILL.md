---
name: audit-accuracy
description: pysaju 의 계산 정확도·데이터 무결성을 감사합니다(읽기 전용). astro/·lunar/·solar_time/·pillars.py·features/ 같은 수치 코드, 생성기(scripts/generate_tables.py)·생성물·KASI 자료를 건드린 뒤, 또는 계산 결과가 다르다는 제보를 조사할 때 사용하세요.
---

# 정확도 감사

**읽기 전용입니다.** 코드를 고치지 말고 문제를 보고하세요. 기준은 `AGENTS.md` §4·§6.4 입니다
— 먼저 읽으세요.

입력: 바뀐 파일 목록. 없으면 `git diff --name-only` 로 찾습니다.

## 1. 기계 검사

```bash
uv run pytest tests/test_ephemeris.py tests/test_solar_terms.py tests/test_lunar_calendar.py \
  tests/test_civil_time.py tests/test_saju.py tests/test_tables.py tests/test_crossvalidation.py \
  -q --no-header -p no:cacheprovider --cov-fail-under=0
uv run python scripts/generate_tables.py --check
```

(`--cov-fail-under=0` 은 일부만 돌리기 때문입니다. 전체 게이트는 `verify` 가 봅니다.)
실패하면 실패한 테스트와 **불일치 개수·첫 사례 3개**를 그대로 보고합니다. 원인 추정은 그다음입니다.

## 2. 천문 계산 (`astro/`)

- [ ] 공식마다 출처(Meeus 의 장·식 번호, VSOP87, IERS Conventions 의 절, Espenak & Meeus 의 구간)가 독스트링에 있고,
      계수·상수가 출처의 자릿수 그대로인가.
- [ ] 시간 척도가 맞는가 — 태양·달 위치는 역학시(`jde`), 사용자 시각·절입 결과는 세계시
      (`jd_ut`). ΔT 를 빼먹거나 두 번 더한 곳이 없는가.
- [ ] 각도 정규화(`% 360`, `(x + 180) % 360 - 180`)가 음수 입력에서도 의도대로인가.
- [ ] 반복 해법의 종료 조건과 최대 반복 횟수가 바뀌었다면, 그 영향이 테스트로 확인되는가.
- [ ] `tests/test_ephemeris.py` 의 Meeus 풀이 예제와 `tests/test_crossvalidation.py` 의
      `lunar_python` 절입 대조(90초 이내)가 통과하는가.

## 3. 생성물과 1차 자료

- [ ] `lunar/_table.py`·`astro/_terms_table.py`·`astro/_delta_t_table.py`·`solar_time/_kst_table.py` 가 손으로 고쳐지지
      않았는가 — `generate_tables.py --check` 가 통과하고 헤더 체크섬이 테스트와 같은가.
- [ ] 생성기의 KASI 대조(1912~2050년 천문 계산 = KASI)가 약해지지 않았는가 — 범위 축소,
      불일치 허용, 예외 목록 추가 모두 **위반**입니다.
- [ ] `data/kasi/lunar_months.csv` 가 바뀌었다면 `scripts/fetch_kasi.py` 로 받은 것인가.
- [ ] `data/delta_t/observed.csv` 가 바뀌었다면 `scripts/fetch_delta_t.py` 로 받은 것이고, 그 때문에 바뀐
      미래 절입·음력 달의 개수와 첫 사례가 보고에 있는가(스냅샷 갱신은 릴리스 단위로만).
- [ ] 생성기가 보고하는 절입 반올림 여유(지금 0.5 ms)가 크게 줄지 않았는가. 줄었다면 플랫폼마다
      표가 달라질 수 있습니다.
- [ ] 표가 바뀌었다면 바뀐 절입·달의 개수와 첫 사례가 PR·보고에 있는가 — 같은 생년월일시에 다른
      사주가 나오는 변경입니다.

## 4. 날짜·시각·경계

- [ ] 날짜는 율리우스 적일(`date.toordinal() + 1721425`)로, 순간은 UTC 초로 다루는가. 내부에서
      시스템 시간대(`zoneinfo`, `time.localtime`)에 기대지 않는가.
- [ ] 소수 초를 버릴 때 `math.floor`(음수에서도 과거 쪽)인가 — `int()` 는 0 쪽이라 1970 이전에서
      1초 어긋납니다.
- [ ] 경계 비교의 등호가 맞는가 — 절입 순간 **정각**은 새 달·새 해, 23:00 정각은 자시, 자정은
      새 날.
- [ ] 반올림 규칙(대운수의 0.5 올림 등)이 독스트링과 같은가. 파이썬 `round()` 는 은행가
      반올림이라 0.5 를 짝수 쪽으로 보냅니다.

## 5. 입력 검증과 캐시

- [ ] 정수 검사가 `bool` 을 먼저 거르고, `float` 를 `TypeError` 로 보내는가.
- [ ] `NaN`·무한대·아주 큰 `int`(`10**400`)가 범위 검사 **전에** 걸러지는가(`OverflowError` 가
      새지 않는가).
- [ ] `functools.cache` 를 단 함수가 **검증을 마친 값**만 받는가 — `2000` 과 `2000.0` 이 같은 키라
      검증 전에 캐시하면 `float` 가 빠져나갑니다.

## 6. 테스트 자체

- [ ] 새 기대값이 독립 출처(KASI·문헌·IANA·명리 규칙·손으로 따질 수 있는 산술)에서 왔는가.
      우리 구현을 돌려 얻은 값이면 **위반**입니다.
- [ ] 대량 대조(KASI 전수 등)가 표본 추출·슬라이싱 없이 **전수**인가.
- [ ] 허용 오차가 있다면 근거(공표 자릿수, 분 반올림 30초 등)가 주석에 있는가.

## 7. 보고 형식

```
## 정확도 감사 — <범위>

기계 검사: 정확도 테스트 N개 통과 / generate_tables --check 통과

### 위반
- src/pysaju/astro/ephemeris.py:120 — ΔT 를 jd_ut 에 더하지 않고 VSOP87 에 넘김(시간 척도 혼동)

### 확인 필요 (위반은 아님)
- …

### 확인한 항목
천문 계산 / 생성물 / 날짜·경계 / 검증·캐시 / 테스트
```

위반이 없으면 "위반 없음" 이라고 쓰고, **무엇을 확인했는지**를 남기세요. 확인하지 않은 항목을
통과라고 적지 마세요.
