"""사주팔자 계산의 진입점."""

from __future__ import annotations

from datetime import date, datetime, tzinfo
from typing import Final, overload

from pysaju._validation import (
    require_aware_datetime,
    require_bool,
    require_day_boundary,
    require_gender,
    require_int,
    require_int_between,
)
from pysaju.astro.solar_terms import SAJU_FIRST_YEAR, SAJU_LAST_YEAR
from pysaju.constants import HEAVENLY_STEMS
from pysaju.exceptions import InvalidInputError
from pysaju.features.gyeokguk import get_gyeokguk, three_pillar_gyeokguk
from pysaju.features.hidden_stems import (
    hidden_stem_chart,
    hidden_stem_ten_god_chart,
    three_pillar_hidden_stem_chart,
    three_pillar_hidden_stem_ten_god_chart,
)
from pysaju.features.luck_pillars import luck_pillar_order, luck_pillars_from_instant
from pysaju.features.nayin import get_nayin_chart, three_pillar_nayin_chart
from pysaju.features.relations import find_relations
from pysaju.features.spirits import find_spirits
from pysaju.features.strength import get_day_master_strength, get_element_counts
from pysaju.features.ten_gods import get_ten_god_chart, three_pillar_ten_god_chart
from pysaju.features.twelve_spirits import get_twelve_spirit_chart, three_pillar_twelve_spirit_chart
from pysaju.features.twelve_stages import get_twelve_stage_chart, three_pillar_twelve_stage_chart
from pysaju.features.void_branches import get_void_branches
from pysaju.features.yongsin import get_climate_yongsin, get_yongsin
from pysaju.lunar.calendar_table import LUNAR_MAX_YEAR
from pysaju.lunar.convert import is_valid_solar_date, lunar_to_solar
from pysaju.models import FourPillars, SajuResult, ThreePillars, ThreePillarsResult, ThreePillarYongsin, TrueSolarTime
from pysaju.options import MIDNIGHT, DayBoundary, Gender
from pysaju.pillars import four_pillars, three_pillars_from_spans, three_pillars_on_date
from pysaju.solar_time.true_solar_time import (
    BirthMoment,
    aware_day_spans,
    aware_wall_text,
    resolve_aware_birth_moment,
    resolve_birth_moment,
)

#: 사주를 받는 양력 연도 — 절기 표 안쪽(양 끝 한 해씩은 여유)
SOLAR_YEARS: Final = (SAJU_FIRST_YEAR, SAJU_LAST_YEAR)
#: 사주를 받는 음력 연도 — 시작은 양력과 같고, 끝은 음력 표에 맞춥니다
LUNAR_YEARS: Final = (SAJU_FIRST_YEAR, LUNAR_MAX_YEAR)


@overload
def calculate_four_pillars(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    *,
    lunar: bool = ...,
    leap_month: bool = ...,
    true_solar_time: TrueSolarTime | None = ...,
    day_boundary: DayBoundary = ...,
    gender: Gender | None = ...,
) -> SajuResult: ...


@overload
def calculate_four_pillars(
    year: int,
    month: int,
    day: int,
    hour: None = ...,
    minute: None = ...,
    *,
    lunar: bool = ...,
    leap_month: bool = ...,
    true_solar_time: None = ...,
    day_boundary: DayBoundary = ...,
    gender: Gender | None = ...,
) -> ThreePillarsResult: ...


