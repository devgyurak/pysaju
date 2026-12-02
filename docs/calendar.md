# 양력·음력과 24절기

사주 계산과 별개로, 날짜 변환과 절기 조회만 따로 쓸 수 있습니다.

- [양력과 음력](#양력과-음력)
- [24절기](#24절기)
- [태양 황경과 균시차](#태양-황경과-균시차)

## 양력과 음력

```python
from pysaju import is_valid_solar_date, lunar_to_solar, solar_to_lunar

solar_to_lunar(2024, 2, 10)  # LunarDate(year=2024, month=1, day=1, is_leap_month=False)
lunar_to_solar(2024, 1, 1)  # SolarDate(year=2024, month=2, day=10)
```

윤달은 `leap_month=True` 로 가리킵니다. 반대 방향에서는 결과의 `is_leap_month` 로 알 수 있습니다.

```python
lunar_to_solar(2023, 2, 1, leap_month=True)  # SolarDate(year=2023, month=3, day=22)

lunar = solar_to_lunar(2023, 3, 22)
lunar.year, lunar.month, lunar.day, lunar.is_leap_month  # (2023, 2, 1, True)
```

### 변환 범위

음력 1391년 1월 1일부터 음력 2100년 마지막 날까지입니다. 양 끝 연도는 상수로 읽을 수 있습니다.

```python
from pysaju import LUNAR_MAX_YEAR, LUNAR_MIN_YEAR

LUNAR_MIN_YEAR, LUNAR_MAX_YEAR  # (1391, 2100)
solar_to_lunar(1391, 2, 13)  # LunarDate(year=1391, month=1, day=1, is_leap_month=False)
lunar_to_solar(2100, 12, 29)  # SolarDate(year=2101, month=1, day=28)
```

| 상황 | 결과 |
| --- | --- |
| 범위 밖의 날짜 | `InvalidInputError` |
| 달력에 없는 양력 날짜(2023-02-29) | `InvalidInputError` |
| 그해에 없는 윤달, 그달에 없는 30일 | `InvalidInputError` |
| 정수 자리에 `float`·`bool`·문자열 | `TypeError` |

### 있는 날짜인지 확인하기

`is_valid_solar_date` 는 1~9999년 사이에 실제로 있는 날짜인지를 예외 없이 참·거짓으로 돌려줍니다.
정수가 아닌 값도 `False` 입니다.

```python
is_valid_solar_date(2024, 2, 29)  # True
is_valid_solar_date(2023, 2, 29)  # False
is_valid_solar_date(2024.0, 2, 29)  # False
```

### 그날의 일진

양력 날짜 하루의 간지(일진)는 `get_day_pillar` 로 구합니다. 1~9999년의 양력을 받고, 하루는 달력의 자정에
시작합니다. 사주의 일간에서 본 그날의 십신(일운)까지는 [사주 계산의 일진과 일운](four-pillars.md#일진과-일운).

```python
from pysaju import get_day_pillar

get_day_pillar(2024, 2, 10).korean  # '갑진'  ← 음력 2024년 1월 1일
```

## 24절기

절기는 번호(0~23)로 고릅니다. 돌려받는 `SolarTerm` 의 `date` 는 절입 순간이고, 언제나 UTC 입니다.
한국 시각으로 보려면 시간대를 바꾸세요.

```python
from zoneinfo import ZoneInfo

from pysaju import get_solar_term, get_solar_terms_of_year

term = get_solar_term(2025, 5)
term.index, term.name, term.hanja  # (5, '춘분', '春分')
term.date  # datetime(2025, 3, 20, 9, 1, tzinfo=timezone.utc)
term.date.astimezone(ZoneInfo("Asia/Seoul")).isoformat()  # '2025-03-20T18:01:00+09:00'
```

한 해 치를 한꺼번에 받으면 소한부터 동지까지 시간순으로 스물네 개가 옵니다.

```python
terms = get_solar_terms_of_year(2025)

len(terms)  # 24
[t.name for t in terms][4:8]  # ['경칩', '춘분', '청명', '곡우']
```

### 절기 번호

번호가 짝수인 절기가 절(節)이고, 홀수인 절기가 중기(中氣)입니다. 사주의 월주는 절에서 바뀌고,
연주는 그중 입춘(2번)에서 바뀝니다. 이름은 `pysaju.SOLAR_TERM_NAMES`·`SOLAR_TERM_NAMES_HANJA`
에도 번호 순서로 들어 있습니다.

<!-- solar-terms:2025 — tests/test_docs.py 가 이 표를 계산 결과와 대조합니다 -->

| 번호 | 이름 | 한자 | 구분 | 2025년 절입 (한국 시각) |
| :-: | --- | --- | --- | --- |
| 0 | 소한 | 小寒 | 절 | 01-05 11:33 |
| 1 | 대한 | 大寒 | 중기 | 01-20 05:00 |
| 2 | 입춘 | 立春 | 절 | 02-03 23:10 |
| 3 | 우수 | 雨水 | 중기 | 02-18 19:07 |
| 4 | 경칩 | 驚蟄 | 절 | 03-05 17:07 |
| 5 | 춘분 | 春分 | 중기 | 03-20 18:01 |
| 6 | 청명 | 淸明 | 절 | 04-04 21:49 |
| 7 | 곡우 | 穀雨 | 중기 | 04-20 04:56 |
| 8 | 입하 | 立夏 | 절 | 05-05 14:57 |
| 9 | 소만 | 小滿 | 중기 | 05-21 03:55 |
| 10 | 망종 | 芒種 | 절 | 06-05 18:57 |
| 11 | 하지 | 夏至 | 중기 | 06-21 11:42 |
| 12 | 소서 | 小暑 | 절 | 07-07 05:05 |
| 13 | 대서 | 大暑 | 중기 | 07-22 22:29 |
| 14 | 입추 | 立秋 | 절 | 08-07 14:52 |
| 15 | 처서 | 處暑 | 중기 | 08-23 05:34 |
| 16 | 백로 | 白露 | 절 | 09-07 17:52 |
| 17 | 추분 | 秋分 | 중기 | 09-23 03:19 |
| 18 | 한로 | 寒露 | 절 | 10-08 09:41 |
| 19 | 상강 | 霜降 | 중기 | 10-23 12:51 |
| 20 | 입동 | 立冬 | 절 | 11-07 13:04 |
| 21 | 소설 | 小雪 | 중기 | 11-22 10:36 |
| 22 | 대설 | 大雪 | 절 | 12-07 06:05 |
| 23 | 동지 | 冬至 | 중기 | 12-22 00:03 |

### 조회 범위

1~9999년을 받습니다. 1800~2300년은 미리 계산해 둔 표를 읽고, 그 밖의 해는 같은 계산을 그 자리에서
합니다. 먼 과거·미래일수록 실제와 차이가 커집니다 — 근거는
[정확도와 데이터 출처](accuracy.md#절입-시각)에 있습니다.

## 태양 황경과 균시차

절입을 계산하는 데 쓰는 태양의 겉보기 황경(도)과 균시차(분)도 공개되어 있습니다. 시간대가 붙은
`datetime` 을 넘기세요. 시간대가 없으면 `TypeError` 입니다.

```python
from datetime import datetime, timezone

from pysaju import apparent_solar_longitude, equation_of_time_minutes

moment = datetime(2024, 6, 21, 3, 0, tzinfo=timezone.utc)

apparent_solar_longitude(moment)  # 90.24…
equation_of_time_minutes(moment)  # -1.8…
```

황경 90° 가 하지입니다. 위 순간은 2024년 하지를 조금 지난 때라 90° 를 살짝 넘습니다.
