"""결과 모델 — 불변성·파생 속성·공개 API."""

from __future__ import annotations

import dataclasses
import importlib
from datetime import UTC
from typing import get_args

import pytest

import pysaju
from pysaju import (
    BalanceYongsin,
    ClimateYongsin,
    DayMasterStrength,
    DayTenGodPair,
    ElementCounts,
    ElementPair,
    FourPillars,
    Gyeokguk,
    HiddenStemChart,
    HiddenStems,
    HiddenStemTenGodChart,
    HiddenStemTenGods,
    LuckPillar,
    LuckPillarInfo,
    LunarDate,
    MonthlyLuck,
    Nayin,
    NayinChart,
    Pillar,
    Relation,
    Reveal,
    Root,
    SajuResult,
    SolarDate,
    SolarTerm,
    Spirit,
    TenGodChart,
    TenGodPair,
    ThreePillarsResult,
    TrueSolarTime,
    TwelveSpiritChart,
    TwelveStageChart,
    YearlyLuck,
    YinYangPair,
    Yongsin,
    calculate_four_pillars,
    get_daily_luck,
    get_monthly_luck,
    get_solar_term,
    get_yearly_luck,
)
from pysaju.options import EarthlyBranch, HeavenlyStem

MODELS = [
    BalanceYongsin, ClimateYongsin, DayMasterStrength, DayTenGodPair, ElementCounts, ElementPair, FourPillars,
    Gyeokguk, HiddenStemChart, HiddenStemTenGodChart, HiddenStemTenGods, HiddenStems, LuckPillar, LuckPillarInfo,
    LunarDate, MonthlyLuck, Nayin, NayinChart, Pillar, Relation, Reveal, Root, SajuResult, SolarDate, SolarTerm,
    Spirit, TenGodChart, TenGodPair, TrueSolarTime, TwelveSpiritChart, TwelveStageChart, YearlyLuck, YinYangPair,
    Yongsin,
]  # fmt: skip


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.__name__)
def test_models_are_frozen_slotted_dataclasses(model: type) -> None:
    # when
    params = vars(model)["__dataclass_params__"]

    # then
    assert (params.frozen, "__slots__" in vars(model)) == (True, True)


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.__name__)
def test_models_have_no_mutable_collection_fields(model: type) -> None:
    # when
    fields = vars(model)["__dataclass_fields__"].values()
    mutable = [f.name for f in fields if any(t in str(f.type) for t in ("list", "dict", "set["))]

    # then
    assert mutable == []


@pytest.mark.parametrize(
    "field",
    ["day", "ten_gods", "hidden_stems", "hidden_stem_ten_gods", "twelve_stages", "relations", "twelve_spirits",
     "spirits", "nayin", "element_counts", "strength", "gyeokguk",
     "yongsin", "luck_pillars"],
)  # fmt: skip
def test_saju_result_cannot_be_modified(field: str) -> None:
    # given
    saju = calculate_four_pillars(2000, 1, 1, 0, 0, gender="male")

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(saju, field, Pillar("갑", "자"))


def test_returned_dicts_are_copies() -> None:
    # given
    saju = calculate_four_pillars(2000, 1, 1, 0, 0)

    # when
    saju.to_dict()["day"] = "갑자"

    # then
    assert saju.to_dict()["day"] == "무오"


def test_hidden_stems_are_a_tuple() -> None:
    # when
    stems = calculate_four_pillars(2000, 1, 1, 0, 0).hidden_stems.day.stems

    # then
    assert isinstance(stems, tuple)


@pytest.mark.parametrize("field", ["year", "day"])
def test_twelve_stage_chart_cannot_be_modified(field: str) -> None:
    # given
    chart = calculate_four_pillars(2000, 1, 1, 0, 0).twelve_stages

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(chart, field, "장생")


def test_twelve_stage_names_are_parallel_korean_and_hanja_tuples() -> None:
    # when
    names = (pysaju.TWELVE_STAGES, pysaju.TWELVE_STAGES_HANJA)

    # then
    assert (type(names[0]), type(names[1]), len(names[0]), len(names[1])) == (tuple, tuple, 12, 12)