def calculate_four_pillars(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int | None = None,
    *,
    lunar: bool = False,
    leap_month: bool = False,
    true_solar_time: TrueSolarTime | None = None,
    day_boundary: DayBoundary = MIDNIGHT,
    gender: Gender | None = None,
) -> SajuResult | ThreePillarsResult:
    """한국에서 기록된 생년월일시로 사주팔자를 계산합니다.

    - ``year``·``month``·``day``·``hour``·``minute`` — 양력은 1800~2300년, 음력(``lunar=True``)은
      1800~2100년.
    - ``hour``·``minute`` 를 둘 다 생략(또는 ``None``)하면 생시를 모르는 것으로 보고 세 기둥만 계산해
      :class:`~pysaju.models.ThreePillarsResult` 를 돌려줍니다. 시각을 하나 골라 대입하지 않습니다 — 그날 안에서
      출생 시각에 따라 연·월·일주가 갈리면(절입이 든 날, 서머타임 시기) ``InvalidInputError`` 에 원인을 적습니다.
      이때 ``true_solar_time`` 과 ``day_boundary="jasi"``·``"splitJasi"`` 는 쓸 수 없습니다. 하나만 주면
      ``InvalidInputError`` 입니다.
    - ``lunar``·``leap_month`` — 음력 입력과 윤달 여부.
    - ``true_solar_time`` — 기본(``None``)은 기록 시각을 그때 한국 시계의 규칙(서머타임, UTC+8:30
      시절, 1908년 전 서울 지방평균시)으로 읽어 절입과 비교할 실제 순간을 구하고, 날짜와 시진은 그 시대의
      표준시(기록 시각에서 서머타임 한 시간만 뺀 시계)로 정합니다. :class:`TrueSolarTime` 을 넘기면 날짜와
      시진을 출생지 해시계로 정합니다.
    - ``day_boundary`` — 23시대 출생의 날짜 기준(``"midnight"``·``"jasi"``·``"splitJasi"``).
    - ``gender`` — ``"male"``·``"female"`` 을 넘기면 대운도 계산합니다(생시를 모르면 방향과 간지 순서만).

    값이 범위를 벗어나면 :class:`~pysaju.exceptions.InvalidInputError`, 타입이 틀리면 ``TypeError``.
    """
    is_lunar = require_bool(lunar, "lunar")
    is_leap = require_bool(leap_month, "leap_month")
    boundary = require_day_boundary(day_boundary)
    sex = None if gender is None else require_gender(gender)
    if true_solar_time is not None and not isinstance(true_solar_time, TrueSolarTime):
        msg = (
            f"true_solar_time: TrueSolarTime 또는 None 이 와야 하는데 {type(true_solar_time).__name__} 이(가) 왔습니다"
        )
        raise TypeError(msg)
    for value, name in ((year, "year"), (month, "month"), (day, "day")):
        require_int(value, name)
    h = None if hour is None else require_int_between(hour, 0, 23, "hour")
    mi = None if minute is None else require_int_between(minute, 0, 59, "minute")
    if (h is None) != (mi is None):
        msg = "hour·minute: 둘 다 넘기거나(생시를 앎) 둘 다 생략해야(생시를 모름) 합니다"
        raise InvalidInputError(msg)
    if h is None and true_solar_time is not None:
        msg = "true_solar_time: 생시를 모르면 진태양시 보정을 할 수 없습니다 — 보정할 시각이 없습니다"
        raise InvalidInputError(msg)
    if h is None and boundary != MIDNIGHT:
        msg = f"day_boundary: 생시를 모르면 {boundary!r} 를 쓸 수 없습니다 — 23시대 출생인지 알 수 없습니다"
        raise InvalidInputError(msg)

    y, m, d = _solar_date(year, month, day, lunar=is_lunar, leap_month=is_leap)
    if h is None or mi is None:
        return _three_pillars_result(three_pillars_on_date(y, m, d), sex)

    moment = resolve_birth_moment(y, m, d, h, mi, options=true_solar_time)
    return _saju_result(moment, boundary, sex)


