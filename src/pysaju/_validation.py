"""입력 검증.

규칙은 둘입니다.

- **타입이 틀리면 ``TypeError``.** 정수 자리에는 ``int`` 만 받습니다. ``bool`` 은 ``int`` 의
  하위형이지만 거부하고, ``2024.0`` 같은 ``float`` 도 거부합니다 — 날짜·시각에 소수가 들어오는 건
  대개 실수이기 때문입니다.
- **타입은 맞는데 값이 안 되면** :class:`~pysaju.exceptions.InvalidInputError`
  (``ValueError`` 의 하위형).

문자열 자리(천간·지지·성별·관법 …)도 같습니다 — ``str`` 이 아니면 ``TypeError``, ``str`` 인데 지원하지 않는 값이면
``InvalidInputError``. ``gender=None`` 처럼 공개 API 가 생략값으로 허용한 ``None`` 은 헬퍼에 닿기 전에 걸러냅니다.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import date, datetime, tzinfo

from pysaju.constants import EARTHLY_BRANCHES, HEAVENLY_STEMS, TWELVE_SPIRITS
from pysaju.exceptions import InvalidInputError
from pysaju.options import (
    BLADE_RULES,
    DAY_BOUNDARIES,
    EARTH_FOLLOWS_RULES,
    ELEMENT_BASES,
    GENDERS,
    GYEOKGUK_SOURCES,
    HALF_COMBINATION_RULES,
    LITERARY_XIN_RULES,
    NOBLE_GENG_RULES,
    PUNISHMENT_RULES,
    SMALL_LUCK_METHODS,
    SPIRIT_BASES,
    STRENGTH_METHODS,
    YIN_DIRECTIONS,
    BladeRule,
    DayBoundary,
    EarthFollows,
    EarthlyBranch,
    ElementBasis,
    Gender,
    GyeokgukSource,
    HalfCombinationRule,
    HeavenlyStem,
    LiteraryXin,
    NobleGeng,
    PunishmentRule,
    SmallLuckMethod,
    SpiritBase,
    StrengthMethod,
    TwelveSpirit,
    YinDirection,
)


def _show(value: object) -> str:
    return f"{value!r} ({type(value).__name__})"


def require_int(value: object, name: str) -> int:
    """``int`` 인지(``bool`` 제외) 확인하고 그대로 돌려줍니다."""
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{name}: int 가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    return value


def require_int_between(value: object, low: int, high: int, name: str, *, hint: str = "") -> int:
    """``low <= value <= high`` 인 ``int`` 인지 확인합니다. ``hint`` 를 주면 범위 밖 메시지 끝에 덧붙입니다."""
    number = require_int(value, name)
    if not low <= number <= high:
        msg = f"{name}: {low} 이상 {high} 이하여야 합니다 (받은 값 {number})" + (f" — {hint}" if hint else "")
        raise InvalidInputError(msg)
    return number


def require_real(value: object, name: str) -> float:
    """유한한 ``int`` 또는 ``float``(``bool`` 제외)인지 확인합니다."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        msg = f"{name}: 수(int·float)가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    try:
        finite = math.isfinite(value)
    except OverflowError:  # float 로 바꿀 수 없을 만큼 큰 int
        finite = False
    if not finite:
        msg = f"{name}: 유한한 수여야 합니다 (받은 값 {value!r})"
        raise InvalidInputError(msg)
    return float(value)


def require_bool(value: object, name: str) -> bool:
    """``True``·``False`` 만 받습니다(``0``·``1``·문자열 거부)."""
    if not isinstance(value, bool):
        msg = f"{name}: bool 이 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    return value


def _require_text(value: object, name: str) -> str:
    """``str`` 인지 확인합니다. 문자열이 아니면 ``TypeError`` 이고, 문자열인데 지원하지 않는 값은 호출한 쪽이
    ``InvalidInputError`` 로 처리합니다."""
    if not isinstance(value, str):
        msg = f"{name}: str 가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    return value