def test_twelve_stage_names_spell_each_stage_in_korean_and_hanja() -> None:
    # when
    pairs = list(zip(pysaju.TWELVE_STAGES, pysaju.TWELVE_STAGES_HANJA, strict=True))

    # then
    # 「삼명통회」 권2 寄生十二宫 의 순서(长生·沐浴·冠带·临官·帝旺·衰·病·死·墓·绝·胎·养)
    # 임관 자리는 우리 이름 건록(建祿)
    assert pairs == [
        ("장생", "長生"), ("목욕", "沐浴"), ("관대", "冠帶"), ("건록", "建祿"), ("제왕", "帝旺"), ("쇠", "衰"),
        ("병", "病"), ("사", "死"), ("묘", "墓"), ("절", "絶"), ("태", "胎"), ("양", "養"),
    ]  # fmt: skip


def test_twelve_stage_alias_lists_the_same_names_in_order() -> None:
    # when & then
    assert get_args(pysaju.TwelveStage) == pysaju.TWELVE_STAGES


@pytest.mark.parametrize("field", ["year", "hour"])
def test_twelve_spirit_chart_cannot_be_modified(field: str) -> None:
    # given
    chart = calculate_four_pillars(2000, 1, 1, 0, 0).twelve_spirits

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(chart, field, "겁살")


def test_twelve_spirit_names_are_parallel_korean_and_hanja_tuples() -> None:
    # when
    names = (pysaju.TWELVE_SPIRITS, pysaju.TWELVE_SPIRITS_HANJA)

    # then
    assert (type(names[0]), type(names[1]), len(names[0]), len(names[1])) == (tuple, tuple, 12, 12)


def test_twelve_spirit_names_spell_each_spirit_in_korean_and_hanja() -> None:
    # when
    pairs = list(zip(pysaju.TWELVE_SPIRITS, pysaju.TWELVE_SPIRITS_HANJA, strict=True))

    # then
    # 현대 한국 통용 이름과 표기 — 고전은 망신 자리를 亡神, 육해 자리를 六厄 으로 적습니다(docs/four-pillars.md)
    assert pairs == [
        ("겁살", "劫殺"), ("재살", "災殺"), ("천살", "天殺"), ("지살", "地殺"), ("연살", "年殺"), ("월살", "月殺"),
        ("망신", "亡身"), ("장성", "將星"), ("반안", "攀鞍"), ("역마", "驛馬"), ("육해", "六害"), ("화개", "華蓋"),
    ]  # fmt: skip


def test_twelve_spirit_alias_lists_the_same_names_in_order() -> None:
    # when & then
    assert get_args(pysaju.TwelveSpirit) == pysaju.TWELVE_SPIRITS


def test_luck_pillars_are_a_tuple() -> None:
    # when
    luck = calculate_four_pillars(2000, 1, 1, 0, 0, gender="male").luck_pillars

    # then
    assert luck is not None
    assert isinstance(luck.pillars, tuple)


def test_monthly_luck_is_a_tuple_of_twelve() -> None:
    # when
    months = get_monthly_luck(calculate_four_pillars(2000, 1, 1, 0, 0), 2026)

    # then
    assert (type(months), len(months)) == (tuple, 12)


@pytest.mark.parametrize("field", ["pillar", "ten_gods", "start", "luck_pillar"])
def test_yearly_luck_cannot_be_modified(field: str) -> None:
    # given
    luck = get_yearly_luck(calculate_four_pillars(2000, 1, 1, 0, 0, gender="male"), 2026)

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(luck, field, None)


@pytest.mark.parametrize("field", ["date", "pillar", "ten_gods"])
def test_daily_luck_cannot_be_modified(field: str) -> None:
    # given
    luck = get_daily_luck(calculate_four_pillars(2000, 1, 1, 0, 0), 2026, 12, 2)

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(luck, field, None)


