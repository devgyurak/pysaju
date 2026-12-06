# 진태양시

시계에 적힌 시각 대신 **출생지의 해시계 시각**으로 일주와 시주를 판정하는 옵션입니다. 기본은 꺼져
있고, `calculate_four_pillars(..., true_solar_time=TrueSolarTime())` 처럼 넘기면 켜집니다.

한국에서 기록된 시각이면 옛 시계 규칙(서머타임, UTC+8:30 시절, 1908년 전 지방평균시)은 이 옵션과 상관없이
**언제나** 반영합니다 — [옛 표준시와 서머타임](#옛-표준시와-서머타임).

한국 밖에서 태어났다면 `calculate_four_pillars_from_datetime` 에 시간대가 붙은 `datetime` 과 함께 넘기고, `longitude` 를
출생지 경도(서경은 음수)로 주세요 — [해외에서 태어났을 때](four-pillars.md#해외에서-태어났을-때).

- [왜 필요한가](#왜-필요한가)
- [켜는 법](#켜는-법)
- [옵션](#옵션)
- [옛 표준시와 서머타임](#옛-표준시와-서머타임)
- [바뀌는 것과 바뀌지 않는 것](#바뀌는-것과-바뀌지-않는-것)
- [균시차 직접 보기](#균시차-직접-보기)

## 왜 필요한가

시계는 나라 단위로 맞추지만 해는 경도마다 다른 때에 남중합니다. 한국 표준시는 동경 135° 를
기준으로 하므로, 그보다 서쪽인 한반도에서는 해시계가 시계보다 10~40분쯤 늦습니다. 시진의 경계
(홀수 시 정각) 가까이에 태어났다면 이 차이로 시주가 달라집니다.

진태양시가 바로잡는 어긋남은 두 가지입니다.

| 원인 | 크기 | 옵션 |
| --- | --- | --- |
| 경도 — 표준 자오선에서 1° 서쪽이면 해가 4분 늦게 남중합니다 | 서울(126.98°)에서 약 32분 | `longitude` |
| 균시차 — 지구 궤도와 자전축 기울기 때문에 생기는 계절별 차이 | 한 해 동안 −14분에서 +16분 사이 | `equation_of_time` |

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../assets/true-solar-time-dark.png">
    <img width="720" src="../assets/true-solar-time-light.png" alt="표준 자오선 135° 에서 시계가 09:15 일 때, 동경 128.6° 인 대구의 해시계는 08:38 입니다. 경도 차 6.4° 가 25.6분, 균시차가 11.1분으로 합쳐서 약 37분 늦습니다.">
  </picture>
</p>

## 켜는 법

```python
from pysaju import TrueSolarTime, calculate_four_pillars

calculate_four_pillars(1987, 3, 8, 9, 15)
# 정묘연주, 계묘월주, 병진일주, 계사시주   ← 시계로는 09:15, 사시

calculate_four_pillars(1987, 3, 8, 9, 15, true_solar_time=TrueSolarTime(longitude=128.6))
# 정묘연주, 계묘월주, 병진일주, 임진시주   ← 대구의 해시계로는 08시 38분 무렵, 진시
```

## 옵션

`TrueSolarTime()` 은 아무 인자 없이도 쓸 수 있고, 필요한 것만 바꾸면 됩니다.

| 옵션 | 기본값 | 뜻 |
| --- | --- | --- |
| `longitude` | `127.5` | 출생지 경도. 동경은 양수, 서경은 음수(−180~180) |
| `equation_of_time` | `True` | 균시차를 반영할지 |
| `historical_dst` | `True` | 한국 시계의 옛 규칙을 반영할지. 끄면 기록 시각을 언제나 UTC+9 로 읽습니다. 시간대가 붙은 `datetime` 을 받는 `calculate_four_pillars_from_datetime` 에서는 순간을 `tzinfo` 가 정하므로 끌 수 없습니다(`InvalidInputError`) |

기본 경도 127.5° 는 `pysaju.DEFAULT_LONGITUDE` 로도 읽을 수 있습니다. 출생지를 안다면 그 경도를
주세요 — 서울은 126.978, 대구는 128.6, 부산은 129.075 입니다.

```python
from pysaju import DEFAULT_LONGITUDE

TrueSolarTime()  # TrueSolarTime(longitude=127.5, equation_of_time=True, historical_dst=True)
TrueSolarTime().longitude == DEFAULT_LONGITUDE  # True
```

경도가 범위를 벗어나면 `InvalidInputError`, 수가 아니면 `TypeError` 입니다.

## 옛 표준시와 서머타임

한국의 시계는 지금과 다른 규칙으로 돌아간 적이 있습니다.

| 시기 | 그때의 시계 |
| --- | --- |
| 1908년 4월 전 | 서울 지방평균시 (UTC+8:27:52) |
| 1908–1911년, 1954–1961년 | 표준시가 UTC+8:30 (지금보다 30분 늦음) |
| 1948–1951년, 1955–1960년, 1987–1988년의 여름 | 서머타임으로 한 시간 앞당김 |

pysaju 는 진태양시를 켜지 않아도 이 규칙을 반영합니다(IANA tz database 기준). 두 가지로 나눠 씁니다.

- **절입 판정** — 입력한 시각을 그때의 규칙으로 읽어 실제 순간을 구하고, 그 순간을 절입과 비교합니다.
  연주·월주가 이것으로 정해집니다.
- **날짜와 시진** — 그 시대의 표준시로 봅니다. 기록 시각에서 **서머타임 한 시간만** 걷어 내고, UTC+8:30
  시절과 1908년 전 지방평균시의 기록은 그대로 씁니다. 그 시계들은 지금의 UTC+9 보다 한반도의 해에
  가깝고, 1908년 전에는 옮길 표준시가 없었기 때문입니다. 일주·시주가 이것으로 정해집니다.

예를 들어 1988년 여름의 "9시 50분" 은 서머타임 기록이라 표준시로는 8시 50분이었고, 1958년 봄의
"23시 40분" 은 UTC+8:30 시절의 기록이라 그대로 23시 40분(자시)으로 봅니다.

```python
calculate_four_pillars(1988, 7, 1, 9, 50)
# … 갑진시주   ← 서머타임을 걷어 낸 표준시 08:50, 진시
```

기록 시각을 옛 규칙 없이 언제나 UTC+9 로 읽고 싶다면 진태양시 보정은 하지 않는 설정으로
`historical_dst=False` 를 넘깁니다.

```python
calculate_four_pillars(
    1988,
    7,
    1,
    9,
    50,
    true_solar_time=TrueSolarTime(longitude=135, equation_of_time=False, historical_dst=False),
)
# … 을사시주   ← 기록 시각 09:50 을 그대로, 사시
```

## 바뀌는 것과 바뀌지 않는 것

| 기둥 | 진태양시를 켜면 |
| --- | --- |
| 연주 · 월주 | **그대로입니다.** 절입은 실제 순간으로 가르고, 그 순간은 진태양시와 상관없이 옛 시계 규칙(해외 출생이면 `datetime` 의 시간대)으로 구하기 때문입니다. 단 `historical_dst=False` 로 옛 규칙을 끄면 그 시기 출생의 순간이 바뀌어 절입 근처에서 달라질 수 있습니다 |
| 일주 | 보정된 시각이 자정(또는 [`day_boundary`](four-pillars.md#밤-11시-생)의 경계)을 넘나들면 바뀝니다 |
| 시주 | 보정된 시각으로 시진을 다시 고릅니다 |

## 균시차 직접 보기

보정에 쓰는 균시차는 `equation_of_time_minutes` 로 직접 구할 수 있습니다. 양수면 해시계가 시계보다
빠릅니다. 시간대가 붙은 `datetime` 을 넘기세요.

```python
from datetime import datetime, timezone

from pysaju import equation_of_time_minutes

equation_of_time_minutes(datetime(2024, 2, 11, 3, 0, tzinfo=timezone.utc))  # -14.1…
equation_of_time_minutes(datetime(2024, 11, 3, 3, 0, tzinfo=timezone.utc))  # 16.4…
```
