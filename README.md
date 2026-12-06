<div align="center">

<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/devgyurak/pysaju/main/assets/logo/pysaju-lockup-dark.svg">
    <img src="https://raw.githubusercontent.com/devgyurak/pysaju/main/assets/logo/pysaju-lockup.svg" alt="pysaju" width="420">
  </picture>
</h1>

**생년월일시로 사주팔자(四柱八字)를 계산하는 순수 파이썬 라이브러리**

[![CI](https://github.com/devgyurak/pysaju/actions/workflows/ci.yml/badge.svg)](https://github.com/devgyurak/pysaju/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![Typed](https://img.shields.io/badge/typing-typed-blue)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](https://github.com/devgyurak/pysaju/blob/main/LICENSE)

[설치](#설치) · [빠른 시작](#빠른-시작) · [문서](#문서) · [API 레퍼런스](https://github.com/devgyurak/pysaju/blob/main/docs/reference.md) · [정확도](https://github.com/devgyurak/pysaju/blob/main/docs/accuracy.md)

</div>

네 기둥(연주·월주·일주·시주)을 뽑고, 양력과 음력을 오가고, 24절기 절입 시각을 구합니다.
십신·공망·지장간·12운성·합충형파해·12신살·신살·납음오행·태원·명궁·오행 분포·일간 강약·격국·용신·대운·소운·세운·월운·일운·삼재와 진태양시 보정도 들어 있습니다.

| 기능 | 주요 API | 받는 범위 |
| --- | --- | --- |
| [사주 네 기둥](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md) | `calculate_four_pillars` · `calculate_four_pillars_from_datetime` · `calculate_four_pillars_from_date` | 양력 1800~2300년 · 음력 입력은 1800~2100년 · [생시를 모르면 삼주](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#생시를-모를-때) · [해외 출생은 시간대가 붙은 `datetime`](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#해외에서-태어났을-때)(생시를 모르면 `date` 와 시간대) |
| [십신 · 공망 · 대운](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#십신과-공망) | `get_ten_god` · `get_void_branches` · `get_luck_pillars` | 사주와 함께 계산 |
| [소운](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#소운) | `get_small_luck` | 세는나이마다 한 칸, 시주에서 시작(기본)하거나 남 병인·여 임신에서 시작(「삼명통회」 論小運) |
| [세운 · 월운](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#세운과-월운) | `get_yearly_luck` · `get_monthly_luck` | 1800~2300년, 그 순간 걸린 대운까지 |
| [일진 · 일운](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#일진과-일운) | `get_day_pillar` · `get_daily_luck` | 양력 1~9999년, 그날의 간지와 십신 |
| [삼재](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#삼재) | `get_three_disaster` · `get_three_disaster_branches` | 들삼재·눌삼재·날삼재, 「동국세시기」 의 삼재법 |
| [지장간](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#지장간) | `get_hidden_stems` · `get_hidden_stem_ten_gods` | 여기·중기·정기와 그 십신, 사주와 함께 계산 |
| [12운성](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#12운성) | `get_twelve_stage` · `get_twelve_stage_chart` | 장생~양, 양생음사·음양동생과 화토·수토동법 선택 |
| [합·충·형·파·해](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#합충형파해) | `find_relations` | 천간합·천간충·육합·삼합·반합·방합·충·형·파·해, 대운·세운 기둥까지 함께 |
| [12신살](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#12신살) | `get_twelve_spirit` · `get_twelve_spirit_chart` | 겁살~화개(역마·도화·화개·장성 포함), 연지·일지 기준 선택 |
| [신살](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#신살) | `find_spirits` | 괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여의 성립과 자리, 대운·세운 기둥까지 함께, 일간·연간 기준과 경 천을귀인·음간 양인·신 문창 이문 선택 |
| [납음오행](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#납음오행) | `get_nayin` · `get_nayin_chart` | 60갑자 서른 쌍의 이름(해중금·노중화 …)과 오행, 사주와 함께 계산 |
| [태원 · 명궁](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#태원과-명궁) | `get_taiwon` · `get_myeonggung` | 월주로 정하는 태원, 월지·시지로 정하는 명궁(「삼명통회」 論坐命宫), 사주와 함께 계산 |
| [오행 분포 · 일간 강약](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#오행-분포와-강약) | `get_element_counts` · `get_day_master_strength` · `find_roots` · `find_revealed_stems` | 오행별 글자 수, 득령·득지·득세로 가른 신강·신약, 통근·투출 |
| [격국](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#격국) | `get_gyeokguk` | 월령으로 정한 건록격·양인격·월겁격과 십신 여덟 격, 투출 우선·정기 선택 |
| [용신](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#용신) | `get_yongsin` · `get_balance_yongsin` · `get_climate_yongsin` | 억부용신(신강·신약에서 유도)과 조후용신(「궁통보감」 표) 후보, 하나로 정하지는 않음 |
| [JSON 직렬화](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md#json-으로-내보내기) | `to_json` · `to_json_dict` | 모든 공개 결과 모델, 세 기둥 결과도 최상위 키는 같음 |
| [진태양시 보정](https://github.com/devgyurak/pysaju/blob/main/docs/true-solar-time.md) | `TrueSolarTime` | 경도 · 균시차 · 옛 표준시와 서머타임 |
| [양력 ↔ 음력](https://github.com/devgyurak/pysaju/blob/main/docs/calendar.md#양력과-음력) | `solar_to_lunar` · `lunar_to_solar` | 음력 1391~2100년 |
| [24절기 절입 시각](https://github.com/devgyurak/pysaju/blob/main/docs/calendar.md#24절기) | `get_solar_term` · `get_solar_terms_of_year` | 1~9999년 · 표로 고정한 구간은 1799~2301년 |

- **표준 라이브러리만 씁니다** — 따라오는 의존성이 없습니다.
- **결과는 바꿀 수 없습니다** — 전부 frozen 데이터클래스이고 타입 힌트(`py.typed`)가 붙어 있습니다.
- **계산만 합니다** — 풀이나 해석 문장은 만들지 않습니다.

## 설치

파이썬 3.11 이상.

```bash
pip install pysaju        # 또는: uv add pysaju
```

## 빠른 시작

```python
from pysaju import calculate_four_pillars

saju = calculate_four_pillars(1987, 3, 8, 7, 40)  # 1987년 3월 8일 07:40, 한국에서 기록된 시각

print(saju)  # 정묘연주, 계묘월주, 병진일주, 임진시주
print(saju.to_hanja_string())  # 丁卯年柱, 癸卯月柱, 丙辰日柱, 壬辰時柱
print(saju.to_dict())  # {'year': '정묘', 'month': '계묘', 'day': '병진', 'hour': '임진'}
```

이 사주를 펼쳐 보면 이렇습니다. 여덟 글자 가운데 일간(日干) 병(丙)이 나머지를 읽는 기준입니다.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/devgyurak/pysaju/main/assets/chart-dark.png">
    <img width="720" src="https://raw.githubusercontent.com/devgyurak/pysaju/main/assets/chart-light.png" alt="1987년 3월 8일 07:40 의 명식. 시주 壬辰(임진), 일주 丙辰(병진), 월주 癸卯(계묘), 연주 丁卯(정묘). 일간은 丙(병, 화·양).">
  </picture>
</p>

## 조금 더

**음력 생일, 출생지, 밤 11시 생** — 전부 `calculate_four_pillars` 의 키워드 인자입니다.

```python
from pysaju import TrueSolarTime

calculate_four_pillars(1987, 2, 9, 7, 40, lunar=True)
# 정묘연주, 계묘월주, 병진일주, 임진시주   ← 음력 1987년 2월 9일

calculate_four_pillars(1987, 3, 8, 9, 15, true_solar_time=TrueSolarTime(longitude=128.6))
# 정묘연주, 계묘월주, 병진일주, 임진시주   ← 대구의 해시계 기준(시계로는 계사시)

calculate_four_pillars(2000, 1, 1, 23, 30, day_boundary="jasi")
# 기묘연주, 병자월주, 기미일주, 갑자시주   ← 밤 11시부터 다음 날로
```

**해외에서 태어났을 때** — 시간대가 붙은 `datetime` 을 넘기면 그곳의 시계(서머타임 포함)로 읽습니다.

```python
from datetime import datetime
from zoneinfo import ZoneInfo

from pysaju import calculate_four_pillars_from_datetime

calculate_four_pillars_from_datetime(datetime(2000, 1, 1, 10, 0, tzinfo=ZoneInfo("America/New_York")))
# 기묘연주, 병자월주, 무오일주, 정사시주   ← 같은 순간이 한국으로는 1월 2일 자시(기미일주, 갑자시주)
```

**생시를 모를 때** — 시·분을 빼면 연·월·일주만 계산합니다. 시각을 하나 골라 대입하지 않으므로, 그날 안에 절입이
들거나 서머타임 시기라 출생 시각에 따라 기둥이 갈리면 원인을 적은 `InvalidInputError` 를 냅니다.

```python
unknown = calculate_four_pillars(1987, 3, 8)
print(unknown)  # 정묘연주, 계묘월주, 병진일주
unknown.element_counts.total  # 6
unknown.strength  # None   ← 시주 없이는 강약을 정하지 않음(판정 보류)

from pysaju import InvalidInputError

try:
    calculate_four_pillars(2021, 2, 3)  # 그날 23:59 에 입춘이 들어 연주·월주가 갈림
except InvalidInputError as error:
    print(
        error
    )  # 생시를 모르면 2021-02-03 의 연주·월주가 정해지지 않습니다 — 그날 23:59(한국 시계)에 입춘이 듭니다. 시·분을 함께 넘겨 주세요
```

**십신 · 공망 · 지장간 · 12운성 · 합충형파해 · 12신살 · 신살 · 납음오행 · 오행 분포 · 일간 강약 · 격국 · 용신 · 대운 · 세운 · 월운 · 일운 · 삼재** — 십신·공망·지장간·12운성·합충형파해·12신살·신살·납음오행은 늘 함께 나오고, 대운은 `gender` 를 줄 때
계산합니다. 세운·월운·일운은 사주 결과와 연도(일운은 날짜)를, 삼재는 연지와 연도를 넘겨 따로 구합니다.

```python
saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="male")

saju.ten_gods.month  # TenGodPair(stem='정관', branch='정인')
saju.void_branches  # ('자', '축')
saju.hidden_stems.month  # HiddenStems(initial='갑', middle=None, main='을')
saju.twelve_stages.day  # '관대'
saju.relations[0]  # Relation(kind='천간합', members=(('year', '정'), ('hour', '임')), result='목')
saju.twelve_spirits  # TwelveSpiritChart(year='장성', month='장성', day='반안', hour='반안')
saju.spirits  # ()   ← 괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여 가운데 성립한 것이 없음
saju.nayin.day  # Nayin(name='사중토', hanja='沙中土', element='토')
saju.element_counts  # ElementCounts(wood=2, fire=2, earth=2, metal=0, water=2)
saju.strength.level  # '신약'
saju.gyeokguk.name  # '정인격'
saju.yongsin.climate.stems  # ('임',)
saju.luck_pillars.start_age  # 1
[(p.age, p.korean) for p in saju.luck_pillars.pillars[:3]]  # [(1, '임인'), (11, '신축'), (21, '경자')]

from pysaju import get_monthly_luck, get_yearly_luck

year = get_yearly_luck(saju, 2026)  # 2026년 입춘 ~ 2027년 입춘
year.korean, year.ten_gods  # ('병오', TenGodPair(stem='비견', branch='겁재'))
year.luck_pillar.korean  # '기해'
[m.korean for m in get_monthly_luck(saju, 2026)[:3]]  # ['경인', '신묘', '임진']

from pysaju import get_daily_luck, get_three_disaster

get_daily_luck(saju, 2026, 12, 2).ten_gods  # TenGodPair(stem='편재', branch='식신')   ← 그날의 일진은 경술
get_three_disaster(saju.year.earthly_branch, 2026)  # '눌삼재'   ← 묘(토끼)띠의 사·오·미년 가운데 둘째 해
```

**JSON 으로 내보내기** — 결과 전체를 `json.dumps` 에 바로 넣을 수 있는 값으로 풉니다.

```python
from pysaju import to_json, to_json_dict

to_json_dict(saju)["day"]  # {'heavenly_stem': '병', 'earthly_branch': '진', 'korean': '병진', 'hanja': '丙辰'}
to_json(saju, indent=2)  # 한글을 그대로 둔 JSON 문자열
```

**양력 ↔ 음력, 24절기** — 사주와 별개로 따로 쓸 수 있습니다.

```python
from zoneinfo import ZoneInfo

from pysaju import get_solar_term, lunar_to_solar, solar_to_lunar

solar_to_lunar(2024, 2, 10)  # LunarDate(year=2024, month=1, day=1, is_leap_month=False)
lunar_to_solar(2023, 2, 1, leap_month=True)  # SolarDate(year=2023, month=3, day=22)

chunbun = get_solar_term(2025, 5)  # 2025년 춘분
chunbun.date.astimezone(ZoneInfo("Asia/Seoul")).isoformat()  # '2025-03-20T18:01:00+09:00'
```

## 문서

| 문서 | 내용 |
| --- | --- |
| [사주 계산](https://github.com/devgyurak/pysaju/blob/main/docs/four-pillars.md) | 결과 읽는 법, 음력 생일, 밤 11시 생, 해외 출생, 십신·공망·지장간·12운성·합충형파해·12신살·신살·납음오행·태원·명궁·오행 분포·일간 강약·격국·용신·대운·소운·세운·월운·일진·일운·삼재, JSON 내보내기, 입력 범위와 예외 |
| [진태양시](https://github.com/devgyurak/pysaju/blob/main/docs/true-solar-time.md) | 출생지 경도·균시차·옛 표준시와 서머타임으로 일주·시주를 다시 판정하기 |
| [양력·음력과 24절기](https://github.com/devgyurak/pysaju/blob/main/docs/calendar.md) | 날짜 변환, 절입 시각, 태양 황경과 균시차 |
| [정확도와 데이터 출처](https://github.com/devgyurak/pysaju/blob/main/docs/accuracy.md) | 지원 범위, 계산에 쓰는 자료, 다른 구현과의 대조 결과 |
| [API 레퍼런스](https://github.com/devgyurak/pysaju/blob/main/docs/reference.md) | 공개된 함수·모델·상수·예외 전부 |

## 알아두면 좋은 것

- **정수 자리에는 `int` 만** — `2024.0` 같은 `float` 는 `TypeError` 입니다. 참·거짓을 묻는
  `is_valid_solar_date` 만 예외 대신 `False` 를 돌려줍니다.
- **시각은 시간대가 붙은 `datetime` 으로** — 시간대가 없는 `datetime` 은 어느 나라 시각인지 알 수
  없어 `TypeError` 입니다.
- **잘못된 값은 예외로** — 범위 밖이거나 달력에 없는 날은 `pysaju.InvalidInputError` 입니다.
  `ValueError` 를 상속하므로 `except ValueError` 로도 잡힙니다.
- **연주는 입춘에 바뀝니다** — 양력 1월 1일도 설날도 아닙니다. 절입은 분 단위로 가릅니다.

## 개발

```bash
uv sync --all-groups
uv run ruff format && uv run ruff check && uv run ty check && uv run pytest
```

테스트는 커버리지 90% 이상이어야 통과하고, 이 README 와 `docs/` 의 예제도 함께 실행해 확인합니다.
커밋 전에 거치는 점검 전체와 코드 규약은 [AGENTS.md](https://github.com/devgyurak/pysaju/blob/main/AGENTS.md)에 있습니다.

## 라이선스

Apache License 2.0. 전문은 [`LICENSE`](https://github.com/devgyurak/pysaju/blob/main/LICENSE), 저작권·데이터 출처 고지는 [`NOTICE`](https://github.com/devgyurak/pysaju/blob/main/NOTICE) 에 있습니다.
