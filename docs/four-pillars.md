# 사주 계산

`calculate_four_pillars` 하나로 네 기둥과 십신·공망·지장간·대운을 함께 구합니다. 이 문서는 인자마다 무엇이
달라지는지, 결과를 어떻게 읽는지를 다룹니다. 시그니처와 필드 목록만 필요하면
[API 레퍼런스](reference.md#calculate_four_pillars)를 보세요.

- [기본 사용](#기본-사용)
- [결과 읽기](#결과-읽기)
- [기둥이 바뀌는 때](#기둥이-바뀌는-때)
- [음력 생일](#음력-생일)
- [밤 11시 생](#밤-11시-생)
- [십신과 공망](#십신과-공망)
- [지장간](#지장간)
- [대운](#대운)
- [입력 범위와 예외](#입력-범위와-예외)

## 기본 사용

연·월·일·시·분을 차례로 넘깁니다. 시각은 **한국에서 기록된 시각**(시계에 적힌 그대로)입니다.

```python
from pysaju import calculate_four_pillars

saju = calculate_four_pillars(1987, 3, 8, 7, 40)

print(saju)  # 정묘연주, 계묘월주, 병진일주, 임진시주
print(saju.to_hanja_string())  # 丁卯年柱, 癸卯月柱, 丙辰日柱, 壬辰時柱
```

나머지는 전부 키워드 인자이고, 필요한 것만 줍니다.

| 인자 | 기본값 | 하는 일 | 자세히 |
| --- | --- | --- | --- |
| `lunar` | `False` | 날짜를 음력으로 읽습니다 | [음력 생일](#음력-생일) |
| `leap_month` | `False` | 음력 윤달입니다 | [음력 생일](#음력-생일) |
| `true_solar_time` | `None` | 출생지 해시계 기준으로 일주·시주를 판정합니다 | [진태양시](true-solar-time.md) |
| `day_boundary` | `"midnight"` | 23시대를 어느 날로 셀지 정합니다 | [밤 11시 생](#밤-11시-생) |
| `gender` | `None` | 주면 대운도 계산합니다 | [대운](#대운) |

## 결과 읽기

돌려받는 값은 `SajuResult` 입니다. `year`·`month`·`day`·`hour` 가 각각 기둥(`Pillar`) 하나이고,
기둥에서 글자와 오행·음양을 바로 꺼낼 수 있습니다.

```python
day = saju.day
day.heavenly_stem, day.earthly_branch  # ('병', '진')
day.korean, day.hanja  # ('병진', '丙辰')
day.stem_index, day.branch_index  # (2, 4)
day.element  # ElementPair(stem='화', branch='토')
day.yin_yang  # YinYangPair(stem='양', branch='양')
```

네 기둥을 한꺼번에 다룰 때는 `pillars` 튜플이나 딕셔너리 변환을 씁니다.

```python
[p.korean for p in saju.pillars]  # ['정묘', '계묘', '병진', '임진']
saju.to_dict()  # {'year': '정묘', 'month': '계묘', 'day': '병진', 'hour': '임진'}
saju.to_hanja_dict()["day"]  # {'korean': '병진', 'hanja': '丙辰'}
```

결과는 전부 바꿀 수 없는(frozen) 데이터클래스입니다. 필드에 값을 다시 넣으면 예외가 납니다.

## 기둥이 바뀌는 때

| 기둥 | 바뀌는 때 |
| --- | --- |
| 연주 | 입춘 절입 순간 — 양력 1월 1일도, 설날도 아닙니다 |
| 월주 | 열두 절(節)의 절입 순간 — 입춘·경칩·청명·입하·망종·소서·입추·백로·한로·입동·대설·소한 |
| 일주 | 자정 — [`day_boundary`](#밤-11시-생) 로 23시로 당길 수 있습니다 |
| 시주 | 두 시간 단위의 시진(아래 표) |

절입은 분 단위로 가릅니다. 2024년 입춘은 2월 4일 17시 27분이라, 1분 차이로 연주와 월주가 함께
바뀝니다.

```python
calculate_four_pillars(2024, 2, 4, 17, 26)
# 계묘연주, 을축월주, 무술일주, 신유시주   ← 입춘 1분 전

calculate_four_pillars(2024, 2, 4, 17, 27)
# 갑진연주, 병인월주, 무술일주, 신유시주   ← 입춘
```

절입 시각을 직접 보려면 [24절기](calendar.md#24절기)의 `get_solar_term` 을 쓰세요.

시진은 이렇게 나눕니다. [진태양시](true-solar-time.md)를 켜면 시계 시각 대신 보정된 시각으로 고릅니다.

| 시진 | 시각 | 시진 | 시각 | 시진 | 시각 |
| --- | --- | --- | --- | --- | --- |
| 자시 | 23:00–00:59 | 진시 | 07:00–08:59 | 신시 | 15:00–16:59 |
| 축시 | 01:00–02:59 | 사시 | 09:00–10:59 | 유시 | 17:00–18:59 |
| 인시 | 03:00–04:59 | 오시 | 11:00–12:59 | 술시 | 19:00–20:59 |
| 묘시 | 05:00–06:59 | 미시 | 13:00–14:59 | 해시 | 21:00–22:59 |

## 음력 생일

`lunar=True` 를 주면 같은 숫자를 음력으로 읽습니다. 윤달이면 `leap_month=True` 도 줍니다.

```python
calculate_four_pillars(1987, 2, 9, 7, 40, lunar=True)
# 정묘연주, 계묘월주, 병진일주, 임진시주   ← 음력 1987-02-09 는 양력 1987-03-08

calculate_four_pillars(2020, 4, 15, 10, 0, lunar=True, leap_month=True)
# 경자연주, 임오월주, 경진일주, 신사시주   ← 음력 2020년 윤4월 15일
```

음력으로는 1800~2100년을 받습니다. 그해에 없는 윤달이나 그달에 없는 30일을 주면
`InvalidInputError` 입니다. 날짜만 바꾸고 싶다면 [양력과 음력](calendar.md#양력과-음력)을 보세요.

## 밤 11시 생

자시(子時)는 23시에 시작하지만 날짜는 자정에 바뀝니다. 그 사이 한 시간을 어느 날로 셀지는 보는
사람마다 다르므로 `day_boundary` 로 정합니다.

| `day_boundary` | 상수 | 23시대의 일주 | 23시대의 시주 천간 |
| --- | --- | --- | --- |
| `"midnight"` (기본) | `pysaju.MIDNIGHT` | 그날 | 그날 일간에서 셉니다 |
| `"jasi"` | `pysaju.JASI` | 다음 날 | 다음 날 일간에서 셉니다 |
| `"splitJasi"` | `pysaju.SPLIT_JASI` | 그날 | 다음 날 일간에서 셉니다 |

```python
for boundary in ("midnight", "jasi", "splitJasi"):
    s = calculate_four_pillars(2000, 1, 1, 23, 30, day_boundary=boundary)
    print(boundary, s.day.korean, s.hour.korean)
# midnight 무오 임자
# jasi 기미 갑자
# splitJasi 무오 갑자
```

## 십신과 공망

사주를 계산하면 십신 차트와 공망이 함께 나옵니다. 십신은 일간을 기준으로 나머지 일곱 글자를 본
것이고, 일간 자리에는 `'일간'` 이 들어갑니다. 지지는 지장간의 본기로 계산합니다.

```python
saju.ten_gods.year  # TenGodPair(stem='겁재', branch='정인')
saju.ten_gods.month  # TenGodPair(stem='정관', branch='정인')
saju.ten_gods.day  # DayTenGodPair(stem='일간', branch='식신')
saju.ten_gods.hour  # TenGodPair(stem='편관', branch='식신')
saju.void_branches  # ('자', '축')
```

같은 계산을 낱개 함수로도 쓸 수 있습니다.

```python
from pysaju import get_branch_ten_god, get_ten_god, get_ten_god_chart, get_void_branches

get_ten_god("갑", "경")  # '편관'
get_branch_ten_god("갑", "자")  # '정인'
get_void_branches("갑", "자")  # ('술', '해')
get_ten_god_chart(saju) == saju.ten_gods  # True
```

천간·지지의 오행과 음양만 필요할 때는 조회 함수가 있습니다.

```python
from pysaju import (
    get_earthly_branch_element,
    get_earthly_branch_yin_yang,
    get_heavenly_stem_element,
    get_heavenly_stem_yin_yang,
)

get_heavenly_stem_element("병")  # '화'
get_earthly_branch_element("진")  # '토'
get_heavenly_stem_yin_yang("병")  # '양'
get_earthly_branch_yin_yang("해")  # '음'
```

## 지장간

지지에는 천간이 숨어 있다고 봅니다(지장간, 支藏干). pysaju 는 지지마다 숨은 천간을 **여기(餘氣)·중기(中氣)·
정기(正氣)** 세 자리로 나눠 주고, 없는 자리는 `None` 으로 둡니다. 정기는 지지의 본바탕이 되는 천간이라 언제나
있고, 지지의 십신(`ten_gods` 의 `branch`)도 이 정기로 셉니다.

```python
saju.hidden_stems.month  # HiddenStems(initial='갑', middle=None, main='을')
saju.hidden_stems.day.stems  # ('을', '계', '무')
saju.hidden_stem_ten_gods.month  # HiddenStemTenGods(initial='편인', middle=None, main='정인')
saju.hidden_stem_ten_gods.day  # HiddenStemTenGods(initial='정인', middle='정관', main='식신')
```

십신은 일지를 포함해 네 지지 모두 일간을 기준으로 셉니다. 지지 하나만 볼 때는 낱개 함수를 씁니다.

```python
from pysaju import get_hidden_stem_ten_gods, get_hidden_stems

get_hidden_stems("인")  # HiddenStems(initial='무', middle='병', main='갑')
get_hidden_stems("자").stems  # ('임', '계')
get_hidden_stem_ten_gods("갑", "인")  # HiddenStemTenGods(initial='편재', middle='식신', main='비견')
```

### 쓰는 표

| 지지 | 여기 | 중기 | 정기 |
| --- | --- | --- | --- |
| 자(子) | 임 | — | 계 |
| 축(丑) | 계 | 신 | 기 |
| 인(寅) | 무 | 병 | 갑 |
| 묘(卯) | 갑 | — | 을 |
| 진(辰) | 을 | 계 | 무 |
| 사(巳) | 무 | 경 | 병 |
| 오(午) | 병 | 기 | 정 |
| 미(未) | 정 | 을 | 기 |
| 신(申) | 무 | 임 | 경 |
| 유(酉) | 경 | — | 신 |
| 술(戌) | 신 | 정 | 무 |
| 해(亥) | 무 | 갑 | 임 |

표의 짜임은 이렇습니다.

- **여기** — 앞 달 정기의 기운이 남은 것으로 봅니다. 자·묘·오·유(왕지)의 여기는 바로 앞 지지의 정기(임·갑·병·경),
  진·미·술·축(고지)의 여기도 바로 앞 지지의 정기(을·정·신·계)입니다. 인·사·신·해(생지)의 여기는 넷 다 무토입니다.
  사·해는 앞 지지(진·술)의 정기가 무토라 이 규칙과 맞지만, **인·신은 앞 지지(축·미)의 정기가 기토인데 무토를
  둡니다.** 이 어긋남이 신의 여기를 무토로 볼지 기토로 볼지 갈리는 곳입니다(아래 차이 표).
- **중기** — 생지에서는 그 지지에서 장생하는 천간(인 병, 사 경, 신 임, 해 갑), 고지에서는 그 지지에 입묘하는
  오행의 음간(진 계, 미 을, 술 정, 축 신)입니다. 오의 기토는 기토의 건록이 오라서 둡니다.

### 문헌마다 다른 곳

지장간 표는 명리 고전 사이에서도 몇 곳이 다릅니다. 세 대목을 대조했습니다. 원문은 위키문헌의 전사본
([연해자평](https://zh.wikisource.org/wiki/淵海子平), [삼명통회 권2](https://zh.wikisource.org/wiki/三命通會/卷二))
으로 읽었고 인용도 그 페이지의 글자(대부분 간체) 그대로입니다. 「연해자평」 페이지에는 "미완성" 표시와 "출처가
불분명하거나 검증되지 않았다" 는 표시가 붙어 있고, 두 페이지 모두 스캔본과 대조하지 못했습니다. 판본마다 글자가
다를 수 있습니다.

- **「연해자평(淵海子平)」 又地支藏遁歌** — 지지마다 숨은 천간을 노래로 적은 대목입니다. 자리(여기·중기·정기)는
  나누지 않습니다.
  > 子宫癸水在其中，丑癸辛金己土同；寅宫甲木兼丙戊，卯宫乙木独相逢。辰藏乙戊三分癸，巳中庚金丙戊丛；
  > 午宫丁火并己土，未宫乙己丁共宗。申位庚金壬水戊，酉宫辛金独丰隆；戌宫辛金及丁戊，亥藏壬甲是真踪。
- **「연해자평」 论天干地支暗藏总诀** — 같은 책에서 절기마다 어느 천간이 며칠 일을 맡는지 적은 대목입니다.
  절기를 지지에 대응시키는 것은 절월의 관례(입춘·우수는 인, 경칩·춘분은 묘 …)를 따라 우리가 읽었습니다. 예를
  들어 「清明乙木十日管，后来八日癸水洋；穀雨前三戊土盛」(진: 을·계·무), 「芒种己土相当好」(오의 기토),
  「白露七日庚金旺，八日辛兮祇独行」(유: 경·신), 「大雪七日壬水管；冬至癸水更潺汪」(자: 임·계) 입니다. 정기를
  따로 정하지 않고, 몇몇 지지는 천간을 일부만 적습니다.
- **「삼명통회(三命通會)」 권2 论人元司事** — 열두 달마다 어느 천간이 며칠씩 일을 맡는지(사령) 적은 대목입니다.
  예를 들어 「十一月建子，子中有壬水用事七日，癸水二十三日」, 「十月建亥，亥中有戊土五日，甲木长生五日，壬水用事二十日」
  입니다. 인의 첫 자리는 「艮土」(같은 권 논천간이 무토라고 풉니다), 신의 첫 자리는 「坤土」로 괘 이름을 쓰고,
  진·미·술·축의 둘째 자리는 그 지지에 입묘하는 오행의 양간을 묘고(墓库)로 둡니다.

지지마다 나오는 천간을 나란히 놓으면 이렇습니다. 문헌 열은 문헌이 적은 순서이고, 「暗藏总诀」 은 절기 순서입니다.

| 지지 | 우리 표(여기·중기·정기) | 「又地支藏遁歌」 | 「暗藏总诀」 | 「论人元司事」 |
| --- | --- | --- | --- | --- |
| 자 | 임·—·계 | 계 | 임·계 | 임·계 |
| 축 | 계·신·기 | 계·신·기 | 계·신·기 | 계·경·기 |
| 인 | 무·병·갑 | 갑·병·무 | 병·갑 | 간토(무)·병·갑 |
| 묘 | 갑·—·을 | 을 | 을 | 갑·을 |
| 진 | 을·계·무 | 을·무·계 | 을·계·무 | 을·임·무 |
| 사 | 무·경·병 | 경·병·무 | 무·병 | 무·경·병 |
| 오 | 병·기·정 | 정·기 | 기·병·정 | 병·정 |
| 미 | 정·을·기 | 을·기·정 | 정·을·기 | 정·갑·기 |
| 신 | 무·임·경 | 경·임·무 | 임·경 | 곤토·임·경 |
| 유 | 경·—·신 | 신 | 경·신 | 경·신 |
| 술 | 신·정·무 | 신·정·무 | 신·정·기 | 신·병·무 |
| 해 | 무·갑·임 | 임·갑 | 계·임·갑 | 무·갑·임 |

- **우리 표와 문헌** — 어느 한 대목과 열두 지지가 모두 같지는 않지만, 지지마다 적어도 한 대목과는 구성이 같습니다.
- **왕지의 여기** — 자의 임·유의 경·오의 병은 「暗藏总诀」 과 「论人元司事」 에 있고 「又地支藏遁歌」 에만 없습니다.
  묘의 갑은 「论人元司事」 에만 있습니다(「暗藏总诀」 은 묘에 을만 적습니다).
- **오의 기토** — 「又地支藏遁歌」 와 「暗藏总诀」 에 있고 「论人元司事」 에는 없습니다. 같은 권 논천간은 기토의
  녹이 오에 있다고(「己禄在午」) 적습니다.
- **해의 무토** — 「论人元司事」 에만 있습니다. 「暗藏总诀」 은 입동 첫 7일을 계수로 적습니다.
- **신의 여기** — 「又地支藏遁歌」 는 무토, 「论人元司事」 는 곤토로 적어 무·기를 글자로 정하지 않습니다. 같은 책이
  인의 간토는 무토라고 풀지만 곤토에는 그런 풀이가 없어, 기토로 읽는 쪽이 생깁니다. 「暗藏总诀」 에는 토가 없습니다.
- **고지의 중기** — 우리 표와 앞의 두 대목은 음간(계·을·정·신), 「论人元司事」 는 양간(임·갑·병·경)입니다.
- **정기** — 「论人元司事」 에서 그 달을 가장 오래 맡는 천간이 우리 정기와 열두 지지 모두 같습니다. 「又地支藏遁歌」
  는 자리를 나누지 않고 적는 순서도 정기를 가리키지 않지만(진은 을, 사는 경이 맨 앞), 우리 정기는 열두 지지 모두
  그 지지의 천간 안에 들어 있습니다. 「暗藏总诀」 은 정기를 정하지 않고, 술의 토를 기토로(「霜降己土十五日」) 적습니다.

지장간을 쓰는 다른 계산(지지의 십신 등)이 정기만 쓰는 한 이 차이에 영향을 받지 않습니다.

여기·중기·정기의 일수 배분(월률분야)은 문헌마다 숫자가 달라 다루지 않습니다. 학파를 고르는 옵션도 없습니다 —
다른 표가 필요하면 `get_hidden_stems` 대신 직접 표를 두세요.

## 대운

대운은 남녀에 따라 방향이 다르므로 `gender` 를 줄 때만 계산합니다. 주지 않으면 `luck_pillars` 는
`None` 입니다.

```python
saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="male")
luck = saju.luck_pillars

luck.forward  # False
luck.start_age  # 1
(luck.start_years, luck.start_months, luck.start_days)  # (0, 7, 9)
[(p.age, p.korean) for p in luck.pillars[:3]]  # [(1, '임인'), (11, '신축'), (21, '경자')]
len(luck.pillars)  # 10
```

| 필드 | 뜻 |
| --- | --- |
| `forward` | 순행이면 `True`. 연간이 양인 남성과 음인 여성은 순행, 나머지는 역행입니다 |
| `start_age` | 첫 대운이 드는 나이(대운수). 출생 순간부터 진행 방향 쪽 가장 가까운 절입까지의 날수를 사흘에 한 살꼴로 셉니다 |
| `start_years` · `start_months` · `start_days` | 반올림하기 전의 대운수를 연·월·일로 푼 값 |
| `pillars` | 월주 다음 간지부터 열 해씩 이어지는 대운. 칸마다 `age`(시작 나이)와 `pillar` 가 있습니다 |

같은 날 태어난 여성은 방향이 반대이고 대운수도 달라집니다.

```python
female = calculate_four_pillars(1987, 3, 8, 7, 40, gender="female").luck_pillars

female.forward, female.start_age  # (True, 9)
[(p.age, p.korean) for p in female.pillars[:3]]  # [(9, '갑진'), (19, '을사'), (29, '병오')]
```

대운만 따로 계산하거나 개수를 바꾸고 싶다면 `get_luck_pillars` 를 직접 부릅니다. 출생 순간은
시간대가 붙은 `datetime` 으로 줍니다.

```python
from datetime import datetime
from zoneinfo import ZoneInfo

from pysaju import get_luck_pillars

direct = get_luck_pillars(
    moment=datetime(1987, 3, 8, 7, 40, tzinfo=ZoneInfo("Asia/Seoul")),
    month_pillar=saju.month,
    year_stem_index=saju.year.stem_index,
    gender="male",
    count=3,
)
direct.pillars == luck.pillars[:3]  # True
```

## 입력 범위와 예외

| 입력 | 받는 범위 |
| --- | --- |
| 양력 날짜 | 1800~2300년 |
| 음력 날짜(`lunar=True`) | 1800~2100년 |
| 시 · 분 | 0~23 · 0~59 |

잘못된 입력은 조용히 넘어가지 않고 예외로 알립니다.

| 상황 | 예외 |
| --- | --- |
| 범위 밖, 달력에 없는 날(2023-02-29), 없는 윤달, 모르는 `day_boundary`·`gender` 값 | `pysaju.InvalidInputError` |
| 정수 자리에 `float`(`2024.0` 포함)·`bool`·문자열 | `TypeError` |
| `true_solar_time` 에 `TrueSolarTime` 이 아닌 값 | `TypeError` |

`InvalidInputError` 는 `ValueError` 를 상속하므로 `except ValueError` 로도 잡힙니다.

```python
from pysaju import InvalidInputError

try:
    calculate_four_pillars(2023, 2, 29, 12, 0)
except InvalidInputError as error:
    caught = error

isinstance(caught, ValueError)  # True
```
