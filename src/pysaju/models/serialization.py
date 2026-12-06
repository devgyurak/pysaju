"""결과 모델 → JSON 으로 옮길 수 있는 값.

모델은 중첩된 불변 데이터클래스라 :func:`json.dumps` 에 바로 넣을 수 없습니다. 여기서는 모델 하나를 ``dict``·
``list``·``str``·``int``·``float``·``bool``·``None`` 로만 된 새 값으로 풀어 줍니다. 규칙은 다음뿐입니다.

- 데이터클래스 → ``dict``. 키는 필드 이름을 선언 순서대로 쓰고, 한글·한자 표기 프로퍼티(``korean``·``hanja``)가
  있으면 그 뒤에 붙입니다. 그 밖의 프로퍼티(``gains``·``total`` 처럼 필드에서 바로 셀 수 있는 값)는 싣지 않습니다.
- 생시를 모를 때의 모델(``ThreePillars``·``ThreePillarsResult``·``ThreePillarYongsin``)은 네 기둥 쪽 짝과 **같은 키를
  같은 순서로** 냅니다. 늘 ``None`` 인 판정 보류 자리(``hour``·``strength``·``balance``)도 ``null`` 로 싣습니다 —
  받는 쪽이 두 모양을 같은 스키마로 읽을 수 있게 합니다.
- ``tuple`` → ``list``, ``datetime`` → ISO 8601 문자열(시간대 오프셋 포함, 예: ``"2025-03-20T09:01:00+00:00"``).

모델을 다시 만드는 역방향(JSON → 모델)은 두지 않습니다.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import datetime
from typing import Final, TypeAlias

from pysaju._validation import require_int_between
from pysaju.models.pillar import FourPillars, ThreePillars
from pysaju.models.saju import SajuResult, ThreePillarsResult
from pysaju.models.yongsin import ThreePillarYongsin, Yongsin

#: :func:`to_json_dict` 가 돌려주는 값의 모양 — JSON 이 표현하는 값만으로 된 중첩 구조
JsonValue: TypeAlias = "dict[str, JsonValue] | list[JsonValue] | str | int | float | bool | None"

#: 함께 싣는 표기 프로퍼티. 필드가 아니라 프로퍼티로 계산되지만 받는 쪽이 표의 다른 값 없이 바로 보여 줄 수 있습니다.
_DISPLAY_PROPERTIES: Final = ("korean", "hanja")
#: 생시를 모를 때의 모델 → 키와 순서를 빌려 올 네 기둥 쪽 짝
_SAME_KEYS_AS: Final[dict[type, type]] = {
    ThreePillars: FourPillars,
    ThreePillarsResult: SajuResult,
    ThreePillarYongsin: Yongsin,
}
#: ``indent`` 의 상한 — 그 이상은 들여쓰기가 아니라 실수로 봅니다.
_MAX_INDENT: Final = 16


def _is_model(value: object) -> bool:
    """pysaju 가 정의한 데이터클래스의 인스턴스인지."""
    return (
        dataclasses.is_dataclass(value) and not isinstance(value, type) and type(value).__module__.startswith("pysaju.")
    )


def _keys(cls: type) -> tuple[str, ...]:
    """모델 클래스가 내놓는 키를 순서대로."""
    if cls in _SAME_KEYS_AS:
        return _keys(_SAME_KEYS_AS[cls])
    if not dataclasses.is_dataclass(cls):  # pragma: no cover — _is_model 을 지난 값의 클래스만 옵니다
        msg = f"데이터클래스가 아닙니다: {cls.__name__}"
        raise TypeError(msg)
    fields = tuple(field.name for field in dataclasses.fields(cls))
    display = tuple(name for name in _DISPLAY_PROPERTIES if isinstance(getattr(cls, name, None), property))
    return (*fields, *display)


def _convert(value: object) -> JsonValue:
    if value is None or isinstance(value, str | int | float):  # bool 은 int 의 하위형이라 여기서 함께 지나갑니다
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, tuple | list):
        return [_convert(item) for item in value]
    if _is_model(value):
        return {key: _convert(getattr(value, key)) for key in _keys(type(value))}
    msg = f"JSON 으로 옮길 수 없는 값입니다: {type(value).__name__}"  # pragma: no cover — 모델의 필드는 위 타입뿐입니다
    raise TypeError(msg)  # pragma: no cover


def to_json_dict(value: object) -> dict[str, JsonValue]:
    """pysaju 의 결과 모델 하나 → JSON 으로 옮길 수 있는 새 ``dict``.

    ``SajuResult``·``ThreePillarsResult`` 를 비롯해 공개된 모델이면 무엇이든 받습니다(``LuckPillar``·``YearlyLuck``·
    ``SolarTerm``·``LunarDate`` …). 결과의 모양은 모듈 문서의 규칙을 따릅니다. 모델이 아니면(튜플도) ``TypeError`` —
    여러 개는 ``[to_json_dict(x) for x in xs]`` 로 옮기세요.
    """
    if not _is_model(value):
        msg = f"value: pysaju 의 결과 모델이 와야 하는데 {type(value).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return {key: _convert(getattr(value, key)) for key in _keys(type(value))}


def to_json(value: object, *, indent: int | None = None) -> str:
    """pysaju 의 결과 모델 하나 → JSON 문자열.

    :func:`to_json_dict` 의 결과를 한글이 그대로 보이게(``ensure_ascii=False``) 적습니다. ``indent`` 는 ``None``(한
    줄) 또는 0~16 의 정수입니다.
    """
    data = to_json_dict(value)
    spaces = None if indent is None else require_int_between(indent, 0, _MAX_INDENT, "indent")
    return json.dumps(data, ensure_ascii=False, indent=spaces)