def calculate_four_pillars_from_datetime(
    birth: datetime,
    *,
    longitude: float | None = None,
    equation_of_time: bool = True,
    day_boundary: DayBoundary = MIDNIGHT,
    gender: Gender | None = None,
) -> SajuResult:
    """시간대가 붙은 ``datetime`` 으로 사주팔자를 계산합니다 — 한국 밖에서 태어났거나 시각을 다른 시간대로 기록했을 때.

    - ``birth`` — 출생지 벽시계의 양력 날짜·시각과 그 시간대(``tzinfo``). ``ZoneInfo("America/New_York")`` 처럼 IANA
      시간대를 붙이면 그때 그곳의 서머타임까지 반영됩니다. 연도는 1800~2300년(그 벽시계의 날짜 기준)이고, 초 아래는
      버립니다.
    - ``longitude`` — 주지 않으면(``None``) 날짜와 시진을 그 순간 출생지 시계에서 서머타임(``dst()`` 가 양수일 때
      그만큼)만 걷어 낸 표준시로 정합니다. 출생지 경도(동경 +, 서경 −, −180~180)를 주면 그 경도의 해시계(진태양시)로
      정합니다. 기본 경도는 없습니다 — 한국 경도를 쓰려면 ``127.5`` 처럼 직접 주세요.
    - ``equation_of_time`` — 진태양시에 균시차를 넣을지. ``longitude`` 를 줄 때만 뜻이 있어, 경도 없이 ``False`` 를
      주면 :class:`~pysaju.exceptions.InvalidInputError` 입니다.
    - ``day_boundary``·``gender`` — :func:`calculate_four_pillars` 와 같습니다.

    시간대가 없는(naive) ``datetime`` 은 ``TypeError``, 범위 밖이면 :class:`~pysaju.exceptions.InvalidInputError`.
    생시를 모르면 이 함수가 아니라 :func:`calculate_four_pillars` 에 날짜만 넘기세요(한국 기록만).
    """
    when = require_aware_datetime(birth, "birth")
    use_equation = require_bool(equation_of_time, "equation_of_time")
    boundary = require_day_boundary(day_boundary)
    sex = None if gender is None else require_gender(gender)
    if longitude is None and not use_equation:
        msg = (
            "equation_of_time: 균시차는 진태양시에만 쓰입니다 — longitude 를 함께 주거나 equation_of_time 을 빼 주세요"
        )
        raise InvalidInputError(msg)
    # 경도는 TrueSolarTime 이 검증합니다(범위 밖 InvalidInputError, 수가 아니면 TypeError). 한국 기록용 기본 경도가
    # 끼어들지 않도록 여기서는 경도를 받았을 때만 만듭니다.
    solar = None if longitude is None else TrueSolarTime(longitude=longitude, equation_of_time=use_equation)
    require_int_between(when.year, *SOLAR_YEARS, "birth.year")
    moment = resolve_aware_birth_moment(when, options=solar)
    return _saju_result(moment, boundary, sex)


def calculate_four_pillars_from_date(
    birth_date: date,
    zone: tzinfo,
    *,
    gender: Gender | None = None,
) -> ThreePillarsResult:
    """출생지 시간대의 양력 날짜만 알 때(생시를 모름) 연주·월주·일주를 계산합니다.

    :func:`calculate_four_pillars_from_datetime` 의 생시 미상판이자, 날짜만 받는 :func:`calculate_four_pillars` 의
    해외판입니다. 그날 출생지 시계가 그 날짜를 가리킨 **모든 순간**에서 세 기둥이 같을 때만
    :class:`~pysaju.models.ThreePillarsResult` 를 돌려주고, 시각을 하나 골라 대입하지 않습니다.

    - ``birth_date`` — 출생지 달력의 양력 날짜(``datetime.date``, 1800~2300년). 시각까지 담긴 ``datetime`` 은 받지
      않습니다 — 생시를 안다면 :func:`calculate_four_pillars_from_datetime` 을 쓰세요.
    - ``zone`` — 출생지 시간대(``ZoneInfo("America/New_York")`` 같은 ``tzinfo``). 일주는 그 순간 출생지 시계에서
      서머타임(``dst()`` 가 양수일 때 그만큼)만 걷어 낸 표준시의 날짜입니다. ``dst()`` 가 ``None`` 인 고정 오프셋은
      벽시계 그대로입니다.
    - ``gender`` — 주면 대운의 방향과 간지 순서를 함께 냅니다.

    그날 안에서 출생 시각에 따라 기둥이 갈리면(절입이 든 날, 서머타임 시기에 표준시 날짜가 갈리는 날) 그 시계가
    그날을 건너뛰었으면(사모아 2011-12-30) :class:`~pysaju.exceptions.InvalidInputError` 입니다. 타입이 틀리면
    ``TypeError``.
    """
    if isinstance(birth_date, datetime) or not isinstance(birth_date, date):
        msg = (
            f"birth_date: 시각 없는 date 가 와야 하는데 {type(birth_date).__name__} 이(가) 왔습니다 — 생시를 알면 "
            "calculate_four_pillars_from_datetime 을 쓰세요"
        )
        raise TypeError(msg)
    if not isinstance(zone, tzinfo):
        msg = f"zone: tzinfo 가 와야 하는데 {type(zone).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    sex = None if gender is None else require_gender(gender)
    year, month, day = birth_date.year, birth_date.month, birth_date.day
    require_int_between(year, *SOLAR_YEARS, "birth_date.year")
    if datetime(year, month, day, 12, tzinfo=zone).utcoffset() is None:
        msg = "zone: 이 tzinfo 는 UTC 오프셋을 알려 주지 않습니다(utcoffset() 이 None) — 어느 순간인지 정할 수 없습니다"
        raise TypeError(msg)
    pillars = three_pillars_from_spans(
        aware_day_spans(year, month, day, zone),
        (year, month, day),
        wall_text=lambda instant: aware_wall_text(instant, zone),
        clock="출생지 시계",
        day_cause="서머타임 시기라 그날 일부 시각은 서머타임을 뺀 표준시로 다른 날입니다",
        hint="시각을 붙인 datetime 으로 calculate_four_pillars_from_datetime 을 써 주세요",
    )
    return _three_pillars_result(pillars, sex)


