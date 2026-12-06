"""결과 모델 → JSON 으로 옮길 수 있는 값.

모델은 중첩된 불변 데이터클래스라 :func:`json.dumps` 에 바로 넣을 수 없습니다. 여기서는 모델 하나를 ``dict``·
``list``·``str``·``int``·``float``·``bool``·``None`` 로만 된 새 값으로 풀어 줍니다. 규칙은 다음뿐입니다.

- 데이터클래스 → ``dict``. 키는 필드 이름을 선언 순서대로 쓰고, 한글·한자 표기 프로퍼티(``korean``·``hanja``)가
  있으면 그 뒤에 붙입니다. 결과의 일부인데 생성자를 늘리지 않으려고 프로퍼티로 둔 파생 기둥(``SajuResult`` 의
  ``taiwon``·``myeonggung``)은 필드 바로 뒤에 싣습니다. 그 밖의 프로퍼티(``gains``·``total`` 처럼 필드에서 바로 셀 수
  있는 값)는 싣지 않습니다.
- 생시를 모를 때의 세 모델(``ThreePillars``·``ThreePillarsResult``·``ThreePillarYongsin``)은 네 기둥 쪽 짝의 **직접
  키를 같은 순서로** 냅니다. 늘 ``None`` 인 판정 보류 자리(``hour``·``strength``·``balance``·``myeonggung``)도
  ``null`` 로 싣습니다.
  같은 것은 그 세 모델의 바로 아래 키까지입니다 — 안에 든 차트는 세 자리(``year``·``month``·``day``)이고, 대운은
  방향과 간지 순서만 있는 다른 모양(``LuckPillarOrder``)입니다.
- ``tuple`` → ``list``, ``datetime`` → ISO 8601 문자열(시간대 오프셋 포함, 예: ``"2025-03-20T09:01:00+00:00"``).

모델을 다시 만드는 역방향(JSON → 모델)은 두지 않습니다.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import datetime
from typing import Final, TypeAlias

from pysaju._validation import require_aware_datetime, require_int_between
from pysaju.models.dates import LunarDate, SolarDate
from pysaju.models.gyeokguk import Gyeokguk, GyeokgukCandidate
from pysaju.models.hidden_stems import (
    HiddenStemChart,
    HiddenStems,
    HiddenStemTenGodChart,
    HiddenStemTenGods,
    ThreePillarHiddenStemChart,
    ThreePillarHiddenStemTenGodChart,
)
from pysaju.models.luck import (
    DailyLuck,
    LuckPillar,
    LuckPillarInfo,
    LuckPillarOrder,
    MonthlyLuck,
    SmallLuck,
    YearlyLuck,
)
from pysaju.models.nayin import Nayin, NayinChart, ThreePillarNayinChart
from pysaju.models.pillar import ElementPair, FourPillars, Pillar, ThreePillars, YinYangPair
from pysaju.models.relations import Relation
from pysaju.models.saju import SajuResult, ThreePillarsResult
from pysaju.models.solar_term import SolarTerm
from pysaju.models.spirits import Spirit
from pysaju.models.strength import DayMasterStrength, ElementCounts, Reveal, Root
from pysaju.models.ten_gods import DayTenGodPair, TenGodChart, TenGodPair, ThreePillarTenGodChart
from pysaju.models.true_solar_time import TrueSolarTime
from pysaju.models.twelve_spirits import ThreePillarTwelveSpiritChart, TwelveSpiritChart
from pysaju.models.twelve_stages import ThreePillarTwelveStageChart, TwelveStageChart
from pysaju.models.yongsin import BalanceYongsin, ClimateYongsin, ThreePillarYongsin, Yongsin

#: :func:`to_json_dict` 가 돌려주는 값의 모양 — JSON 이 표현하는 값만으로 된 중첩 구조. 재귀 자리만 문자열로 적어,
#: 런타임에도 ``JsonValue | bytes`` 처럼 다른 타입과 합칠 수 있습니다.
JsonValue: TypeAlias = dict[str, "JsonValue"] | list["JsonValue"] | str | int | float | bool | None

#: 직렬화하는 공개 모델 — ``pysaju.__all__`` 의 데이터클래스 전부(``tests/test_serialization.py`` 가 대조). 내부 계산
#: 객체는 같은 패키지에 있어도 받지 않습니다.
_PUBLIC_MODELS: Final = frozenset({
    BalanceYongsin, ClimateYongsin, DailyLuck, DayMasterStrength, DayTenGodPair, ElementCounts, ElementPair,
    FourPillars, Gyeokguk, GyeokgukCandidate, HiddenStemChart, HiddenStemTenGodChart, HiddenStemTenGods, HiddenStems,
    LuckPillar, LuckPillarInfo, LuckPillarOrder, LunarDate, MonthlyLuck, Nayin, NayinChart, Pillar, Relation, Reveal,
    Root, SajuResult, SolarDate, SolarTerm, Spirit, TenGodChart, TenGodPair, ThreePillarHiddenStemChart,
    ThreePillarHiddenStemTenGodChart, ThreePillarNayinChart, ThreePillarTenGodChart, ThreePillarTwelveSpiritChart,
    ThreePillarTwelveStageChart, ThreePillarYongsin, ThreePillars, ThreePillarsResult, TrueSolarTime,
    TwelveSpiritChart, TwelveStageChart, YearlyLuck, YinYangPair, Yongsin, SmallLuck,
})  # fmt: skip

#: 함께 싣는 표기 프로퍼티. 필드가 아니라 프로퍼티로 계산되지만 받는 쪽이 표의 다른 값 없이 바로 보여 줄 수 있습니다.
_DISPLAY_PROPERTIES: Final = ("korean", "hanja")
#: 필드 뒤에 싣는 파생 프로퍼티 — 결과의 일부지만 생성자 호환을 지키려고 필드로 두지 않은 값
_DERIVED_PROPERTIES: Final[dict[type, tuple[str, ...]]] = {SajuResult: ("taiwon", "myeonggung")}
#: 생시를 모를 때의 모델 → 키와 순서를 빌려 올 네 기둥 쪽 짝
_SAME_KEYS_AS: Final[dict[type, type]] = {
    ThreePillars: FourPillars,
    ThreePillarsResult: SajuResult,
    ThreePillarYongsin: Yongsin,
}
#: ``indent`` 의 상한 — 그 이상은 들여쓰기가 아니라 실수로 봅니다.
_MAX_INDENT: Final = 16


def _schema_of(value: object) -> type | None:
    """값의 모양을 정할 공개 모델 — 그 클래스 자신이나 가장 가까운 공개 부모. 공개 모델이 아니면 ``None``."""
    if isinstance(value, type):
        return None
    return next((cls for cls in type(value).__mro__ if cls in _PUBLIC_MODELS), None)


def _keys(cls: type) -> tuple[str, ...]:
    """모델 클래스가 내놓는 키를 순서대로."""
    if cls in _SAME_KEYS_AS:
        return _keys(_SAME_KEYS_AS[cls])
    if not dataclasses.is_dataclass(cls):  # pragma: no cover — 공개 모델은 전부 데이터클래스입니다
        msg = f"데이터클래스가 아닙니다: {cls.__name__}"
        raise TypeError(msg)
    fields = tuple(field.name for field in dataclasses.fields(cls))
    derived = _DERIVED_PROPERTIES.get(cls, ())
    display = tuple(name for name in _DISPLAY_PROPERTIES if isinstance(getattr(cls, name, None), property))
    return (*fields, *derived, *display)


def _convert(value: object) -> JsonValue:
    if value is None or isinstance(value, str | int | float):  # bool 은 int 의 하위형이라 여기서 함께 지나갑니다
        return value
    if isinstance(value, datetime):
        # 모델 생성자가 naive 를 막지 않는 필드도 있어(SolarTerm.date) 여기서 확인합니다 — 오프셋 없이는 어느 순간인지
        # 알 수 없고, 임의의 오프셋을 붙이면 다른 순간이 됩니다.
        return require_aware_datetime(value, "value 안의 datetime").isoformat()
    if isinstance(value, tuple | list):
        return [_convert(item) for item in value]
    if (schema := _schema_of(value)) is not None:
        return {key: _convert(getattr(value, key)) for key in _keys(schema)}
    msg = f"JSON 으로 옮길 수 없는 값입니다: {type(value).__name__}"  # pragma: no cover — 모델의 필드는 위 타입뿐입니다
    raise TypeError(msg)  # pragma: no cover


def to_json_dict(value: object) -> dict[str, JsonValue]:
    """pysaju 의 결과 모델 하나 → JSON 으로 옮길 수 있는 새 ``dict``.

    ``SajuResult``·``ThreePillarsResult`` 를 비롯해 ``pysaju`` 가 공개한 모델이면 무엇이든 받습니다(``LuckPillar``·
    ``YearlyLuck``·``SolarTerm``·``LunarDate`` …). 공개 모델을 상속한 클래스는 가장 가까운 공개 부모의 모양으로
    옮기고, 하위 클래스가 더한 필드는 싣지 않습니다. 결과의 모양은 모듈 문서의 규칙을 따릅니다.

    공개 모델이 아니면(튜플·내부 계산 객체도) ``TypeError`` — 여러 개는 ``[to_json_dict(x) for x in xs]`` 로 옮기세요.
    모델 안에 시간대가 없는(naive) ``datetime`` 이 있으면 오프셋을 적을 수 없어 ``TypeError`` 입니다.
    """
    schema = _schema_of(value)
    if schema is None:
        msg = f"value: pysaju 의 공개 결과 모델이 와야 하는데 {type(value).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return {key: _convert(getattr(value, key)) for key in _keys(schema)}


def to_json(value: object, *, indent: int | None = None) -> str:
    """pysaju 의 결과 모델 하나 → JSON 문자열.

    :func:`to_json_dict` 의 결과를 한글이 그대로 보이게(``ensure_ascii=False``) 적습니다. ``indent`` 는 ``None``(한
    줄) 또는 0~16 의 정수입니다.
    """
    data = to_json_dict(value)
    spaces = None if indent is None else require_int_between(indent, 0, _MAX_INDENT, "indent")
    return json.dumps(data, ensure_ascii=False, indent=spaces)
