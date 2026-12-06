# API 레퍼런스

pysaju 가 공개하는 이름 전부입니다. 처음이라면 [README](../README.md)의 빠른 시작과
[사주 계산](four-pillars.md) 안내부터 보세요.

모든 이름은 패키지 최상위에서 가져옵니다 — `from pysaju import calculate_four_pillars`. 하위 모듈
경로는 공개 API 가 아니므로 직접 import 하지 마세요.

이 문서는 `tests/test_docs.py` 가 코드와 대조합니다. 공개 이름·함수 시그니처·모델의 필드가
어긋나면 테스트가 실패하므로, 코드를 바꿨다면 여기도 함께 고쳐야 합니다.

- [사주](#사주) · [JSON 직렬화](#json-직렬화) · [십신 · 공망 · 대운](#십신--공망--대운) · [세운 · 월운](#세운--월운) · [일진 · 일운](#일진--일운) · [삼재](#삼재) · [지장간](#지장간) · [12운성](#12운성) · [12신살](#12신살) · [신살](#신살) · [납음오행](#납음오행) · [태원 · 명궁](#태원--명궁) · [오행 분포 · 강약](#오행-분포--강약) · [격국](#격국) · [용신](#용신) · [합·충·형·파·해](#합충형파해) · [오행 · 음양](#오행--음양)
- [양력 · 음력](#양력--음력) · [24절기 · 태양](#24절기--태양)
- [모델](#모델) · [옵션과 타입 별칭](#옵션과-타입-별칭) · [상수](#상수) · [예외](#예외)

---

## 사주

### `calculate_four_pillars`

```py
calculate_four_pillars(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int | None = None,
    *,
    lunar: bool = False,
    leap_month: bool = False,
    true_solar_time: TrueSolarTime | None = None,
    day_boundary: DayBoundary = "midnight",
    gender: Gender | None = None,
) -> SajuResult | ThreePillarsResult
```

생년월일시로 사주팔자를 계산합니다. 생시를 모르면 시·분을 빼고 날짜만 넘겨 연·월·일주를 받습니다. 안내:
[사주 계산](four-pillars.md), [생시를 모를 때](four-pillars.md#생시를-모를-때).

| 인자 | 설명 |
| --- | --- |
| `year` · `month` · `day` | 출생 날짜. 양력은 1800~2300년, 음력은 1800~2100년 |
| `hour` · `minute` | 한국에서 기록된 출생 시각(0~23, 0~59). 둘 다 생략하거나 `None` 이면 생시를 모르는 것으로 봅니다 |
| `lunar` | `True` 면 날짜를 음력으로 읽습니다 |
| `leap_month` | 음력 윤달이면 `True` |
| `true_solar_time` | [`TrueSolarTime`](#truesolartime) 을 주면 일주·시주를 출생지 진태양시로 판정합니다. `None` 이면 입력 시각을 그때 한국 시계의 규칙(서머타임·옛 표준시)으로 읽어 절입과 비교하고, 일주·시주는 그 시대의 표준시(서머타임 한 시간만 뺀 시계)로 판정합니다 |
| `day_boundary` | 23시대 출생의 날짜 기준. [`DayBoundary` 값](#dayboundary-값) 참조 |
| `gender` | `"male"`·`"female"` 을 주면 대운도 계산합니다 |

| | |
| --- | --- |
| 반환 | 시·분을 모두 정수로 주면 [`SajuResult`](#sajuresult), 둘 다 생략(`None`)하면 [`ThreePillarsResult`](#threepillarsresult). 오버로드로 나뉘어 있어 타입 검사기도 두 반환형을 구분합니다 |
| 예외 | 값이 범위를 벗어나거나 없는 날짜·윤달이면 [`InvalidInputError`](#invalidinputerror), 타입이 틀리면 `TypeError` |

생시를 모를 때의 규칙입니다.

| 호출 | 결과 |
| --- | --- |
| 시·분을 모두 생략(`None`) | 그날 있을 수 있던 모든 출생 순간에서 연·월·일주가 같으면 [`ThreePillarsResult`](#threepillarsresult). 시각을 하나 골라 대입하지 않습니다 |
| 그날 안에서 기둥이 갈림 | `InvalidInputError` — 갈리는 기둥과 원인을 메시지에 적습니다. 입춘이 든 날은 연주·월주, 다른 절(節)이 든 날은 월주, 서머타임 시기(0시대 기록이 표준시로 전날)는 일주. 중기(춘분 등)는 달을 바꾸지 않아 괜찮고, 절입이 그날 0시 정각이면 그날 전부가 새 달입니다 |
| 시·분 가운데 하나만 줌 | `InvalidInputError`(불완전한 시각). 준 쪽이 `bool`·`float` 처럼 타입이 틀리면 `TypeError` |
| `true_solar_time` 또는 `day_boundary="jasi"`·`"splitJasi"` 와 함께 | `InvalidInputError` — 보정할 시각이 없고 23시대 출생인지 알 수 없습니다. `"midnight"`(기본)은 됩니다 |

### `calculate_four_pillars_from_datetime`

```py
calculate_four_pillars_from_datetime(
    birth: datetime,
    *,
    longitude: float | None = None,
    equation_of_time: bool = True,
    day_boundary: DayBoundary = "midnight",
    gender: Gender | None = None,
) -> SajuResult
```

시간대가 붙은 `datetime` 으로 사주팔자를 계산합니다 — 한국 밖에서 태어났거나 다른 시간대의 시계로 기록된 출생. 안내:
[해외에서 태어났을 때](four-pillars.md#해외에서-태어났을-때).

| 인자 | 설명 |
| --- | --- |
| `birth` | 출생지 벽시계의 양력 날짜·시각과 그 시간대(`tzinfo`). 연도는 1800~2300년(벽시계 날짜 기준), 초 아래는 버립니다 |
| `longitude` | `None`(기본)이면 일주·시주를 그 순간 출생지 시계에서 서머타임(`dst()` 가 양수일 때 그만큼)만 걷어 낸 표준시로 판정합니다. `dst()` 가 `None` 인 고정 오프셋은 벽시계 그대로입니다. 출생지 경도(동경 +, 서경 −, −180~180)를 주면 그 해시계(진태양시)로 판정합니다. 기본 경도는 없으니 한국 경도도 `127.5` 처럼 직접 줍니다 |
| `equation_of_time` | 진태양시에 균시차를 넣을지(기본 `True`). `longitude` 를 줄 때만 쓰이고, 경도 없이 `False` 를 주면 `InvalidInputError` 입니다 |
| `day_boundary` · `gender` | [`calculate_four_pillars`](#calculate_four_pillars) 와 같습니다 |

| | |
| --- | --- |
| 반환 | [`SajuResult`](#sajuresult)(생시를 모르면 [`calculate_four_pillars_from_date`](#calculate_four_pillars_from_date)). 연주·월주는 `birth` 가 가리키는 순간으로 정하므로 같은 순간이면 시간대와 상관없이 같습니다. `Asia/Seoul` 을 붙이면 같은 연·월·일·시·분을 `calculate_four_pillars` 에 넣은 결과와 같습니다 — 단 서머타임이 끝나며 두 번 나온 시각은 `fold=0`(앞 순간)일 때만이고, `fold=1`(뒤 순간)은 한국 기록 입력으로는 나타낼 수 없는 이 함수만의 입력입니다. 현지에 없던 시각(시계가 앞으로 뛴 구간)은 같은 순간의 실제 벽시계로 날짜·시진을 정합니다. 같은 순간이라도 출생지 시간대가 다르면 일주·시주는 달라질 수 있습니다 |
| 예외 | 시간대가 없는(naive) `datetime`·`datetime` 이 아닌 값, 수가 아닌 `longitude`, `bool` 이 아닌 `equation_of_time` 은 `TypeError`. 연도가 범위 밖, `longitude` 가 −180~180 밖, 경도 없이 `equation_of_time=False` 면 [`InvalidInputError`](#invalidinputerror) |

### `calculate_four_pillars_from_date`

```py
calculate_four_pillars_from_date(
    birth_date: date,
    zone: tzinfo,
    *,
    gender: Gender | None = None,
) -> ThreePillarsResult
```

출생지 시간대의 양력 날짜만 알 때(생시를 모름) 연주·월주·일주를 계산합니다. 안내:
[생시를 모르는 해외 출생](four-pillars.md#생시를-모르는-해외-출생).

| 인자 | 설명 |
| --- | --- |
| `birth_date` | 출생지 달력의 양력 날짜(`datetime.date`, 1800~2300년). 시각까지 담긴 `datetime` 은 받지 않습니다 |
| `zone` | 출생지 시간대(`tzinfo`). 일주는 그 순간 출생지 시계에서 서머타임(`dst()` 가 양수일 때 그만큼)만 걷어 낸 표준시의 날짜이고, `dst()` 가 `None` 인 고정 오프셋은 벽시계 그대로입니다 |
| `gender` | 주면 대운의 방향과 간지 순서를 함께 냅니다 |

| | |
| --- | --- |
| 반환 | 그날 출생지 시계가 그 날짜를 가리킨 모든 순간에서 세 기둥이 같으면 [`ThreePillarsResult`](#threepillarsresult). `Asia/Seoul` 을 붙이면 날짜만 넘긴 [`calculate_four_pillars`](#calculate_four_pillars) 와 같습니다 |
| 예외 | 그날 안에서 기둥이 갈리거나(절입, 서머타임 시기의 일주) 시계가 그날을 건너뛰었으면 [`InvalidInputError`](#invalidinputerror) — 원인을 메시지에 적습니다. 연도가 범위 밖이어도 `InvalidInputError`. `date` 가 아닌 값(`datetime` 포함), `tzinfo` 가 아니거나 `utcoffset()` 이 `None` 인 시간대는 `TypeError` |

### `four_pillars_to_string`

```py
four_pillars_to_string(pillars: FourPillars) -> str
```

네 기둥을 `"정묘연주, 계묘월주, 병진일주, 임진시주"` 형식의 문자열로 만듭니다. `str(pillars)` 와
같습니다.

---

## JSON 직렬화

결과 모델을 JSON 으로 옮깁니다. 안내: [JSON 으로 내보내기](four-pillars.md#json-으로-내보내기).

### `to_json_dict`

```py
to_json_dict(value: object) -> dict[str, JsonValue]
```

pysaju 가 공개한 결과 모델 하나(`SajuResult`·`ThreePillarsResult`·`LuckPillar`·`YearlyLuck`·`SolarTerm`·`LunarDate`
… [모델](#모델)의 어느 것이든)를 JSON 이 표현하는 값만으로 된 새 `dict` 로 풉니다. 부를 때마다 새로 만들므로 고쳐도
결과 모델은 그대로입니다. 공개 모델을 상속한 클래스는 가장 가까운 공개 부모의 모양으로 옮기고, 하위 클래스가 더한
필드는 싣지 않습니다.

| 모델의 값 | JSON 쪽 값 |
| --- | --- |
| 모델(데이터클래스) | 객체. 키는 필드 이름을 선언 순서대로, 그 뒤에 `SajuResult` 의 파생 기둥 프로퍼티 `taiwon`·`myeonggung`, 표기 프로퍼티 `korean`·`hanja` 가 있으면 함께(기둥·격국·신살·대운 칸 …). `gains`·`total` 처럼 필드에서 바로 셀 수 있는 프로퍼티는 싣지 않습니다 |
| `ThreePillarsResult`·`ThreePillars`·`ThreePillarYongsin` | 이 세 모델의 **직접 키**만 네 기둥 쪽 짝(`SajuResult`·`FourPillars`·`Yongsin`)과 같은 순서로. 판정 보류 자리(`hour`·`strength`·`balance`·`myeonggung`)는 `null`. 안에 든 차트(세 자리)와 대운(`LuckPillarOrder`)은 세 기둥 쪽 모양 그대로입니다 |
| `tuple` | 배열 |
| `datetime` | ISO 8601 문자열, UTC 오프셋 포함(`"2025-03-20T09:01:00+00:00"`). 시간대가 없는(naive) 값은 오프셋을 적을 수 없어 `TypeError` |
| `str`·`int`·`bool`·`None` | 그대로 |

| | |
| --- | --- |
| 반환 | `dict[str, JsonValue]` — `JsonValue` 는 `dict[str, JsonValue] \| list[JsonValue] \| str \| int \| float \| bool \| None` 인 타입 별칭입니다 |
| 예외 | 공개 모델이 아니면 `TypeError` — 내부 계산 객체, 모델의 튜플(`get_solar_terms_of_year` 의 결과 등)도 마찬가지이니 `[to_json_dict(t) for t in terms]` 처럼 하나씩 옮기세요. 모델 안에 naive `datetime` 이 있어도 `TypeError` |

JSON 에서 모델을 다시 만드는 역방향은 없습니다.

### `to_json`

```py
to_json(value: object, *, indent: int | None = None) -> str
```

[`to_json_dict`](#to_json_dict) 의 결과를 JSON 문자열로 적습니다. 한글·한자는 `\uXXXX` 로 바꾸지 않고 그대로 둡니다.
`indent` 는 `None`(한 줄) 또는 0~16 의 정수이고, 범위 밖이면 `InvalidInputError`, `int` 가 아니면(`bool`·`float`
포함) `TypeError` 입니다.

---

## 십신 · 공망 · 대운

### `get_ten_god`

```py
get_ten_god(day_master: str, target: str) -> TenGod
```

일간 `day_master` 에서 본 천간 `target` 의 십신. 문자열이 아니면 `TypeError`, 한글 천간(갑~계)이 아니면 `InvalidInputError`.

### `get_branch_ten_god`

```py
get_branch_ten_god(day_master: str, branch: str) -> TenGod
```

일간 `day_master` 에서 본 지지 `branch` 의 십신. 지장간의 본기로 계산합니다.

### `get_ten_god_chart`

```py
get_ten_god_chart(pillars: FourPillars) -> TenGodChart
```

사주 여덟 글자의 십신을 [`TenGodChart`](#tengodchart) 로 돌려줍니다. 일간 자리는 `"일간"` 입니다.

### `get_void_branches`

```py
get_void_branches(day_stem: str, day_branch: str) -> tuple[EarthlyBranch, EarthlyBranch]
```

일주(일간·일지) 기준 공망 지지 두 개. 일주가 속한 순(旬)에서 짝을 이루지 못하고 남는 두
지지입니다. 60갑자에 없는 조합(갑축 등)은 `InvalidInputError`.

### `get_luck_pillars`

```py
get_luck_pillars(
    *,
    moment: datetime,
    month_pillar: Pillar,
    year_stem_index: int,
    gender: str,
    count: int = 10,
) -> LuckPillarInfo
```

대운을 계산합니다. 보통은 `calculate_four_pillars` 에 `gender` 를 넘겨 받는 편이 간단합니다.

| 인자 | 설명 |
| --- | --- |
| `moment` | 출생의 절대 순간. 시간대가 붙은 `datetime` 이어야 합니다 |
| `month_pillar` | 월주 |
| `year_stem_index` | 연간의 인덱스(갑=0 … 계=9) |
| `gender` | `"male"` 또는 `"female"` |
| `count` | 만들 대운 개수(1~120) |

마지막 대운의 교운 순간(`LuckPillar.start`)이 9999년을 넘으면 `datetime` 으로 나타낼 수 없어
`InvalidInputError` 입니다. 교운 순간을 정하는 규칙은 [사주 계산의 대운 절](four-pillars.md#대운).

### `get_small_luck`

```py
get_small_luck(
    saju: SajuResult | ThreePillarsResult,
    age: int,
    *,
    method: SmallLuckMethod = "hour",
) -> SmallLuck
```

`age` 세(세는나이, 태어난 해가 1세)의 소운을 돌려줍니다. 안내: [소운](four-pillars.md#소운).

| 인자 | 설명 |
| --- | --- |
| `saju` | `gender` 를 넘겨 이 라이브러리가 계산한 사주. 소운의 방향이 남녀로 갈려 성별 없는 사주는 `InvalidInputError` 입니다. 고정 시작(`"fixed"`)의 남녀는 대운 방향과 연간의 음양에서 되짚으므로, 연주를 손으로 바꾼 결과(`dataclasses.replace` 등)를 넘기면 남녀를 거꾸로 읽습니다 |
| `age` | 세는나이(태어난 해가 1세) 1~120 |
| `method` | [`SmallLuckMethod` 값](#smallluckmethod-값). `"hour"`(기본)는 시주에서 대운과 같은 방향으로, `"fixed"` 는 남자 병인 순행·여자 임신 역행 |

| | |
| --- | --- |
| 반환 | [`SmallLuck`](#smallluck) |
| 예외 | `age` 가 범위 밖이거나 모르는 `method` 문자열, 성별 없는 사주, 생시를 모르는 사주에 `"hour"` 면 [`InvalidInputError`](#invalidinputerror). `age` 가 `int` 가 아니면(`bool`·`float` 포함), `method` 가 문자열이 아니면, `saju` 가 사주 결과가 아니면 `TypeError` |

---

## 세운 · 월운

사주 계산 결과(`SajuResult`, 생시를 모르면 `ThreePillarsResult`)와 사주 연도를 받아 그해·그달의 운을 돌려줍니다.
규칙과 범위의 이유는 [사주 계산의 세운과 월운 절](four-pillars.md#세운과-월운). `year` 는 1800~2300년이고, 범위 밖은
`InvalidInputError`, `int` 가 아니면(`bool`·`float` 포함) `TypeError`, `saju` 가 `SajuResult`·`ThreePillarsResult` 가
아니면 `TypeError` 입니다. `ThreePillarsResult` 는 교운 순간을 알 수 없어 `luck_pillar` 가 늘 `None` 입니다.

### `get_yearly_luck`

```py
get_yearly_luck(saju: SajuResult | ThreePillarsResult, year: int) -> YearlyLuck
```

`year` 년 세운 — 그해 입춘부터 다음 해 입춘 전까지. [`YearlyLuck`](#yearlyluck) 을 돌려줍니다.

### `get_monthly_luck`

```py
get_monthly_luck(saju: SajuResult | ThreePillarsResult, year: int) -> tuple[MonthlyLuck, ...]
```

`year` 년 세운 안의 열두 달(인월 ~ 축월, 시간순) 월운. 축월은 `year + 1` 년 소한에 시작합니다.
[`MonthlyLuck`](#monthlyluck) 의 튜플입니다.

---

## 일진 · 일운

양력 날짜 하루의 간지(일진)와, 그날이 사주에 주는 운(일운)을 돌려줍니다. 규칙은
[사주 계산의 일진과 일운 절](four-pillars.md#일진과-일운). 날짜는 1~9999년의 양력(그레고리력을 그 앞으로도 늘려 센
달력)이고, 달력에 없는 날·범위 밖은 `InvalidInputError`, `int` 가 아니면(`bool`·`float` 포함) `TypeError`, `saju` 가
`SajuResult`·`ThreePillarsResult` 가 아니면 `TypeError` 입니다.

### `get_day_pillar`

```py
get_day_pillar(year: int, month: int, day: int) -> Pillar
```

그날의 일진을 [`Pillar`](#pillar) 로 돌려줍니다. 하루는 달력의 자정에 시작합니다. 기본 관법(`"midnight"`) 사주의
일주는 출생 날짜의 일진이지만, `jasi` 관법의 23시대 출생과 서머타임 시기의 0시대 기록은 날짜가 넘어가 일주가 다릅니다
([일진과 일운](four-pillars.md#일진과-일운)).

### `get_daily_luck`

```py
get_daily_luck(saju: SajuResult | ThreePillarsResult, year: int, month: int, day: int) -> DailyLuck
```

그날의 일운. [`DailyLuck`](#dailyluck) 을 돌려줍니다.

---

## 삼재

태어난 해의 지지(띠)로 삼재가 드는 세 해를 구합니다. 「동국세시기」의 삼재법을 따르고, 해석·길흉 문장은 넣지
않습니다. 근거 문헌과 띠·해를 어느 때부터 셀지는 [사주 계산의 삼재 절](four-pillars.md#삼재)에 있습니다.

### `get_three_disaster_branches`

```py
get_three_disaster_branches(year_branch: str) -> tuple[EarthlyBranch, EarthlyBranch, EarthlyBranch]
```

연지(띠) `year_branch` 로 태어난 사람에게 삼재가 드는 세 해의 지지를 들삼재·눌삼재·날삼재 순으로 돌려줍니다. 한글
지지가 아니면 `InvalidInputError`, 문자열이 아니면 `TypeError`.

### `get_three_disaster`

```py
get_three_disaster(year_branch: str, year: int) -> ThreeDisasterStage | None
```

`year` 년(1~9999)이 삼재 몇째 해인지 — `"들삼재"`·`"눌삼재"`·`"날삼재"`, 삼재가 아니면 `None`. 그해의 지지는 그해
간지로 셉니다. `year_branch` 가 한글 지지가 아니거나 `year` 가 범위 밖이면 `InvalidInputError`, `year_branch` 가 문자열이
아니거나 `year` 가 `int` 가 아니면(`bool`·`float` 포함) `TypeError`.

---

## 지장간

지지마다 숨은 천간(지장간)을 여기(餘氣)·중기(中氣)·정기(正氣)로 나눠 돌려줍니다. 어떤 표를 쓰는지와
문헌마다 다른 곳은 [사주 계산의 지장간 절](four-pillars.md#지장간)에 있습니다. 네 기둥 전체는
`calculate_four_pillars` 결과의 `hidden_stems`·`hidden_stem_ten_gods` 로 받습니다.

### `get_hidden_stems`

```py
get_hidden_stems(branch: str) -> HiddenStems
```

지지 `branch` 의 지장간을 [`HiddenStems`](#hiddenstems) 로 돌려줍니다. 한글 지지(자~해)가 아니면
`InvalidInputError`.

### `get_hidden_stem_ten_gods`

```py
get_hidden_stem_ten_gods(day_master: str, branch: str) -> HiddenStemTenGods
```

일간 `day_master` 에서 본 지지 `branch` 의 지장간 각각의 십신을 [`HiddenStemTenGods`](#hiddenstemtengods)
로 돌려줍니다. 정기의 십신은 [`get_branch_ten_god`](#get_branch_ten_god) 과 같습니다.

---

## 12운성

천간이 지지에서 놓이는 12운성(장생·목욕·관대·건록·제왕·쇠·병·사·묘·절·태·양)을 돌려줍니다. 기본은 양생음사·
화토동법이고, 다른 관법은 키워드 인자로 고릅니다([관법 값](#yindirection--earthfollows-값)). 표와 근거 문헌은
[사주 계산의 12운성 절](four-pillars.md#12운성)에 있습니다. 일간 기준 네 지지의 12운성은 `calculate_four_pillars`
결과의 `twelve_stages` 로도 받습니다.

### `get_twelve_stage`

```py
get_twelve_stage(
    stem: str,
    branch: str,
    *,
    yin_direction: YinDirection = "reverse",
    earth_follows: EarthFollows = "fire",
) -> TwelveStage
```

천간 `stem` 이 지지 `branch` 에서 놓이는 단계. 한글 천간·지지가 아니거나 모르는 관법 문자열이면
`InvalidInputError`, 문자열이 아니면 `TypeError`. 각 기둥의 자기 천간으로 보는 좌법은 기둥마다 이 함수를 부르면 됩니다.

### `get_twelve_stage_chart`

```py
get_twelve_stage_chart(
    pillars: FourPillars,
    *,
    yin_direction: YinDirection = "reverse",
    earth_follows: EarthFollows = "fire",
) -> TwelveStageChart
```

일간에서 본 네 지지(연지·월지·일지·시지)의 12운성을 [`TwelveStageChart`](#twelvestagechart) 로 돌려줍니다.
`SajuResult` 를 그대로 넘길 수 있고, 기본 관법이면 결과의 `twelve_stages` 와 같습니다. `FourPillars` 가 아니면
`TypeError`.

---

## 12신살

기준 지지가 속한 삼합에서 본 12신살(겁살·재살·천살·지살·연살·월살·망신·장성·반안·역마·육해·화개)을 돌려줍니다.
이름은 현대 한국 통용 체계이고, 해석·길흉 문장은 넣지 않습니다. 표·자리별 근거 문헌·출처 수준은
[사주 계산의 12신살 절](four-pillars.md#12신살)에 있습니다. 연지 기준 네 지지의 12신살은 `calculate_four_pillars`
결과의 `twelve_spirits` 로도 받습니다.

### `get_twelve_spirit`

```py
get_twelve_spirit(branch: str, *, base_branch: str) -> TwelveSpirit
```

기준 지지 `base_branch` 가 속한 삼합에서 본 지지 `branch` 의 신살. 대운·세운의 지지도 이 함수에 연지(또는 일지)를
기준으로 넘겨 봅니다. 한글 지지가 아니면 `InvalidInputError`, 문자열이 아니면 `TypeError`.

### `get_twelve_spirit_chart`

```py
get_twelve_spirit_chart(pillars: FourPillars, *, base: SpiritBase = "year") -> TwelveSpiritChart
```

네 지지(연지·월지·일지·시지)의 12신살을 [`TwelveSpiritChart`](#twelvespiritchart) 로 돌려줍니다. `base` 는
`"year"`(연지 기준, 기본)·`"day"`(일지 기준) 입니다([`SpiritBase` 값](#spiritbase-값)). `SajuResult` 를 그대로 넘길 수 있고, 기본값이면 결과의
`twelve_spirits` 와 같습니다. `FourPillars` 가 아니면 `TypeError`, `base` 가 문자열이 아니면 `TypeError`, `"year"`·`"day"` 가 아닌
문자열이면 `InvalidInputError`.

---

## 신살

일주·일간·월지를 기준으로 성립을 보는 신살 아홉(괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여)을 찾습니다. 지지마다 이름 하나를
붙이는 [12신살](#12신살)과 다른 묶음이고, 성립한 신살만 놓인 기둥과 함께 냅니다. 해석·길흉 문장은 넣지 않습니다.
표·근거 문헌·이문은 [사주 계산의 신살 절](four-pillars.md#신살)에 있습니다. 기본 관법의 결과는
`calculate_four_pillars` 결과의 `spirits` 로도 받습니다.

### `find_spirits`

```py
find_spirits(pillars: FourPillars | ThreePillars, *, extra: Mapping[str, Pillar] | None = None, base: SpiritBase = "day", noble_geng: NobleGeng = "ox_goat", blade: BladeRule = "yang", literary_xin: LiteraryXin = "dog") -> tuple[Spirit, ...]
```

성립한 신살을 [`Spirit`](#spirit) 의 튜플로, `SPIRITS` 순서(괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여)로 돌려줍니다. 하나도
없으면 빈 튜플입니다. 뒤의 넷(천덕·월덕합·천덕합·금여)은 v0.5.0 다음에 더해졌습니다 — 앞 다섯의 판정과 순서는 그대로이고,
결과 튜플을 통째로 비교하는 코드는 새 이름을 함께 다뤄야 합니다([v0.5.0 까지와 달라진 점](four-pillars.md#신살)). `noble_geng` 은 기준 천간이 경일 때의 천을귀인 자리, `blade` 는 양인을 낼 천간, `literary_xin` 은
기준 천간이 신일 때의 문창 자리입니다([`NobleGeng` · `BladeRule` · `LiteraryXin` 값](#noblegeng--bladerule--literaryxin-값)). `base` 는
천을귀인·양인·문창·금여를 셀 천간으로 `"day"`(일간, 기본)·`"year"`(연간)입니다([`SpiritBase` 값](#spiritbase-값)) — 괴강·월덕·천덕·월덕합·천덕합은
그대로이고, 연간 기준이면 연지는 세지 않고 월·일·시 지지만 봅니다. 안내: [연간으로 보기](four-pillars.md#연간으로-보기). `SajuResult` 를 그대로 넘길 수 있고, 기본값이면 결과의
`spirits` 와 같습니다. 생시를 모르는 세 기둥(`ThreePillars`·`ThreePillarsResult`)이면 연·월·일 기둥만 봅니다.

`extra` 는 함께 볼 운의 기둥들입니다([`find_relations`](#find_relations) 의 `extra` 와 같은 모양 — 키는 위치 이름, 값은
`Pillar`). 기준(일주·일간·월지)은 원국에서만 정하고, `extra` 의 기둥은 신살이 놓이는 자리로만 더해져 `positions` 에 원국
기둥 다음, 넣은 순서대로 들어갑니다. 안내: [운의 기둥과 함께 보기](four-pillars.md#운의-기둥과-함께-보기).

`FourPillars`·`ThreePillars` 가 아니면 `TypeError`, 옵션이 문자열이 아니면 `TypeError`, 모르는 문자열이면 `InvalidInputError`.
`extra` 가 `Mapping` 이 아니거나 키가 `str` 이 아니거나 값이 `Pillar` 가 아니면 `TypeError`, 키가 빈 문자열이거나
`"year"`·`"month"`·`"day"`·`"hour"` 와 겹치면 `InvalidInputError`.

---

## 납음오행

60갑자 서른 쌍의 납음(해중금·노중화 …)을 돌려줍니다. 표와 근거는 [사주 계산의 납음오행 절](four-pillars.md#납음오행)에
있습니다. 네 기둥의 납음은 `calculate_four_pillars` 결과의 `nayin` 으로도 받습니다.

### `get_nayin`

```py
get_nayin(stem: str, branch: str) -> Nayin
```

간지 `stem`·`branch` 의 [`Nayin`](#nayin). 한글 천간·지지가 아니거나 60갑자에 없는 짝(갑축 등)이면 `InvalidInputError`.

### `get_nayin_chart`

```py
get_nayin_chart(pillars: FourPillars) -> NayinChart
```

네 기둥 각각의 납음을 [`NayinChart`](#nayinchart) 로 돌려줍니다. `SajuResult` 를 그대로 넘길 수 있고 결과의 `nayin` 과
같습니다. `FourPillars` 가 아니면 `TypeError`.

---

## 태원 · 명궁

네 기둥에서 산술로 얻는 보조 기둥입니다. 규칙과 근거는 [사주 계산의 태원과 명궁 절](four-pillars.md#태원과-명궁)에 있고,
사주 결과의 `taiwon`·`myeonggung` 으로도 받습니다.

### `get_taiwon`

```py
get_taiwon(stem: str, branch: str) -> Pillar
```

월주 `stem`·`branch` 의 태원 — 월간의 다음 천간과 월지에서 세 칸 뒤 지지(갑인 → 을사). 한글 천간·지지가 아니거나
60갑자에 없는 짝이면 `InvalidInputError`, 문자열이 아니면 `TypeError`.

### `get_myeonggung`

```py
get_myeonggung(year_stem: str, month_branch: str, hour_branch: str) -> Pillar
```

연간·월지·시지의 명궁(「삼명통회」 論坐命宫). 정월(인월)을 자에 두고 달마다 한 칸씩 거꾸로 놓은 달 자리에 시지를 얹어
순행해 묘가 닿는 지지를 고르고, 연간의 오호둔으로 천간을 붙입니다(갑년 진월 술시 → 정묘). 한글 천간·지지가 아니면
`InvalidInputError`, 문자열이 아니면 `TypeError`.

---

## 오행 분포 · 강약

오행 글자 수, 천간의 통근, 지장간의 투출, 일간의 강약을 돌려줍니다. 기준과 한계는
[사주 계산의 오행 분포와 강약 절](four-pillars.md#오행-분포와-강약)에 있습니다. 기본 관법의 오행 분포와 강약은
`calculate_four_pillars` 결과의 `element_counts`·`strength` 로도 받습니다. `get_element_counts`·`find_roots`·
`find_revealed_stems` 는 생시를 모르는 세 기둥(`ThreePillars`·`ThreePillarsResult`)도 받아 연·월·일 안에서만 셉니다.
`get_day_master_strength` 는 네 기둥만 받습니다. 받지 않는 값이면 `TypeError` 입니다.

### `get_element_counts`

```py
get_element_counts(pillars: FourPillars | ThreePillars, *, basis: ElementBasis = "characters") -> ElementCounts
```

오행마다 글자 수를 [`ElementCounts`](#elementcounts) 로. `basis` 는 `"characters"`(여덟 글자, 기본)·`"hidden_stems"`(천간 넷과
지장간 천간 전부)이고, 세 기둥이면 여섯 글자(합계 6)·세 천간과 세 지지의 지장간을 셉니다. 문자열이 아니면 `TypeError`, 모르는 문자열이면 `InvalidInputError`.

### `find_roots`

```py
find_roots(pillars: FourPillars | ThreePillars) -> tuple[Root, ...]
```

천간 넷의 통근을 [`Root`](#root) 로. 천간 연→시, 지지 연→시, 정기·중기·여기 순서. 뿌리가 없으면 빈 튜플입니다.

### `find_revealed_stems`

```py
find_revealed_stems(pillars: FourPillars | ThreePillars) -> tuple[Reveal, ...]
```

지장간의 투출을 [`Reveal`](#reveal) 로. 지지 연→시, 정기·중기·여기 순서. 투출이 없으면 빈 튜플입니다.

### `get_day_master_strength`

```py
get_day_master_strength(pillars: FourPillars, *, method: StrengthMethod = "gains") -> DayMasterStrength
```

일간의 강약을 [`DayMasterStrength`](#daymasterstrength) 로. `method` 는 `"gains"`(득령·득지·득세 둘 이상, 기본)·
`"majority"`(일간을 뺀 일곱 글자 가운데 넷 이상)이고 문자열이 아니면 `TypeError`, 모르는 문자열이면 `InvalidInputError`.

---

## 격국

월령으로 정한 격국을 돌려줍니다. 순서와 한계는 [사주 계산의 격국 절](four-pillars.md#격국)에 있습니다. 기본 관법의 격국은
`calculate_four_pillars` 결과의 `gyeokguk` 로도 받습니다.

### `get_gyeokguk`

```py
get_gyeokguk(pillars: FourPillars, *, source: GyeokgukSource = "revealed") -> Gyeokguk
```

격국을 [`Gyeokguk`](#gyeokguk) 로. `source` 는 `"revealed"`(투출 우선, 기본)·`"main"`(늘 정기)이고 문자열이 아니면 `TypeError`,
모르는 문자열이면 `InvalidInputError`. `FourPillars`(`SajuResult` 포함)가 아니면 `TypeError`.

---

## 용신

억부용신과 조후용신 후보를 돌려줍니다. 규칙과 표, 한계는 [사주 계산의 용신 절](four-pillars.md#용신)에 있습니다. 기본 관법의
후보는 `calculate_four_pillars` 결과의 `yongsin` 으로도 받습니다. `get_climate_yongsin` 은 생시를 모르는 세
기둥(`ThreePillars`·`ThreePillarsResult`)도 받고, 나머지 둘은 `FourPillars`(`SajuResult` 포함)만 받습니다. 받지 않는 값이면
`TypeError` 입니다.

### `get_balance_yongsin`

```py
get_balance_yongsin(pillars: FourPillars, *, method: StrengthMethod = "gains") -> BalanceYongsin
```

억부용신 후보를 [`BalanceYongsin`](#balanceyongsin) 으로. `method` 는 일간 강약을 가르는 방법(`"gains"`·`"majority"`)이고
문자열이 아니면 `TypeError`, 모르는 문자열이면 `InvalidInputError`.

### `get_climate_yongsin`

```py
get_climate_yongsin(pillars: FourPillars | ThreePillars) -> ClimateYongsin
```

「궁통보감」 의 일간·월지 칸에서 조후용신 후보를 [`ClimateYongsin`](#climateyongsin) 으로. 세 기둥이면 후보는 같고
`revealed` 는 알려진 세 천간에서만 찾습니다.

### `get_yongsin`

```py
get_yongsin(pillars: FourPillars, *, method: StrengthMethod = "gains") -> Yongsin
```

두 후보를 [`Yongsin`](#yongsin) 하나로. `method` 는 억부용신의 강약을 가르는 방법입니다.

---

## 합·충·형·파·해

기둥 사이의 천간합·천간충·육합·삼합·반합·방합·충·형·파·해를 찾습니다. 관계가 있는지만 내고 해석·길흉·합화 성립
여부는 판정하지 않습니다. 표·규칙·근거 문헌은 [사주 계산의 합·충·형·파·해 절](four-pillars.md#합충형파해)에 있습니다.
네 기둥 사이의 관계(기본 관법)는 `calculate_four_pillars` 결과의 `relations` 로도 받습니다.

### `find_relations`

```py
find_relations(
    pillars: FourPillars | ThreePillars,
    *,
    extra: Mapping[str, Pillar] | None = None,
    half_combination: HalfCombinationRule = "cardinal",
    punishment: PunishmentRule = "pair",
) -> tuple[Relation, ...]
```

네 기둥과 `extra` 의 기둥들을 한데 모아, 두 자리·세 자리 조합마다 관계를 [`Relation`](#relation) 으로 돌려줍니다.
`SajuResult` 를 그대로 넘길 수 있고, 생시를 모르는 세 기둥(`ThreePillars`·`ThreePillarsResult`)이면 연·월·일 사이에서만
찾습니다(`"hour"` 는 그래도 `extra` 의 키로 쓸 수 없습니다). `extra` 의 키는 위치 이름(예: `"luck"`·`"year_luck"`)이고 값은
[`Pillar`](#pillar) 입니다 — `extra` 끼리의 관계도 나옵니다. 순서는 `RELATION_KINDS` 순서, 같은 종류 안에서는 구성원
위치를 기둥 순서(연·월·일·시, 이어서 `extra` 를 넣은 순서)로 놓고 사전식으로 비교한 순서입니다. 관법 값은
[`HalfCombinationRule` · `PunishmentRule` 값](#halfcombinationrule--punishmentrule-값).

`pillars` 가 `FourPillars`·`ThreePillars` 가 아니거나, `extra` 가 `Mapping` 이 아니거나, 키가 `str` 이 아니거나, 값이 `Pillar` 가
아니면 `TypeError`. 키가 빈 문자열이거나 `"year"`·`"month"`·`"day"`·`"hour"` 와 겹치거나, 모르는 관법 문자열이면
`InvalidInputError`. 관법 값이 문자열이 아니면 `TypeError`.

---

## 오행 · 음양

```py
get_heavenly_stem_element(stem: str) -> FiveElement
get_earthly_branch_element(branch: str) -> FiveElement
get_heavenly_stem_yin_yang(stem: str) -> YinYang
get_earthly_branch_yin_yang(branch: str) -> YinYang
```

| 함수 | 반환 |
| --- | --- |
| `get_heavenly_stem_element` | 천간의 오행 |
| `get_earthly_branch_element` | 지지의 오행 |
| `get_heavenly_stem_yin_yang` | 천간의 음양 — 천간 순서에서 홀수 번째(갑·병·무·경·임)가 양 |
| `get_earthly_branch_yin_yang` | 지지의 음양 — 지지 순서에서 홀수 번째(자·인·진·오·신·술)가 양 |

---

## 양력 · 음력

안내: [양력·음력과 24절기](calendar.md#양력과-음력).

### `solar_to_lunar`

```py
solar_to_lunar(year: int, month: int, day: int) -> LunarDate
```

양력 날짜를 음력으로 바꿉니다. 범위 밖이거나 없는 날짜면 `InvalidInputError`.

### `lunar_to_solar`

```py
lunar_to_solar(year: int, month: int, day: int, leap_month: bool = False) -> SolarDate
```

음력 날짜를 양력으로 바꿉니다. 윤달이면 `leap_month=True`. 음력 1391~2100년을 받고, 그해에 없는
윤달이나 그달에 없는 날이면 `InvalidInputError`.

### `is_valid_solar_date`

```py
is_valid_solar_date(year: object, month: object, day: object) -> bool
```

1~9999년 사이에 실제로 있는 양력(그레고리력) 날짜인지 돌려줍니다. 예외를 내지 않으며, 정수가 아닌 인자(`bool`, `2024.0` 같은
`float` 포함)는 `False` 입니다.

---

## 24절기 · 태양

안내: [양력·음력과 24절기](calendar.md#24절기).

### `get_solar_term`

```py
get_solar_term(year: int, index: int) -> SolarTerm
```

`year` 년의 `index` 번 절기(0 = 소한 … 23 = 동지). `year` 는 1~9999, `index` 는 0~23. 1799~2301년은
미리 계산한 표를 읽고, 그 밖은 그 자리에서 계산합니다([정확도](accuracy.md#절입-시각)).

### `get_solar_terms_of_year`

```py
get_solar_terms_of_year(year: int) -> tuple[SolarTerm, ...]
```

`year` 년의 24절기 전부(소한부터 동지까지 시간순).

### `apparent_solar_longitude`

```py
apparent_solar_longitude(moment: datetime) -> float
```

`moment` 순간의 태양 겉보기 황경(도, 0 이상 360 미만). 시간대가 없는 `datetime` 은 `TypeError`.

### `equation_of_time_minutes`

```py
equation_of_time_minutes(moment: datetime) -> float
```

`moment` 순간의 균시차(분). 양수면 해시계가 평균 시계보다 앞섭니다. 시간대가 없는 `datetime` 은
`TypeError`.

---

## 모델

전부 `frozen` 데이터클래스입니다. 만든 뒤에는 필드를 바꿀 수 없고, 컬렉션 필드는 `tuple` 입니다.

### `SajuResult`

`calculate_four_pillars` 의 결과. [`FourPillars`](#fourpillars) 를 상속하므로 그 속성과 메서드를
그대로 씁니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` · `hour` | [`Pillar`](#pillar) | 연주·월주·일주·시주 |
| `ten_gods` | [`TenGodChart`](#tengodchart) | 일간 기준 십신 차트 |
| `void_branches` | `tuple[EarthlyBranch, EarthlyBranch]` | 일주 기준 공망 지지 두 개 |
| `hidden_stems` | [`HiddenStemChart`](#hiddenstemchart) | 네 지지의 지장간 |
| `hidden_stem_ten_gods` | [`HiddenStemTenGodChart`](#hiddenstemtengodchart) | 그 지장간 각각의 십신(일간 기준) |
| `twelve_stages` | [`TwelveStageChart`](#twelvestagechart) | 네 지지의 12운성(일간 기준, 기본 관법) |
| `relations` | `tuple[`[`Relation`](#relation)`, ...]` | 네 기둥 사이의 합·충·형·파·해(기본 관법) |
| `twelve_spirits` | [`TwelveSpiritChart`](#twelvespiritchart) | 네 지지의 12신살(연지 기준) |
| `spirits` | `tuple[`[`Spirit`](#spirit)`, ...]` | 성립한 신살(괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여, 기본 관법) |
| `nayin` | [`NayinChart`](#nayinchart) | 네 기둥의 납음오행 |
| `element_counts` | [`ElementCounts`](#elementcounts) | 오행 분포(여덟 글자, 기본 관법) |
| `strength` | [`DayMasterStrength`](#daymasterstrength) | 일간의 강약(득령·득지·득세, 기본 관법) |
| `gyeokguk` | [`Gyeokguk`](#gyeokguk) | 월령으로 정한 격국(투출 우선, 기본 관법) |
| `yongsin` | [`Yongsin`](#yongsin) | 용신 후보(억부용신·조후용신, 기본 관법) |
| `luck_pillars` | [`LuckPillarInfo`](#luckpillarinfo) `\| None` | 대운. `gender` 를 줬을 때만 있습니다 |

| 속성 | 반환 | 설명 |
| --- | --- | --- |
| `taiwon` | [`Pillar`](#pillar) | 태원(월간 다음 천간, 월지에서 세 칸 뒤 지지) |
| `myeonggung` | [`Pillar`](#pillar) | 명궁(월지·시지로 지지, 연간의 오호둔으로 천간) |

태원·명궁은 필드가 아니라 네 기둥에서 계산하는 속성입니다. 생성자 인자가 늘지 않아 위치 인자로 만든 결과도 앞선
버전과 같은 필드에 들어갑니다. JSON 에는 필드 뒤에 실립니다([`to_json_dict`](#to_json_dict)).

### `FourPillars`

네 기둥. `str()` 은 `"정묘연주, 계묘월주, 병진일주, 임진시주"` 형식입니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` · `hour` | [`Pillar`](#pillar) | 연주·월주·일주·시주 |

| 속성 · 메서드 | 반환 | 설명 |
| --- | --- | --- |
| `pillars` | `tuple[Pillar, Pillar, Pillar, Pillar]` | 연·월·일·시 순서의 튜플 |
| `to_dict()` | `dict[str, str]` | `{"year": "정묘", "month": "계묘", …}` |
| `to_hanja_dict()` | `dict[str, dict[str, str]]` | `{"year": {"korean": "정묘", "hanja": "丁卯"}, …}` |
| `to_hanja_string()` | `str` | `"丁卯年柱, 癸卯月柱, 丙辰日柱, 壬辰時柱"` 형식 |

### `ThreePillarsResult`

생시를 모를 때 `calculate_four_pillars(year, month, day)` 의 결과. [`ThreePillars`](#threepillars) 를 상속하므로
`hour` 는 `None`, `pillars` 는 연·월·일 세 기둥, `str()` 은 `"정묘연주, 계묘월주, 병진일주"` 입니다. 안내:
[생시를 모를 때](four-pillars.md#생시를-모를-때).

`None` 은 **판정 보류**(시주 없이는 정하지 않음), 빈 튜플은 **알려진 세 기둥에서 해당 없음**입니다. 시주가 있었다면
생겼을 관계·신살은 빈 튜플에 담기지 않습니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | [`Pillar`](#pillar) | 연주·월주·일주 |
| `ten_gods` | [`ThreePillarTenGodChart`](#threepillartengodchart) | 세 기둥 여섯 글자의 십신 |
| `void_branches` | `tuple[EarthlyBranch, EarthlyBranch]` | 일주 기준 공망 지지 두 개(네 기둥과 같음) |
| `hidden_stems` | [`ThreePillarHiddenStemChart`](#threepillarhiddenstemchart) | 세 지지의 지장간 |
| `hidden_stem_ten_gods` | [`ThreePillarHiddenStemTenGodChart`](#threepillarhiddenstemtengodchart) | 그 지장간 각각의 십신 |
| `twelve_stages` | [`ThreePillarTwelveStageChart`](#threepillartwelvestagechart) | 세 지지의 12운성(기본 관법) |
| `relations` | `tuple[`[`Relation`](#relation)`, ...]` | 세 기둥 사이의 합·충·형·파·해(기본 관법). 반합은 시지에 따라 삼합이 될 수 있습니다 |
| `twelve_spirits` | [`ThreePillarTwelveSpiritChart`](#threepillartwelvespiritchart) | 세 지지의 12신살(연지 기준) |
| `spirits` | `tuple[`[`Spirit`](#spirit)`, ...]` | 세 기둥에서 성립한 신살과 자리(기본 관법) |
| `nayin` | [`ThreePillarNayinChart`](#threepillarnayinchart) | 세 기둥의 납음오행 |
| `element_counts` | [`ElementCounts`](#elementcounts) | 여섯 글자의 오행 분포(합계 6) |
| `gyeokguk` | [`Gyeokguk`](#gyeokguk) `\| None` | 일간·월지만으로 정해지는 건록격·양인격일 때만 있고, 그 밖은 `None`(투출을 볼 시간이 빠짐) |
| `yongsin` | [`ThreePillarYongsin`](#threepillaryongsin) | 억부용신은 `None`, 조후용신은 일간·월지로 정한 후보 |
| `luck_pillars` | [`LuckPillarOrder`](#luckpillarorder) `\| None` | 대운의 방향과 간지 순서. `gender` 를 줬을 때만 있습니다 |

| 속성 | 반환 | 설명 |
| --- | --- | --- |
| `strength` | `None` | 일간의 강약 — 늘 `None`(판정 보류). 필드가 아니어서 `dataclasses.replace` 등으로 값을 넣을 수 없습니다 |
| `taiwon` | [`Pillar`](#pillar) | 태원 — 월주만으로 정하므로 네 기둥과 같습니다 |
| `myeonggung` | `None` | 명궁 — 시지가 있어야 정해지므로 늘 `None`(판정 보류) |

### `ThreePillars`

생시를 모를 때의 세 기둥(삼주). `str()` 은 `"정묘연주, 계묘월주, 병진일주"` 형식으로 실제 세 기둥만 적습니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | [`Pillar`](#pillar) | 연주·월주·일주 |

| 속성 · 메서드 | 반환 | 설명 |
| --- | --- | --- |
| `hour` | `None` | 시주 — 늘 `None` |
| `pillars` | `tuple[Pillar, Pillar, Pillar]` | 연·월·일 순서의 튜플 |
| `to_dict()` | `dict[str, str]` | `{"year": "정묘", "month": "계묘", "day": "병진"}` |
| `to_hanja_dict()` | `dict[str, dict[str, str]]` | `{"year": {"korean": "정묘", "hanja": "丁卯"}, …}` |
| `to_hanja_string()` | `str` | `"丁卯年柱, 癸卯月柱, 丙辰日柱"` 형식 |

### `Pillar`

천간 하나와 지지 하나로 된 기둥. `str()` 은 한글 두 글자입니다.

```py
Pillar(heavenly_stem: HeavenlyStem, earthly_branch: EarthlyBranch)
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `heavenly_stem` | `HeavenlyStem` | 천간(갑~계) |
| `earthly_branch` | `EarthlyBranch` | 지지(자~해) |

| 속성 | 반환 | 설명 |
| --- | --- | --- |
| `korean` | `str` | 한글 두 글자(`"병진"`) |
| `hanja` | `str` | 한자 두 글자(`"丙辰"`) |
| `element` | [`ElementPair`](#elementpair) | 천간·지지의 오행 |
| `yin_yang` | [`YinYangPair`](#yinyangpair) | 천간·지지의 음양 |
| `stem_index` | `int` | 천간 인덱스(갑=0 … 계=9) |
| `branch_index` | `int` | 지지 인덱스(자=0 … 해=11) |

천간·지지가 각각 유효한지만 검사합니다. 갑축처럼 60갑자에 없는 조합도 만들 수는 있고, 60갑자
인덱스가 필요한 계산(공망·대운)에서 `InvalidInputError` 가 납니다.

### `ElementPair`

한 기둥의 오행.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `stem` | `FiveElement` | 천간 쪽 |
| `branch` | `FiveElement` | 지지 쪽 |

### `YinYangPair`

한 기둥의 음양.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `stem` | `YinYang` | 천간 쪽 |
| `branch` | `YinYang` | 지지 쪽 |

### `TenGodChart`

사주 여덟 글자의 십신.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `hour` | [`TenGodPair`](#tengodpair) | 연주·월주·시주의 십신 |
| `day` | [`DayTenGodPair`](#daytengodpair) | 일주의 십신 |

### `ThreePillarTenGodChart`

생시를 모를 때 세 기둥 여섯 글자의 십신. 시주 자리는 없습니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` | [`TenGodPair`](#tengodpair) | 연주·월주의 십신 |
| `day` | [`DayTenGodPair`](#daytengodpair) | 일주의 십신 |

### `TenGodPair`

한 기둥의 십신.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `stem` | `TenGod` | 천간 쪽 |
| `branch` | `TenGod` | 지지 쪽 |

### `DayTenGodPair`

일주의 십신. 일간은 기준 자신이므로 `stem` 이 언제나 `"일간"` 입니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `stem` | `"일간"` | 언제나 `"일간"` |
| `branch` | `TenGod` | 일지의 십신 |

### `HiddenStemChart`

네 기둥 지지의 지장간.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` · `hour` | [`HiddenStems`](#hiddenstems) | 연지·월지·일지·시지의 지장간 |

### `ThreePillarHiddenStemChart`

생시를 모를 때 세 기둥 지지의 지장간.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | [`HiddenStems`](#hiddenstems) | 연지·월지·일지의 지장간 |

### `HiddenStems`

지지 하나의 지장간. 정기는 언제나 있고, 여기·중기는 없으면 `None` 입니다(자·묘·유는 중기가 없습니다).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `initial` | `HeavenlyStem \| None` | 여기(餘氣) |
| `middle` | `HeavenlyStem \| None` | 중기(中氣) |
| `main` | `HeavenlyStem` | 정기(正氣). 지지의 십신을 셀 때 쓰는 본기 |

| 속성 | 반환 | 설명 |
| --- | --- | --- |
| `stems` | `tuple[HeavenlyStem, ...]` | 있는 천간만 여기 → 중기 → 정기 순으로 |

### `HiddenStemTenGodChart`

네 기둥 지장간의 십신(일간 기준). 일지의 지장간도 일간을 기준으로 셉니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` · `hour` | [`HiddenStemTenGods`](#hiddenstemtengods) | 연지·월지·일지·시지 지장간의 십신 |

### `ThreePillarHiddenStemTenGodChart`

생시를 모를 때 세 기둥 지장간의 십신(일간 기준).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | [`HiddenStemTenGods`](#hiddenstemtengods) | 연지·월지·일지 지장간의 십신 |

### `HiddenStemTenGods`

지장간 각각의 십신. 자리는 [`HiddenStems`](#hiddenstems) 와 같고, 천간이 없는 자리는 `None` 입니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `initial` | `TenGod \| None` | 여기의 십신 |
| `middle` | `TenGod \| None` | 중기의 십신 |
| `main` | `TenGod` | 정기의 십신 |

### `TwelveStageChart`

일간에서 본 네 기둥 지지의 12운성.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` · `hour` | `TwelveStage` | 연지·월지·일지·시지의 단계 |

### `ThreePillarTwelveStageChart`

생시를 모를 때 일간에서 본 세 기둥 지지의 12운성.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | `TwelveStage` | 연지·월지·일지의 단계 |

### `TwelveSpiritChart`

기준 지지(연지 또는 일지)의 삼합에서 본 네 기둥 지지의 12신살. 기준 기둥 자신의 칸도 비우지 않습니다 — 자기
삼합의 글자라 늘 지살·장성·화개 가운데 하나입니다.

| 필드 · 메서드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` · `hour` | `TwelveSpirit` | 연지·월지·일지·시지의 신살 |
| `positions(spirit)` | `tuple[str, ...]` | 그 신살이 놓인 기둥 이름(`"year"`·`"month"`·`"day"`·`"hour"`)을 연→시 순서로. 없으면 빈 튜플. 12신살 이름이 아닌 문자열이면 `InvalidInputError`, 문자열이 아니면 `TypeError` |

### `ThreePillarTwelveSpiritChart`

생시를 모를 때 기준 지지(연지)의 삼합에서 본 세 기둥 지지의 12신살.

| 필드 · 메서드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | `TwelveSpirit` | 연지·월지·일지의 신살 |
| `positions(spirit)` | `tuple[str, ...]` | 그 신살이 놓인 기둥 이름(`"year"`·`"month"`·`"day"`)을 연→일 순서로. 규칙은 `TwelveSpiritChart.positions` 와 같습니다 |

### `Spirit`

성립한 신살 하나. 안내: [신살](four-pillars.md#신살).

| 필드 · 프로퍼티 | 타입 | 설명 |
| --- | --- | --- |
| `name` | `SpiritName` | 신살 이름(`"괴강"`·`"천을귀인"`·`"양인"`·`"월덕"`·`"문창"`·`"천덕"`·`"월덕합"`·`"천덕합"`·`"금여"`) |
| `positions` | `tuple[str, ...]` | 신살이 놓인 기둥 이름(`"year"`·`"month"`·`"day"`·`"hour"`)을 연→시 순서로, 이어서 `find_spirits` 의 `extra` 키를 넣은 순서로. 비어 있지 않습니다 |
| `hanja` | `str` | 이름의 한자(`"魁罡"`·`"天乙貴人"`·`"羊刃"`·`"月德"`·`"文昌"`·`"天德"`·`"月德合"`·`"天德合"`·`"金輿"`) |

### `Nayin`

간지 하나의 납음. 안내: [납음오행](four-pillars.md#납음오행).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `name` | `ElementBasis` | `"characters"` · `"hidden_stems"` — `get_element_counts` 의 세는 단위 |
| `StrengthMethod` | `"gains"` · `"majority"` — `get_day_master_strength` 의 방법 |
| `SmallLuckMethod` | `"hour"` · `"fixed"` — `get_small_luck` 의 시작 |
| `DayMasterLevel` | `"신강"` · `"신약"` |
| `HiddenSlot` | `"main"` · `"middle"` · `"initial"` — 지장간의 정기·중기·여기 자리 |
| `GyeokgukName` | `"건록격"` · `"양인격"` · `"월겁격"` · `"식신격"` · `"상관격"` · `"편재격"` · `"정재격"` · `"편관격"` · `"정관격"` · `"편인격"` · `"정인격"` |
| `GyeokgukSource` | `"revealed"` · `"main"` — `get_gyeokguk` 의 지장간 고르는 방법 |
| `GyeokgukReason` | `"prosperity"` · `"blade"` · `"revealed"` · `"main"` — 격국을 정한 근거 |
| `YongsinGroup` | `"식상"` · `"재성"` · `"관성"` · `"인성"` · `"비겁"` — 억부용신의 십신 묶음 |
| `NayinName` | 이름(`"해중금"` … `"대해수"`) |
| `hanja` | `str` | 이름의 한자(`"海中金"`) |
| `element` | `FiveElement` | 납음 오행 — 이름의 마지막 글자 |

### `NayinChart`

네 기둥의 납음.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` · `hour` | [`Nayin`](#nayin) | 연주·월주·일주·시주의 납음 |

### `ThreePillarNayinChart`

생시를 모를 때 세 기둥의 납음.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | [`Nayin`](#nayin) | 연주·월주·일주의 납음 |

### `ElementCounts`

오행마다 센 글자 수. 안내: [오행 분포와 강약](four-pillars.md#오행-분포와-강약).

| 필드 · 메서드 · 프로퍼티 | 타입 | 설명 |
| --- | --- | --- |
| `wood` · `fire` · `earth` · `metal` · `water` | `int` | 목·화·토·금·수의 글자 수 |
| `get(element)` | `int` | 오행 이름(`"목"` …)으로 읽습니다. 오행 이름이 아니면 `InvalidInputError` |
| `total` | `int` | 센 글자 수의 합 |

### `Root`

천간 하나의 통근 하나.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `stem_position` | `str` | 뿌리를 찾는 천간의 기둥(`"year"`·`"month"`·`"day"`·`"hour"`) |
| `branch_position` | `str` | 뿌리가 있는 지지의 기둥 |
| `slot` | `HiddenSlot` | 지장간의 자리(`"main"` 정기·`"middle"` 중기·`"initial"` 여기) |
| `hidden_stem` | `HeavenlyStem` | 그 자리의 천간 |

### `Reveal`

지장간 하나의 투출 하나.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `branch_position` | `str` | 지장간이 숨은 지지의 기둥 |
| `slot` | `HiddenSlot` | 지장간의 자리 |
| `stem` | `HeavenlyStem` | 그 천간 |
| `stem_positions` | `tuple[str, ...]` | 같은 천간이 놓인 기둥을 연→시 순서로. 비어 있지 않습니다 |

### `DayMasterStrength`

일간의 강약.

| 필드 · 프로퍼티 | 타입 | 설명 |
| --- | --- | --- |
| `day_master` | `HeavenlyStem` | 일간 |
| `in_season` | `bool` | 득령 — 월지가 일간을 돕는지 |
| `on_day_branch` | `bool` | 득지 — 일지가 일간을 돕는지 |
| `with_support` | `bool` | 득세 — 나머지 다섯 글자 가운데 셋 이상이 일간을 돕는지 |
| `supporters` | `tuple[tuple[str, str], ...]` | 일간을 뺀 일곱 글자 가운데 일간을 돕는 글자 `(기둥, "stem" \| "branch")` |
| `level` | `DayMasterLevel` | `"신강"` 또는 `"신약"` |
| `method` | `StrengthMethod` | 가른 방법 |
| `gains` | `int` | 득령·득지·득세 가운데 얻은 수(0~3) |
| `support_count` | `int` | 일간을 돕는 글자 수 |

### `Gyeokguk`

월령으로 정한 격국 하나. 안내: [격국](four-pillars.md#격국).

| 필드 · 프로퍼티 | 타입 | 설명 |
| --- | --- | --- |
| `name` | `GyeokgukName` | 격국 이름(`"건록격"`·`"양인격"`·`"월겁격"`·`"식신격"` … `"정인격"`) |
| `reason` | `GyeokgukReason` | 무엇으로 정했는지 — `"prosperity"`·`"blade"`·`"revealed"`·`"main"` |
| `ten_god` | `TenGod \| None` | 바탕이 된 지장간의 십신. 건록격·양인격은 `None`, 월겁격은 비견·겁재 |
| `stem` | `HeavenlyStem \| None` | 바탕이 된 월령 지장간의 천간. 건록격·양인격은 `None` |
| `slot` | `HiddenSlot \| None` | 그 지장간의 자리(`"main"`·`"middle"`·`"initial"`). 건록격·양인격은 `None` |
| `revealed_positions` | `tuple[str, ...]` | 그 천간이 드러난 기둥을 연→시 순서로(일간 자리는 뺌). `reason` 이 `"revealed"` 일 때만 비어 있지 않습니다 |
| `candidates` | `tuple[`[`GyeokgukCandidate`](#gyeokgukcandidate)`, ...]` | 월령 지장간 가운데 천간에 드러난 것을 모두 정기·중기·여기 순서로. `name` 은 이 가운데 대표 하나(먼저 드러난 것, 구현 정책)이고 겸격이 성립했다는 뜻이 아닙니다. 건록격·양인격은 빈 튜플 |
| `hanja` | `str` | 이름의 한자(`"建祿格"` … `"正印格"`) |

### `GyeokgukCandidate`

월령 지장간 가운데 천간에 드러난 것 하나. 안내: [격국](four-pillars.md#격국).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `name` | `GyeokgukName` | 그 천간의 십신으로 부르는 격국 이름. 비견·겁재는 진·술·축·미월에서만 후보가 되고 `"월겁격"` |
| `ten_god` | `TenGod` | 일간 기준 십신 |
| `stem` | `HeavenlyStem` | 지장간의 천간 |
| `slot` | `HiddenSlot` | 지장간의 자리(`"main"`·`"middle"`·`"initial"`) |
| `revealed_positions` | `tuple[str, ...]` | 그 천간이 드러난 기둥을 연→시 순서로. 비어 있지 않습니다 |

### `Yongsin`

용신 후보 모음. 안내: [용신](four-pillars.md#용신).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `balance` | [`BalanceYongsin`](#balanceyongsin) | 억부용신 후보 |
| `climate` | [`ClimateYongsin`](#climateyongsin) | 조후용신 후보 |

### `ThreePillarYongsin`

생시를 모를 때의 용신 후보. 안내: [생시를 모를 때](four-pillars.md#생시를-모를-때).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `climate` | [`ClimateYongsin`](#climateyongsin) | 조후용신. 일간·월지로 정해 네 기둥과 같은 후보이고, `revealed` 는 알려진 세 천간에서만 찾습니다 |

| 속성 | 반환 | 설명 |
| --- | --- | --- |
| `balance` | `None` | 억부용신 — 강약을 세 기둥만으로 가르지 않아 늘 `None`(판정 보류). 필드가 아니어서 값을 넣을 수 없습니다 |

### `BalanceYongsin`

억부용신 후보.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `level` | `DayMasterLevel` | 일간의 강약(`"신강"`·`"신약"`) |
| `groups` | `tuple[YongsinGroup, ...]` | 후보 십신 묶음 — 신강이면 `("식상", "재성", "관성")`, 신약이면 `("인성", "비겁")` |
| `elements` | `tuple[FiveElement, ...]` | `groups` 와 짝이 맞는 오행 |
| `method` | `StrengthMethod` | 강약을 가른 방법(`"gains"`·`"majority"`) — 같은 원국이 방법에 따라 반대 후보가 될 수 있어 남깁니다. 기본값 `"gains"` |

### `ClimateYongsin`

조후용신 후보.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `stems` | `tuple[HeavenlyStem, ...]` | 「궁통보감」 의 그 일간·월지 칸이 용신으로 든 천간(보조·조건부 제외)을 책의 순서로. 빈 튜플은 「용신 없음」 이 아니라 「표에서 읽어 낼 수 없음」(지금 표에는 없음) |
| `elements` | `tuple[FiveElement, ...]` | `stems` 의 오행을 처음 나온 순서로, 겹치지 않게 |
| `revealed` | `tuple[HeavenlyStem, ...]` | `stems` 가운데 원국의 네 천간에 놓인 것(책의 순서) |
| `from_season_lead` | `bool` | 그 달의 글이 아니라 계절 단위 개요에서 옮긴 칸인지 |

### `Relation`

기둥 사이의 관계 하나. 안내: [합·충·형·파·해](four-pillars.md#합충형파해).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `kind` | `RelationKind` | 관계의 종류(`"천간합"` … `"해"`) |
| `members` | `tuple[tuple[str, str], ...]` | `(위치, 글자)` 들을 기둥 순서로. 위치는 `"year"`·`"month"`·`"day"`·`"hour"` 또는 `extra` 의 키, 글자는 천간 관계면 천간·지지 관계면 지지 |
| `result` | `FiveElement \| None` | 합의 명목 오행(천간합·육합·삼합·반합·방합). 충·형·파·해와 오미 육합은 `None` |

### `LuckPillarInfo`

대운 전체. 안내: [대운](four-pillars.md#대운).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `forward` | `bool` | 순행이면 `True`, 역행이면 `False` |
| `start_age` | `int` | 대운수 — 첫 대운이 드는 나이(반올림) |
| `start_years` · `start_months` · `start_days` | `int` | 반올림하기 전의 대운수를 연·월·일로 푼 값 |
| `pillars` | `tuple[LuckPillar, ...]` | 대운 목록. 교운 순간이 앞선 것부터 차례로 — 순서가 어긋나면 `InvalidInputError`, `LuckPillar` 의 튜플이 아니면 `TypeError` |

### `LuckPillar`

대운 한 칸.

| 필드 · 속성 | 타입 | 설명 |
| --- | --- | --- |
| `age` | `int` | 이 대운이 시작하는 나이 |
| `pillar` | [`Pillar`](#pillar) | 간지 |
| `start` | `datetime` | 교운 순간. UTC 기준이고 시간대가 붙어 있습니다(직접 만들 때 시간대가 없으면 `TypeError`). 출생~절입 시간 × 121.7475 를 출생 순간에 더하고(사흘 = 365.2425일), 다음 대운부터 10년(315,569,520초)씩 |
| `korean` | `str` | 간지의 한글 표기(`"임인"`) |

### `LuckPillarOrder`

생시를 모를 때의 대운 — 방향과 간지 순서만. 안내: [생시를 모를 때](four-pillars.md#생시를-모를-때).

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `forward` | `bool` | 순행이면 `True`, 역행이면 `False`(연간의 음양과 성별로 정함) |
| `pillars` | `tuple[Pillar, ...]` | 월주 다음(순행)·앞(역행) 간지부터 차례로 열 개. `Pillar` 의 튜플이 아니면 `TypeError` |

대운수(시작 나이)·시작 연월일수·교운 순간은 출생 순간부터 절입까지의 시간으로 정하므로 담지 않습니다.

### `SmallLuck`

소운 하나. 안내: [소운](four-pillars.md#소운).

| 필드 · 속성 | 타입 | 설명 |
| --- | --- | --- |
| `age` | `int` | 세는나이(태어난 해가 1세) |
| `pillar` | [`Pillar`](#pillar) | 그 나이의 소운 간지 |
| `ten_gods` | [`TenGodPair`](#tengodpair) | 일간 기준 십신(지지는 본기) |
| `method` | `SmallLuckMethod` | 시작을 정한 법(`"hour"`·`"fixed"`) |
| `korean` | `str` | 간지의 한글 표기(`"계사"`) |

### `YearlyLuck`

세운 하나. 안내: [세운과 월운](four-pillars.md#세운과-월운).

| 필드 · 속성 | 타입 | 설명 |
| --- | --- | --- |
| `year` | `int` | 사주 연도 |
| `pillar` | [`Pillar`](#pillar) | 그해의 간지(연주와 같음) |
| `ten_gods` | [`TenGodPair`](#tengodpair) | 일간 기준 십신(지지는 본기) |
| `start` · `end` | `datetime` | 그해 입춘과 다음 해 입춘의 절입 순간(UTC). `start` 포함, `end` 제외 |
| `luck_pillar` | [`LuckPillar`](#luckpillar) `\| None` | `start` 순간에 걸린 대운. 대운이 없거나 첫 대운 전·마지막 대운 뒤면 `None` |
| `korean` | `str` | 간지의 한글 표기(`"병오"`) |

### `MonthlyLuck`

월운 하나.

| 필드 · 속성 | 타입 | 설명 |
| --- | --- | --- |
| `year` | `int` | 이 달이 든 세운의 사주 연도(축월도 같음) |
| `month` | `int` | 절기 달 번호(1 = 인월 … 12 = 축월) |
| `pillar` | [`Pillar`](#pillar) | 그달의 간지(오호둔, 월주와 같음) |
| `ten_gods` | [`TenGodPair`](#tengodpair) | 일간 기준 십신(지지는 본기) |
| `term` | [`SolarTerm`](#solarterm) | 그달을 여는 절. 인월은 입춘, 축월은 다음 해 소한. `term.date` 가 시작(포함) |
| `end` | `datetime` | 다음 달을 여는 절의 절입 순간(UTC, 제외). 축월은 다음 해 입춘 |
| `luck_pillar` | [`LuckPillar`](#luckpillar) `\| None` | `term.date` 순간에 걸린 대운(`YearlyLuck` 과 같은 규칙) |
| `korean` | `str` | 간지의 한글 표기(`"경인"`) |

### `DailyLuck`

일운 하나. 안내: [일진과 일운](four-pillars.md#일진과-일운).

| 필드 · 속성 | 타입 | 설명 |
| --- | --- | --- |
| `date` | [`SolarDate`](#solardate) | 양력 날짜. 하루는 자정에 시작합니다 |
| `pillar` | [`Pillar`](#pillar) | 그날의 일진 |
| `ten_gods` | [`TenGodPair`](#tengodpair) | 일간 기준 십신(지지는 본기) |
| `korean` | `str` | 일진의 한글 표기(`"경술"`) |

### `SolarDate`

양력(그레고리력) 날짜.

| 필드 | 타입 |
| --- | --- |
| `year` · `month` · `day` | `int` |

### `LunarDate`

음력 날짜.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `year` · `month` · `day` | `int` | |
| `is_leap_month` | `bool` | 윤달이면 `True` |

### `SolarTerm`

절기 하나의 절입 순간.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `index` | `int` | 절기 번호(0 = 소한 … 23 = 동지) |
| `name` | `str` | 한글 이름 |
| `hanja` | `str` | 한자 이름 |
| `date` | `datetime` | 절입 순간. UTC 기준이고 시간대가 붙어 있습니다 |

### `TrueSolarTime`

진태양시 보정 설정. 안내: [진태양시](true-solar-time.md).

```py
TrueSolarTime(longitude: float = 127.5, equation_of_time: bool = True, historical_dst: bool = True)
```

| 필드 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `longitude` | `float` | `127.5` | 출생지 경도(동경 +, 서경 −, −180~180) |
| `equation_of_time` | `bool` | `True` | 균시차를 반영할지 |
| `historical_dst` | `bool` | `True` | 입력 시각을 그때 한국 시계의 규칙(1908년 전 지방평균시, UTC+8:30, 서머타임)으로 읽을지. 끄면 언제나 UTC+9 로 읽습니다 |

---

## 옵션과 타입 별칭

선택지는 `Enum` 이 아니라 문자열입니다. 문자열을 그대로 써도 되고 상수를 써도 됩니다.

### `DayBoundary` 값

| 상수 | 값 | 뜻 |
| --- | --- | --- |
| `MIDNIGHT` | `"midnight"` | 날짜를 자정에 바꿉니다(기본) |
| `JASI` | `"jasi"` | 23시부터 다음 날로 봅니다 |
| `SPLIT_JASI` | `"splitJasi"` | 일주는 그날로 두고 시주의 천간만 다음 날 일간에서 셉니다 |

### `Gender` 값

| 상수 | 값 |
| --- | --- |
| `MALE` | `"male"` |
| `FEMALE` | `"female"` |

### `YinDirection` · `EarthFollows` 값

12운성의 관법입니다. 둘은 서로 독립이라 함께 줄 수 있습니다.

| 인자 | 상수 | 값 | 뜻 |
| --- | --- | --- | --- |
| `yin_direction` | `YIN_REVERSE` | `"reverse"` | 양생음사 — 음간은 자기 장생지에서 역행합니다(기본) |
| `yin_direction` | `YIN_SAME` | `"same"` | 음양동생 — 음간도 짝 양간의 장생지에서 순행합니다 |
| `earth_follows` | `EARTH_FOLLOWS_FIRE` | `"fire"` | 화토동법 — 무·기를 병·정과 같이 셉니다(기본) |
| `earth_follows` | `EARTH_FOLLOWS_WATER` | `"water"` | 수토동법 — 무·기를 임·계와 같이 셉니다 |

### `ElementBasis` · `StrengthMethod` 값

오행 분포와 일간 강약의 관법입니다. 둘은 서로 독립입니다.

| 인자 | 상수 | 값 | 뜻 |
| --- | --- | --- | --- |
| `basis` | `ELEMENT_BASIS_CHARACTERS` | `"characters"` | 천간 넷과 지지 넷, 여덟 글자를 한 글자씩 셉니다(기본) |
| `basis` | `ELEMENT_BASIS_HIDDEN_STEMS` | `"hidden_stems"` | 천간 넷과 네 지지의 지장간 천간 전부를 한 글자씩 셉니다 |
| `method` | `STRENGTH_GAINS` | `"gains"` | 득령·득지·득세 가운데 둘 이상이면 신강(기본) |
| `method` | `STRENGTH_MAJORITY` | `"majority"` | 일간을 뺀 일곱 글자 가운데 일간을 돕는 글자가 넷 이상이면 신강 |

### `SmallLuckMethod` 값

소운을 어디서 시작할지입니다(「삼명통회」 論小運).

| 상수 | 값 | 뜻 |
| --- | --- | --- |
| `SMALL_LUCK_HOUR` | `"hour"` | 시주에서 시작해 대운과 같은 방향으로 한 해 한 칸. 1세가 시주의 다음·앞 간지(기본) |
| `SMALL_LUCK_FIXED` | `"fixed"` | 남자는 1세 병인에서 순행, 여자는 1세 임신에서 역행 |

### `GyeokgukSource` 값

격국을 월령 지장간의 어느 천간에서 고를지입니다.

| 인자 | 상수 | 값 | 뜻 |
| --- | --- | --- | --- |
| `source` | `GYEOKGUK_REVEALED` | `"revealed"` | 천간에 드러난 지장간(투출)이 있으면 그것을, 없으면 정기를 씁니다(기본) |
| `source` | `GYEOKGUK_MAIN` | `"main"` | 투출을 보지 않고 늘 정기를 씁니다 |

### `SpiritBase` 값

12신살(`get_twelve_spirit_chart`)의 기준 기둥이자, 신살(`find_spirits`)에서 천을귀인·양인·문창·금여를 셀 천간의 기둥입니다.
기본값이 서로 다릅니다.

| 함수 | 상수 | 값 | 뜻 |
| --- | --- | --- | --- |
| `get_twelve_spirit_chart` | `SPIRIT_BASE_YEAR` | `"year"` | 연지의 삼합에서 봅니다(기본) |
| `get_twelve_spirit_chart` | `SPIRIT_BASE_DAY` | `"day"` | 일지의 삼합에서 봅니다 |
| `find_spirits` | `SPIRIT_BASE_DAY` | `"day"` | 일간으로 셉니다(기본) |
| `find_spirits` | `SPIRIT_BASE_YEAR` | `"year"` | 연간으로 셉니다(연지는 세지 않음) |

### `NobleGeng` · `BladeRule` · `LiteraryXin` 값

신살의 이문입니다. 셋은 서로 독립입니다.

| 인자 | 상수 | 값 | 뜻 |
| --- | --- | --- | --- |
| `noble_geng` | `NOBLE_GENG_OX_GOAT` | `"ox_goat"` | 기준 천간 경의 천을귀인을 축·미에 둡니다 — 「甲戊庚牛羊」(기본) |
| `noble_geng` | `NOBLE_GENG_HORSE_TIGER` | `"horse_tiger"` | 기준 천간 경의 천을귀인을 인·오에 둡니다 — 「庚辛逢馬虎」 |
| `blade` | `BLADE_YANG` | `"yang"` | 양간(갑·병·무·경·임)만 양인을 냅니다(기본) |
| `blade` | `BLADE_ALL` | `"all"` | 음간도 건록 앞 한 칸(을 진, 정·기 미, 신 술, 계 축)에 양인을 냅니다 |
| `literary_xin` | `LITERARY_XIN_DOG` | `"dog"` | 기준 천간 신의 문창을 술에 둡니다 — 「庚猪辛戌」(기본) |
| `literary_xin` | `LITERARY_XIN_RAT` | `"rat"` | 기준 천간 신의 문창을 자에 둡니다 — 통용 표의 자리, 문헌 근거를 찾지 못한 통설 |

### `HalfCombinationRule` · `PunishmentRule` 값

합·충·형·파·해의 관법입니다. 둘은 서로 독립입니다.

| 인자 | 상수 | 값 | 뜻 |
| --- | --- | --- | --- |
| `half_combination` | `HALF_CARDINAL` | `"cardinal"` | 왕지(자·오·묘·유)가 낀 두 글자만 반합(기본) |
| `half_combination` | `HALF_ANY` | `"any"` | 생지와 묘지(신진·해미·인술·사축)도 반합 |
| `half_combination` | `HALF_OFF` | `"off"` | 반합을 내지 않습니다 |
| `punishment` | `PUNISHMENT_PAIR` | `"pair"` | 인사신·축술미의 두 글자도 형, 세 글자가 모이면 세 글자 형을 더합니다(기본) |
| `punishment` | `PUNISHMENT_TRIPLE` | `"triple"` | 인사신·축술미는 세 글자가 다 모였을 때만 형입니다 |

### `RelationKind` 값

`Relation.kind` 의 값과 그 상수입니다. `RELATION_KINDS` 는 이 열 개를 출력 순서대로 담은 튜플입니다.

| 상수 | 값 |
| --- | --- |
| `RELATION_STEM_COMBINATION` | `"천간합"` |
| `RELATION_STEM_CLASH` | `"천간충"` |
| `RELATION_SIX_COMBINATION` | `"육합"` |
| `RELATION_THREE_COMBINATION` | `"삼합"` |
| `RELATION_HALF_COMBINATION` | `"반합"` |
| `RELATION_DIRECTIONAL_COMBINATION` | `"방합"` |
| `RELATION_CLASH` | `"충"` |
| `RELATION_PUNISHMENT` | `"형"` |
| `RELATION_BREAK` | `"파"` |
| `RELATION_HARM` | `"해"` |

### 타입 별칭

타입 힌트에 쓰는 별칭입니다. 선택지는 `Literal` 별칭입니다.

| 별칭 | 값 |
| --- | --- |
| `DayBoundary` | `"midnight"` · `"jasi"` · `"splitJasi"` |
| `Gender` | `"male"` · `"female"` |
| `HeavenlyStem` | `"갑"` … `"계"` |
| `EarthlyBranch` | `"자"` … `"해"` |
| `FiveElement` | `"목"` · `"화"` · `"토"` · `"금"` · `"수"` |
| `YinYang` | `"양"` · `"음"` |
| `TenGod` | `"비견"` · `"겁재"` · `"식신"` · `"상관"` · `"편재"` · `"정재"` · `"편관"` · `"정관"` · `"편인"` · `"정인"` |
| `TwelveStage` | `"장생"` · `"목욕"` · `"관대"` · `"건록"` · `"제왕"` · `"쇠"` · `"병"` · `"사"` · `"묘"` · `"절"` · `"태"` · `"양"` |
| `YinDirection` | `"reverse"` · `"same"` |
| `EarthFollows` | `"fire"` · `"water"` |
| `TwelveSpirit` | `"겁살"` · `"재살"` · `"천살"` · `"지살"` · `"연살"` · `"월살"` · `"망신"` · `"장성"` · `"반안"` · `"역마"` · `"육해"` · `"화개"` |
| `SpiritBase` | `"year"` · `"day"` — `get_twelve_spirit_chart` 의 기준 기둥, `find_spirits` 의 기준 천간 기둥 |
| `SpiritName` | `"괴강"` · `"천을귀인"` · `"양인"` · `"월덕"` · `"문창"` · `"천덕"` · `"월덕합"` · `"천덕합"` · `"금여"` |
| `NayinName` | `"해중금"` … `"대해수"` — 납음 이름 서른 |
| `ThreeDisasterStage` | `"들삼재"` · `"눌삼재"` · `"날삼재"` — `get_three_disaster` 의 결과 |
| `NobleGeng` | `"ox_goat"` · `"horse_tiger"` |
| `BladeRule` | `"yang"` · `"all"` |
| `LiteraryXin` | `"dog"` · `"rat"` |
| `RelationKind` | `"천간합"` · `"천간충"` · `"육합"` · `"삼합"` · `"반합"` · `"방합"` · `"충"` · `"형"` · `"파"` · `"해"` |
| `HalfCombinationRule` | `"cardinal"` · `"any"` · `"off"` |
| `PunishmentRule` | `"pair"` · `"triple"` |

`Literal` 이 아닌 별칭은 하나입니다.

| 별칭 | 뜻 |
| --- | --- |
| `JsonValue` | `dict[str, JsonValue] \| list[JsonValue] \| str \| int \| float \| bool \| None` — [`to_json_dict`](#to_json_dict) 가 돌려주는 중첩 값. 런타임 객체라 `JsonValue \| bytes` 처럼 다른 타입과 합칠 수 있습니다 |

---

## 상수

| 이름 | 값 |
| --- | --- |
| `HEAVENLY_STEMS` | `("갑", "을", "병", "정", "무", "기", "경", "신", "임", "계")` |
| `HEAVENLY_STEMS_HANJA` | `("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")` |
| `EARTHLY_BRANCHES` | `("자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해")` |
| `EARTHLY_BRANCHES_HANJA` | `("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")` |
| `FIVE_ELEMENTS` | `("목", "화", "토", "금", "수")` |
| `YIN_YANG` | `("양", "음")` |
| `TEN_GOD_HANJA` | 십신 한글 → 한자 매핑(읽기 전용). `TEN_GOD_HANJA["편관"]` → `"偏官"` |
| `TWELVE_STAGES` | `("장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양")` |
| `TWELVE_STAGES_HANJA` | `("長生", "沐浴", "冠帶", "建祿", "帝旺", "衰", "病", "死", "墓", "絶", "胎", "養")` — `TWELVE_STAGES` 와 같은 순서 |
| `TWELVE_SPIRITS` | `("겁살", "재살", "천살", "지살", "연살", "월살", "망신", "장성", "반안", "역마", "육해", "화개")` — 삼합의 절지(겁살)부터 지지 순서 |
| `TWELVE_SPIRITS_HANJA` | `("劫殺", "災殺", "天殺", "地殺", "年殺", "月殺", "亡身", "將星", "攀鞍", "驛馬", "六害", "華蓋")` — `TWELVE_SPIRITS` 와 같은 순서, 한국 통용 표기 |
| `SPIRITS` | `("괴강", "천을귀인", "양인", "월덕", "문창", "천덕", "월덕합", "천덕합", "금여")` — `find_spirits` 의 출력 순서. 12신살과 다른 묶음 |
| `SPIRITS_HANJA` | `("魁罡", "天乙貴人", "羊刃", "月德", "文昌", "天德", "月德合", "天德合", "金輿")` — `SPIRITS` 와 같은 순서 |
| `NAYIN` | 납음 이름 서른(한글) — 60갑자를 두 개씩 묶은 쌍의 순서(`"해중금"` … `"대해수"`) |
| `NAYIN_HANJA` | 납음 이름 서른(한자) — `NAYIN` 과 같은 순서 |
| `GYEOKGUK` | `("건록격", "양인격", "월겁격", "식신격", "상관격", "편재격", "정재격", "편관격", "정관격", "편인격", "정인격")` |
| `GYEOKGUK_HANJA` | `("建祿格", "陽刃格", "月劫格", "食神格", "傷官格", "偏財格", "正財格", "偏官格", "正官格", "偏印格", "正印格")` — `GYEOKGUK` 과 같은 순서 |
| `CLIMATE_YONGSIN` | 「궁통보감」 조후용신 표 — 일간(갑~계) 열 줄 × 인월~축월 열두 칸의 한자 문자열. 지지 번호 `b` 의 칸은 `row[(b - 2) % 12]` |
| `THREE_DISASTER_STAGES` | `("들삼재", "눌삼재", "날삼재")` — 삼재가 들어오는 해·머무는 해·나가는 해 순서 |
| `RELATION_KINDS` | `("천간합", "천간충", "육합", "삼합", "반합", "방합", "충", "형", "파", "해")` — `find_relations` 의 출력 순서 |
| `SOLAR_TERM_NAMES` | 24절기 한글 이름. 번호 순서(`"소한"` … `"동지"`) |
| `SOLAR_TERM_NAMES_HANJA` | 24절기 한자 이름. 번호 순서(`"小寒"` … `"冬至"`) |
| `LUNAR_MIN_YEAR` · `LUNAR_MAX_YEAR` | 음력 변환이 되는 양 끝 연도. `1391` · `2100` |
| `DEFAULT_LONGITUDE` | `TrueSolarTime` 의 기본 경도. `127.5` |
| `__version__` | 설치된 패키지 버전 문자열 |

---

## 예외

### `PysajuError`

pysaju 가 내는 모든 예외의 기반 클래스.

### `InvalidInputError`

입력 값이 지원 범위를 벗어났거나 존재하지 않는 날짜·간지일 때. `PysajuError` 와 `ValueError` 를 함께
상속하므로 `except ValueError` 로도 잡힙니다.

타입 자체가 틀린 입력(정수 자리에 문자열·`float`·`bool`, 천간·지지·성별·관법 같은 문자열 자리에 `None`·정수,
시간대 없는 `datetime`)은 이 예외가 아니라 내장 `TypeError` 입니다. 문자열인데 지원하지 않는 값(`"x"`)은
`InvalidInputError` 입니다. `gender=None` 처럼 문서가 생략값으로 허용한 `None` 은 그대로입니다.