def _saju_result(moment: BirthMoment, boundary: DayBoundary, sex: Gender | None) -> SajuResult:
    """출생 순간 → 네 기둥과 부가 정보."""
    pillars = four_pillars(moment, boundary)
    luck = (
        None
        if sex is None
        else luck_pillars_from_instant(
            moment.instant,
            month_pillar=pillars.month,
            year_stem_index=HEAVENLY_STEMS.index(pillars.year.heavenly_stem),
            gender=sex,
        )
    )
    return SajuResult(
        year=pillars.year,
        month=pillars.month,
        day=pillars.day,
        hour=pillars.hour,
        ten_gods=get_ten_god_chart(pillars),
        void_branches=get_void_branches(pillars.day.heavenly_stem, pillars.day.earthly_branch),
        hidden_stems=hidden_stem_chart(pillars),
        hidden_stem_ten_gods=hidden_stem_ten_god_chart(pillars),
        twelve_stages=get_twelve_stage_chart(pillars),
        relations=find_relations(pillars),
        twelve_spirits=get_twelve_spirit_chart(pillars),
        spirits=find_spirits(pillars),
        nayin=get_nayin_chart(pillars),
        element_counts=get_element_counts(pillars),
        strength=get_day_master_strength(pillars),
        gyeokguk=get_gyeokguk(pillars),
        yongsin=get_yongsin(pillars),
        luck_pillars=luck,
    )


def _solar_date(year: int, month: int, day: int, *, lunar: bool, leap_month: bool) -> tuple[int, int, int]:
    """검증된 정수 날짜(양력 또는 음력) → 범위를 확인한 양력 날짜."""
    if lunar:
        require_int_between(year, *LUNAR_YEARS, "year")
        solar = lunar_to_solar(year, month, day, leap_month=leap_month)
        return solar.year, solar.month, solar.day
    require_int_between(year, *SOLAR_YEARS, "year")
    if not is_valid_solar_date(year, month, day):
        msg = f"달력에 없는 양력 날짜입니다: {year}-{month}-{day}"
        raise InvalidInputError(msg)
    return year, month, day


def _three_pillars_result(pillars: ThreePillars, gender: Gender | None) -> ThreePillarsResult:
    """세 기둥 → 생시 없이 구할 수 있는 값만 채운 결과. 강약·억부용신은 보류(``None``)입니다."""
    luck = (
        None
        if gender is None
        else luck_pillar_order(pillars.month, year_stem_index=pillars.year.stem_index, gender=gender)
    )
    return ThreePillarsResult(
        year=pillars.year,
        month=pillars.month,
        day=pillars.day,
        ten_gods=three_pillar_ten_god_chart(pillars),
        void_branches=get_void_branches(pillars.day.heavenly_stem, pillars.day.earthly_branch),
        hidden_stems=three_pillar_hidden_stem_chart(pillars),
        hidden_stem_ten_gods=three_pillar_hidden_stem_ten_god_chart(pillars),
        twelve_stages=three_pillar_twelve_stage_chart(pillars),
        relations=find_relations(pillars),
        twelve_spirits=three_pillar_twelve_spirit_chart(pillars),
        spirits=find_spirits(pillars),
        nayin=three_pillar_nayin_chart(pillars),
        element_counts=get_element_counts(pillars),
        gyeokguk=three_pillar_gyeokguk(pillars),
        yongsin=ThreePillarYongsin(climate=get_climate_yongsin(pillars)),
        luck_pillars=luck,
    )


def four_pillars_to_string(pillars: FourPillars) -> str:
    """네 기둥을 ``"경진연주, 무인월주, 갑자일주, 갑자시주"`` 형식의 문자열로."""
    if not isinstance(pillars, FourPillars):
        msg = f"pillars: FourPillars 가 와야 하는데 {type(pillars).__name__} 이(가) 왔습니다"
        raise TypeError(msg)
    return FourPillars.__str__(pillars)
