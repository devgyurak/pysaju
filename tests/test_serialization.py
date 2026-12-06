"""결과 모델의 JSON 직렬화 — ``to_json_dict``·``to_json``.

기대값은 손으로 따진 원국(1987-03-08 07:40 = 정묘·계묘·병진·임진, 음력 1987년 2월 9일)과 KASI 역서의 2025년 춘분
절입(한국 시각 3월 20일 18:01 = UTC 09:01)에서 옵니다. 키 목록은 모델의 필드를 문서(``docs/reference.md``)대로 따로
적은 것입니다.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import datetime
from typing import get_args

import pytest

import pysaju
from pysaju import (
    InvalidInputError,
    JsonValue,
    Pillar,
    SolarTerm,
    calculate_four_pillars,
    get_solar_term,
    get_solar_terms_of_year,
    solar_to_lunar,
    to_json,
    to_json_dict,
)
from pysaju.models.serialization import _PUBLIC_MODELS
from pysaju.solar_time.true_solar_time import BirthMoment

#: 네 기둥 결과와 세 기둥 결과가 함께 쓰는 최상위 키(``SajuResult`` 의 필드 순서)
RESULT_KEYS = [
    "year", "month", "day", "hour", "ten_gods", "void_branches", "hidden_stems", "hidden_stem_ten_gods",
    "twelve_stages", "relations", "twelve_spirits", "spirits", "nayin", "element_counts", "strength", "gyeokguk",
    "yongsin", "luck_pillars", "taiwon", "myeonggung",
]  # fmt: skip


class MyPillar(Pillar):
    """사용자가 공개 모델을 상속한 클래스."""


@dataclasses.dataclass(frozen=True)
class Foreign:
    """pysaju 밖에서 정의한 데이터클래스."""

    value: int


def test_pillar_carries_its_korean_and_hanja_spelling() -> None:
    # when
    data = to_json_dict(calculate_four_pillars(1987, 3, 8, 7, 40))

    # then
    assert [data["year"], data["hour"]] == [
        {"heavenly_stem": "정", "earthly_branch": "묘", "korean": "정묘", "hanja": "丁卯"},
        {"heavenly_stem": "임", "earthly_branch": "진", "korean": "임진", "hanja": "壬辰"},
    ]


def test_four_pillar_result_lists_every_field_in_declaration_order() -> None:
    # when
    keys = list(to_json_dict(calculate_four_pillars(1987, 3, 8, 7, 40)))

    # then
    assert keys == RESULT_KEYS


def test_three_pillar_result_uses_the_same_direct_keys_in_the_same_order() -> None:
    # when
    keys = list(to_json_dict(calculate_four_pillars(1987, 3, 8)))

    # then
    assert keys == RESULT_KEYS


def test_three_pillar_result_writes_pending_judgements_as_null() -> None:
    # when
    data = json.loads(to_json(calculate_four_pillars(1987, 3, 8)))

    # then
    assert [data["hour"], data["strength"], data["yongsin"]["balance"]] == [None, None, None]


def test_tuples_become_json_arrays() -> None:
    # when
    data = json.loads(to_json(calculate_four_pillars(1987, 3, 8, 7, 40)))

    # then
    assert (data["void_branches"], data["relations"][0]) == (
        ["자", "축"],
        {"kind": "천간합", "members": [["year", "정"], ["hour", "임"]], "result": "목"},
    )


def test_hanja_property_is_carried_next_to_the_fields() -> None:
    # when
    gyeokguk = to_json_dict(calculate_four_pillars(1987, 3, 8, 7, 40).gyeokguk)

    # then
    assert gyeokguk == {
        "name": "정인격",
        "reason": "main",
        "ten_god": "정인",
        "stem": "을",
        "slot": "main",
        "revealed_positions": [],
        "candidates": [],
        "hanja": "正印格",
    }


def test_counted_properties_are_not_duplicated_into_the_output() -> None:
    # when
    keys = list(to_json_dict(calculate_four_pillars(1987, 3, 8, 7, 40).strength))

    # then
    assert keys == ["day_master", "in_season", "on_day_branch", "with_support", "supporters", "level", "method"]


def test_datetime_becomes_an_iso_string_with_its_utc_offset() -> None:
    # when
    data = to_json_dict(get_solar_term(2025, 5))

    # then
    assert data == {"index": 5, "name": "춘분", "hanja": "春分", "date": "2025-03-20T09:01:00+00:00"}


def test_lunar_date_keeps_the_leap_month_flag() -> None:
    # when
    data = to_json_dict(solar_to_lunar(1987, 3, 8))

    # then
    assert data == {"year": 1987, "month": 2, "day": 9, "is_leap_month": False}


def test_luck_pillar_start_is_written_as_iso_text_of_the_same_instant() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="male")
    assert saju.luck_pillars is not None

    # when
    start = json.loads(to_json(saju))["luck_pillars"]["pillars"][0]["start"]

    # then
    assert datetime.fromisoformat(start) == saju.luck_pillars.pillars[0].start


def test_json_text_parses_back_to_the_same_data() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40, gender="female")

    # when
    parsed = json.loads(to_json(saju))

    # then
    assert parsed == to_json_dict(saju)


def test_json_text_keeps_korean_letters_unescaped() -> None:
    # when
    text = to_json(Pillar("갑", "자"))

    # then
    assert text == '{"heavenly_stem": "갑", "earthly_branch": "자", "korean": "갑자", "hanja": "甲子"}'


def test_indent_spreads_the_text_over_lines() -> None:
    # when
    text = to_json(Pillar("갑", "자"), indent=2)

    # then
    assert text.splitlines()[:2] == ["{", '  "heavenly_stem": "갑",']


def test_every_call_returns_a_new_dict() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)
    to_json_dict(saju)["year"] = "갑자"

    # when
    year = to_json_dict(saju)["year"]

    # then
    assert year == {"heavenly_stem": "정", "earthly_branch": "묘", "korean": "정묘", "hanja": "丁卯"}


@pytest.mark.parametrize(
    "value",
    [get_solar_terms_of_year(2025), {"year": "정묘"}, "정묘", None, Pillar, Foreign(1)],
    ids=["tuple", "dict", "str", "None", "model-class", "foreign-dataclass"],
)
def test_non_model_values_are_rejected(value: object) -> None:
    # when & then
    with pytest.raises(TypeError, match="value"):
        to_json_dict(value)


@pytest.mark.parametrize(("indent", "error"), [(True, TypeError), (1.5, TypeError), (-1, InvalidInputError)])
def test_invalid_indent_is_rejected(indent: object, error: type[Exception]) -> None:
    # when & then
    with pytest.raises(error, match="indent"):
        to_json(Pillar("갑", "자"), indent=indent)  # ty: ignore[invalid-argument-type] — 잘못된 타입을 일부러 넘김


def test_nested_charts_and_luck_of_three_pillar_result_keep_their_own_shape() -> None:
    # given
    three = json.loads(to_json(calculate_four_pillars(1987, 3, 8, gender="male")))
    four = json.loads(to_json(calculate_four_pillars(1987, 3, 8, 7, 40, gender="male")))

    # when
    shapes = [(list(d["ten_gods"]), list(d["luck_pillars"])) for d in (three, four)]

    # then
    assert shapes == [
        (["year", "month", "day"], ["forward", "pillars"]),
        (
            ["year", "month", "day", "hour"],
            ["forward", "start_age", "start_years", "start_months", "start_days", "pillars"],
        ),
    ]


def test_subclass_of_a_public_model_is_written_in_its_public_parent_shape() -> None:
    # when
    data = to_json_dict(MyPillar("갑", "자"))

    # then
    assert data == {"heavenly_stem": "갑", "earthly_branch": "자", "korean": "갑자", "hanja": "甲子"}


def test_internal_calculation_object_is_not_a_public_model() -> None:
    # when & then
    with pytest.raises(TypeError, match="value"):
        to_json_dict(BirthMoment(instant=0, local=0.0))


def test_naive_datetime_inside_a_model_is_rejected_instead_of_losing_its_offset() -> None:
    # given
    term = SolarTerm(5, "춘분", "春分", datetime(2025, 3, 20, 9, 1))

    # when & then
    with pytest.raises(TypeError, match="datetime"):
        to_json(term)


def test_public_model_list_covers_every_exported_dataclass() -> None:
    # when
    exported = {
        obj
        for name in pysaju.__all__
        if isinstance(obj := getattr(pysaju, name), type) and dataclasses.is_dataclass(obj)
    }

    # then
    assert exported == _PUBLIC_MODELS


def test_json_value_alias_can_be_combined_at_runtime() -> None:
    # when
    payload = JsonValue | bytes

    # then
    assert bytes in get_args(payload)