@pytest.mark.parametrize(
    ("stem", "branch", "hanja", "element", "yin_yang"),
    [
        ("갑", "자", "甲子", ("목", "수"), ("양", "양")),
        ("을", "축", "乙丑", ("목", "토"), ("음", "음")),
        ("무", "진", "戊辰", ("토", "토"), ("양", "양")),
        ("신", "유", "辛酉", ("금", "금"), ("음", "음")),
        ("계", "해", "癸亥", ("수", "수"), ("음", "음")),
    ],
)
def test_pillar_derived_properties(
    stem: HeavenlyStem, branch: EarthlyBranch, hanja: str, element: tuple[str, str], yin_yang: tuple[str, str]
) -> None:
    # when
    p = Pillar(stem, branch)

    # then
    assert (p.korean, p.hanja, (p.element.stem, p.element.branch), (p.yin_yang.stem, p.yin_yang.branch)) == (
        stem + branch,
        hanja,
        element,
        yin_yang,
    )


def test_hanja_dict_pairs_korean_and_hanja() -> None:
    # when
    shown = calculate_four_pillars(2000, 1, 1, 0, 0).to_hanja_dict()["day"]

    # then
    assert shown == {"korean": "무오", "hanja": "戊午"}


def test_true_solar_time_defaults() -> None:
    # when
    options = TrueSolarTime()

    # then
    assert (options.longitude, options.equation_of_time, options.historical_dst) == (127.5, True, True)


def test_solar_term_date_is_utc_aware() -> None:
    # when
    term = get_solar_term(2024, 2)

    # then
    assert term.date.tzinfo is UTC


def test_every_public_name_is_importable_and_unique() -> None:
    # when
    missing = [name for name in pysaju.__all__ if not hasattr(pysaju, name)]

    # then
    assert (missing, len(set(pysaju.__all__)) == len(pysaju.__all__)) == ([], True)


def test_public_api_exposes_no_private_names() -> None:
    # when
    private = [name for name in pysaju.__all__ if name.startswith("_") and name != "__version__"]

    # then
    assert private == []


@pytest.mark.parametrize("name", [n for n in pysaju.__all__ if callable(getattr(pysaju, n))])
def test_public_callables_live_in_public_modules(name: str) -> None:
    # when
    module = getattr(pysaju, name).__module__

    # then
    assert importlib.import_module(module) is not None
    assert not any(part.startswith("_") for part in module.split(".")[1:])


#: develop(da9a9c2) 의 생성자 필드 순서 — 공개 결과 모델의 위치 인자 호환을 고정합니다. 태원·명궁은 필드가 아니라
#: 프로퍼티라 이 순서에 들지 않습니다.
PREVIOUS_FIELDS = {
    "SajuResult": [
        "year", "month", "day", "hour", "ten_gods", "void_branches", "hidden_stems", "hidden_stem_ten_gods",
        "twelve_stages", "relations", "twelve_spirits", "spirits", "nayin", "element_counts", "strength", "gyeokguk",
        "yongsin", "luck_pillars",
    ],
    "ThreePillarsResult": [
        "year", "month", "day", "ten_gods", "void_branches", "hidden_stems", "hidden_stem_ten_gods", "twelve_stages",
        "relations", "twelve_spirits", "spirits", "nayin", "element_counts", "gyeokguk", "yongsin", "luck_pillars",
    ],
}  # fmt: skip


@pytest.mark.parametrize("model", [SajuResult, ThreePillarsResult], ids=lambda m: m.__name__)
def test_result_constructor_keeps_the_previous_positional_fields(model: type[SajuResult | ThreePillarsResult]) -> None:
    # when
    names = [f.name for f in dataclasses.fields(model)]

    # then
    assert names == PREVIOUS_FIELDS[model.__name__]


@pytest.mark.parametrize("birth", [(1987, 3, 8, 7, 40), (1987, 3, 8)], ids=["four-pillars", "three-pillars"])
def test_result_rebuilt_from_previous_positional_arguments_keeps_luck_and_palaces(birth: tuple[int, ...]) -> None:
    # given
    saju = calculate_four_pillars(*birth, gender="male")
    previous_arguments = [getattr(saju, name) for name in PREVIOUS_FIELDS[type(saju).__name__]]

    # when
    rebuilt = type(saju)(*previous_arguments)

    # then
    assert (rebuilt, rebuilt.luck_pillars, rebuilt.taiwon, rebuilt.myeonggung) == (
        saju,
        saju.luck_pillars,
        saju.taiwon,
        saju.myeonggung,
    )