def require_heavenly_stem(value: object, name: str = "stem") -> HeavenlyStem:
    """한글 천간 한 글자(갑~계)."""
    _require_text(value, name)
    for stem in HEAVENLY_STEMS:
        if value == stem:
            return stem
    msg = f"{name}: 한글 천간 한 글자(갑~계)가 아닙니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_earthly_branch(value: object, name: str = "branch") -> EarthlyBranch:
    """한글 지지 한 글자(자~해)."""
    _require_text(value, name)
    for branch in EARTHLY_BRANCHES:
        if value == branch:
            return branch
    msg = f"{name}: 한글 지지 한 글자(자~해)가 아닙니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_gender(value: object, name: str = "gender") -> Gender:
    """``"male"`` 또는 ``"female"``."""
    _require_text(value, name)
    for gender in GENDERS:
        if value == gender:
            return gender
    msg = f"{name}: 지원하는 값은 {GENDERS!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_day_boundary(value: object, name: str = "day_boundary") -> DayBoundary:
    """``"midnight"``·``"jasi"``·``"splitJasi"`` 중 하나."""
    _require_text(value, name)
    for boundary in DAY_BOUNDARIES:
        if value == boundary:
            return boundary
    msg = f"{name}: 지원하는 값은 {DAY_BOUNDARIES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_yin_direction(value: object, name: str = "yin_direction") -> YinDirection:
    """``"reverse"``·``"same"`` 중 하나."""
    _require_text(value, name)
    for direction in YIN_DIRECTIONS:
        if value == direction:
            return direction
    msg = f"{name}: 지원하는 값은 {YIN_DIRECTIONS!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_earth_follows(value: object, name: str = "earth_follows") -> EarthFollows:
    """``"fire"``·``"water"`` 중 하나."""
    _require_text(value, name)
    for rule in EARTH_FOLLOWS_RULES:
        if value == rule:
            return rule
    msg = f"{name}: 지원하는 값은 {EARTH_FOLLOWS_RULES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_half_combination(value: object, name: str = "half_combination") -> HalfCombinationRule:
    """``"cardinal"``·``"any"``·``"off"`` 중 하나."""
    _require_text(value, name)
    for rule in HALF_COMBINATION_RULES:
        if value == rule:
            return rule
    msg = f"{name}: 지원하는 값은 {HALF_COMBINATION_RULES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_punishment_rule(value: object, name: str = "punishment") -> PunishmentRule:
    """``"pair"``·``"triple"`` 중 하나."""
    _require_text(value, name)
    for rule in PUNISHMENT_RULES:
        if value == rule:
            return rule
    msg = f"{name}: 지원하는 값은 {PUNISHMENT_RULES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_twelve_spirit(value: object, name: str = "spirit") -> TwelveSpirit:
    """한글 12신살 이름 하나(겁살~화개)."""
    _require_text(value, name)
    for spirit in TWELVE_SPIRITS:
        if value == spirit:
            return spirit
    msg = f"{name}: 12신살 이름(겁살~화개)이 아닙니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_spirit_base(value: object, name: str = "base") -> SpiritBase:
    """``"year"``·``"day"`` 중 하나."""
    _require_text(value, name)
    for base in SPIRIT_BASES:
        if value == base:
            return base
    msg = f"{name}: 지원하는 값은 {SPIRIT_BASES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_noble_geng(value: object, name: str = "noble_geng") -> NobleGeng:
    """``"ox_goat"``·``"horse_tiger"`` 중 하나."""
    _require_text(value, name)
    for rule in NOBLE_GENG_RULES:
        if value == rule:
            return rule
    msg = f"{name}: 지원하는 값은 {NOBLE_GENG_RULES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_literary_xin(value: object, name: str = "literary_xin") -> LiteraryXin:
    """``"dog"``·``"rat"`` 중 하나."""
    _require_text(value, name)
    for rule in LITERARY_XIN_RULES:
        if value == rule:
            return rule
    msg = f"{name}: 지원하는 값은 {LITERARY_XIN_RULES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_blade_rule(value: object, name: str = "blade") -> BladeRule:
    """``"yang"``·``"all"`` 중 하나."""
    _require_text(value, name)
    for rule in BLADE_RULES:
        if value == rule:
            return rule
    msg = f"{name}: 지원하는 값은 {BLADE_RULES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_labeled_items(value: object, reserved: tuple[str, ...], name: str) -> tuple[tuple[str, object], ...]:
    """문자열 키의 ``Mapping`` 인지 확인하고 ``(키, 값)`` 을 입력 순서대로 돌려줍니다.

    키는 호출자가 정하는 위치 이름입니다. ``str`` 이 아니면 ``TypeError``, 빈 문자열이거나 ``reserved`` 와
    겹치면 :class:`~pysaju.exceptions.InvalidInputError`. 값은 검사하지 않습니다 — 값의 타입은 부르는 쪽이 봅니다.
    """
    if not isinstance(value, Mapping):
        msg = f"{name}: Mapping(dict 등)이 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    items = tuple(value.items())
    for key, _ in items:
        if not isinstance(key, str):
            msg = f"{name}: 키는 str 이어야 하는데 {_show(key)} 이(가) 왔습니다"
            raise TypeError(msg)
        if not key:
            msg = f"{name}: 키에 빈 문자열은 쓸 수 없습니다"
            raise InvalidInputError(msg)
        if key in reserved:
            msg = f"{name}: 키 {key!r} 는 {reserved!r} 와 겹칩니다 — 다른 이름을 쓰세요"
            raise InvalidInputError(msg)
    return items


def require_plain_date(value: object, name: str, *, hint: str = "") -> date:
    """시각이 없는 ``date`` 인지 확인합니다. ``datetime``(``date`` 의 하위형)은 시각을 담고 있어 ``TypeError``.

    ``hint`` 를 주면 메시지 끝에 ``" — {hint}"`` 로 붙입니다(어느 함수를 대신 쓸지 등).
    """
    if isinstance(value, datetime) or not isinstance(value, date):
        msg = f"{name}: 시각 없는 date 가 와야 하는데 {_show(value)} 이(가) 왔습니다" + (f" — {hint}" if hint else "")
        raise TypeError(msg)
    return value


def require_tzinfo(value: object, name: str) -> tzinfo:
    """``tzinfo`` 인스턴스인지 확인합니다(시간대 이름 문자열은 ``TypeError`` — 런타임이 시간대를 찾지 않습니다)."""
    if not isinstance(value, tzinfo):
        msg = f"{name}: tzinfo 가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    return value


def require_aware_datetime(value: object, name: str) -> datetime:
    """시간대 정보가 있는 ``datetime`` 인지 확인합니다. naive 는 어느 시각인지 몰라 ``TypeError``."""
    if not isinstance(value, datetime):
        msg = f"{name}: datetime 이 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    if value.utcoffset() is None:
        msg = f"{name}: naive datetime 은 어느 시간대인지 알 수 없습니다 — tzinfo 를 붙여 주세요 ({value!r})"
        raise TypeError(msg)
    return value


def require_element_basis(value: object, name: str = "basis") -> ElementBasis:
    """``"characters"``·``"hidden_stems"`` 중 하나."""
    if not isinstance(value, str):
        msg = f"{name}: str 가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    for basis in ELEMENT_BASES:
        if value == basis:
            return basis
    msg = f"{name}: 지원하는 값은 {ELEMENT_BASES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_strength_method(value: object, name: str = "method") -> StrengthMethod:
    """``"gains"``·``"majority"`` 중 하나."""
    if not isinstance(value, str):
        msg = f"{name}: str 가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    for method in STRENGTH_METHODS:
        if value == method:
            return method
    msg = f"{name}: 지원하는 값은 {STRENGTH_METHODS!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_small_luck_method(value: object, name: str = "method") -> SmallLuckMethod:
    """``"hour"``·``"fixed"`` 중 하나."""
    if not isinstance(value, str):
        msg = f"{name}: str 가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    for method in SMALL_LUCK_METHODS:
        if value == method:
            return method
    msg = f"{name}: 지원하는 값은 {SMALL_LUCK_METHODS!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)


def require_gyeokguk_source(value: object, name: str = "source") -> GyeokgukSource:
    """``"revealed"``·``"main"`` 중 하나."""
    if not isinstance(value, str):
        msg = f"{name}: str 가 와야 하는데 {_show(value)} 이(가) 왔습니다"
        raise TypeError(msg)
    for source in GYEOKGUK_SOURCES:
        if value == source:
            return source
    msg = f"{name}: 지원하는 값은 {GYEOKGUK_SOURCES!r} 입니다 (받은 값 {value!r})"
    raise InvalidInputError(msg)
