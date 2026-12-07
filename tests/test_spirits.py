"""신살(괴강·천을귀인·양인·월덕·문창·천덕·월덕합·천덕합·금여) — 기대값은 문헌에서 손으로 옮긴 표와 손으로 따진
원국입니다.

표는 우리 ``pysaju.constants`` 의 번호 표를 쓰지 않고 한글 글자로 다시 적었습니다. 출처는 docs/four-pillars.md
의 "신살" 절에 있는 대목입니다(「삼명통회」·「성학대성」 은 사고전서 영인본 스캔과 대조, 나머지는 전사본).

- 괴강 — 「삼명통회」 권6 魁罡 의 「此格有四日庚辰壬辰戊戌庚戌 … 獨除甲干」, 「연해자평」 论魁罡
- 천을귀인 — 「삼명통회」 권3 论天乙贵人 의 「甲戊庚牛羊六辛逢馬虎」(을기 서후·병정 저계·임계 토사는 같은 대목의
  「乙乃陰木已乃陰土 … 此二者喜見申子而為貴」, 「丙丁 … 以酉亥」, 「壬癸 … 以巳卯」).
  이문 「庚辛逢馬虎」 는 「고금도서집성」 예술전 권557
- 양인 — 「연해자평」 论阳刃 의 「以禄前一位是也；如甲禄在寅，卯为阳刃」, 「甲丙戊庚壬五阳有刃，乙丁己辛癸五阴无刃」,
  论日刃 의 「日刃有戊午、丙午、壬子」. 음간은 「삼명통회」 권3 论羊刃 의 「辰者乙之正位 … 未者丁之正位 … 戌者辛之正位
  … 丑者癸之正位」 와 「連珠刃如 … 戊午己未」
- 월덕 — 「성학대성」 권1 論月德貴人 의 「寅午戌月德在丙申子辰月德在壬亥卯未月德在甲巳酉丑月德在庚」
- 연간 기준 — 「삼명통회」 권3 论天乙貴人 의 「或年時互換貴如甲午人見辛丑時」·「假如丑未生人月日時得甲戊庚」·
  「凡生月日時遇天乙貴人」, 论羊刃 의 「太乙經云六甲生人逢乙卯丁卯為眞羊刃」. 모두 태어난 해를 기준으로 월·일·시만
  보므로 연간 기준에서는 연지를 세지 않습니다. 「성학대성」 의 문창 노래 「癸人見兎」 를 연간으로 읽는 것은 해석입니다
- 천덕 — 「오행정기」 권13 의 神白經
  「正丁二坤宮，三壬四辛同，五亥六是甲，七癸八艮宮，九丙十乙處，子巳必有功，庚居丑月內」
  (坤 신·艮 인 은 「삼명통회」 권3 의 「寅中有艮 … 申中有坤」)
- 월덕합 — 「성학대성」 권1 論月合 의 「寅午戌月在辛申子辰月在丁亥卯未月在己巳酉丑月在乙」
- 천덕합 — 「오행정기」 권13 의 「三曆會同有天德合日正壬三丁四丙六己七戊九辛十庚十二乙」(팔괘인 달은 없음)
- 금여 — 「삼명통회」 권3 論金轝 의 「金轝常居祿前二辰如甲子人祿在寅辰為金轝」. 건록은 「고금도서집성」 예술전 권557 의
  「甲祿在寅，乙祿在卯，丙戊祿在巳，丁己祿居午，庚祿居申，辛祿在酉，壬祿在亥，癸祿在子」
- 문창 — 「성학대성」 권1 論文昌 의 「甲乙巳午報君知　丙戊申宫丁巳鷄庚猪辛戌壬逢虎　癸人見兎入雲梯」(丁巳 의 巳 는
  주의 「丁生己」 대로 己)
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import get_args

import pytest

import pysaju
from pysaju import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    SPIRITS,
    FourPillars,
    InvalidInputError,
    Pillar,
    Spirit,
    calculate_four_pillars,
    find_spirits,
    get_twelve_stage,
)
from pysaju.options import BladeRule, LiteraryXin, NobleGeng, SpiritBase

# ---------------------------------------------------------------- 문헌에서 옮긴 표

#: 괴강 일주
LITERATURE_KUIGANG = ("경진", "임진", "무술", "경술")
#: 일간 → 천을귀인 지지
LITERATURE_NOBLE = {
    "갑": ("축", "미"), "무": ("축", "미"), "경": ("축", "미"),
    "을": ("자", "신"), "기": ("자", "신"),
    "병": ("해", "유"), "정": ("해", "유"),
    "임": ("묘", "사"), "계": ("묘", "사"),
    "신": ("인", "오"),
}  # fmt: skip
#: 「庚辛逢馬虎」 로 읽을 때 경의 천을귀인
LITERATURE_NOBLE_GENG_HORSE_TIGER = ("인", "오")
#: 양간의 양인
LITERATURE_YANG_BLADE = {"갑": "묘", "병": "오", "무": "오", "경": "유", "임": "자"}
#: 음간의 양인(「祿前一辰」 을 음간에도 쓸 때)
LITERATURE_YIN_BLADE = {"을": "진", "정": "미", "기": "미", "신": "술", "계": "축"}
#: 월지 → 월덕 천간
LITERATURE_MONTH_VIRTUE = {
    "인": "병", "오": "병", "술": "병",
    "신": "임", "자": "임", "진": "임",
    "해": "갑", "묘": "갑", "미": "갑",
    "사": "경", "유": "경", "축": "경",
}  # fmt: skip
#: 일간 → 문창 지지
LITERATURE_LITERARY = {
    "갑": "사", "을": "오", "병": "신", "정": "유", "무": "신",
    "기": "유", "경": "해", "신": "술", "임": "인", "계": "묘",
}  # fmt: skip
#: 신 일간의 문창을 통용 표대로 읽을 때 — 문헌 근거를 찾지 못한 통설(「성학대성」 주는 「子丑地下」 로 자를 뺍니다)
COMMON_XIN_LITERARY = "자"

#: 월지 → 천덕 — 천간인 달은 ("천간", 글자), 팔괘인 달은 그 괘가 든 ("지지", 글자)
LITERATURE_HEAVENLY_VIRTUE = {
    "인": ("천간", "정"), "묘": ("지지", "신"), "진": ("천간", "임"), "사": ("천간", "신"),
    "오": ("지지", "해"), "미": ("천간", "갑"), "신": ("천간", "계"), "유": ("지지", "인"),
    "술": ("천간", "병"), "해": ("천간", "을"), "자": ("지지", "사"), "축": ("천간", "경"),
}  # fmt: skip
#: 월지 → 월덕합 천간
LITERATURE_MONTH_VIRTUE_COMBINATION = {
    "인": "신", "오": "신", "술": "신",
    "신": "정", "자": "정", "진": "정",
    "해": "기", "묘": "기", "미": "기",
    "사": "을", "유": "을", "축": "을",
}  # fmt: skip
#: 월지 → 천덕합 천간(천덕이 천간인 여덟 달만)
LITERATURE_HEAVENLY_VIRTUE_COMBINATION = {
    "인": "임", "진": "정", "사": "병", "미": "기", "신": "무", "술": "신", "해": "경", "축": "을",
}  # fmt: skip
#: 천간 → 금여 지지(건록 앞 두 칸)
LITERATURE_GOLDEN_CARRIAGE = {
    "갑": "진", "을": "사", "병": "미", "정": "신", "무": "미",
    "기": "신", "경": "술", "신": "해", "임": "축", "계": "인",
}  # fmt: skip

POSITIONS = ("year", "month", "day", "hour")
SIXTY = [Pillar(HEAVENLY_STEMS[i % 10], EARTHLY_BRANCHES[i % 12]) for i in range(60)]


def _pillar(ganzhi: str) -> Pillar:
    """``"경진"`` 같은 두 글자 → 기둥(글자는 공개 상수에서 다시 골라 ``Literal`` 타입으로 맞춥니다)."""
    return Pillar(HEAVENLY_STEMS[HEAVENLY_STEMS.index(ganzhi[0])], EARTHLY_BRANCHES[EARTHLY_BRANCHES.index(ganzhi[1])])


def _where(slots: list[tuple[str, Pillar]], hit: Callable[[Pillar], bool]) -> tuple[str, ...]:
    return tuple(name for name, p in slots if hit(p))


def _expected(
    four: FourPillars,
    *,
    horse_tiger: bool,
    yin_blade: bool,
    xin_rat: bool,
    year_base: bool = False,
    extra: tuple[tuple[str, Pillar], ...] = (),
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """문헌의 표로 신살을 다시 따집니다 — 기준과 보는 곳은 docs/four-pillars.md 의 "보는 곳" 표.

    ``year_base`` 면 천을귀인·양인·문창을 연간으로 세고 연지는 보지 않습니다(「甲午人見辛丑時」·「生月日時遇」).
    괴강(일주)·월덕(월지)은 그대로입니다. ``extra`` 의 운 기둥은 원국 네 기둥 뒤에 "보는 곳" 으로만 더합니다.
    기준은 원국에서 옵니다.
    """
    slots = [*zip(POSITIONS, four.pillars, strict=True), *extra]
    stem_slots = [(name, p) for name, p in slots if not (year_base and name == "year")]
    stem = (four.year if year_base else four.day).heavenly_stem
    noble = LITERATURE_NOBLE_GENG_HORSE_TIGER if horse_tiger and stem == "경" else LITERATURE_NOBLE[stem]
    blades = {**LITERATURE_YANG_BLADE, **(LITERATURE_YIN_BLADE if yin_blade else {})}
    virtue = LITERATURE_MONTH_VIRTUE[four.month.earthly_branch]
    literary = COMMON_XIN_LITERARY if xin_rat and stem == "신" else LITERATURE_LITERARY[stem]
    kind, letter = LITERATURE_HEAVENLY_VIRTUE[four.month.earthly_branch]
    virtue_combination = LITERATURE_MONTH_VIRTUE_COMBINATION[four.month.earthly_branch]
    heavenly_combination = LITERATURE_HEAVENLY_VIRTUE_COMBINATION.get(four.month.earthly_branch)
    found = {
        "괴강": _where(slots, lambda p: str(p) in LITERATURE_KUIGANG) if str(four.day) in LITERATURE_KUIGANG else (),
        "천을귀인": _where(stem_slots, lambda p: p.earthly_branch in noble),
        "양인": _where(stem_slots, lambda p: p.earthly_branch == blades[stem]) if stem in blades else (),
        "월덕": _where(slots, lambda p: p.heavenly_stem == virtue),
        "문창": _where(stem_slots, lambda p: p.earthly_branch == literary),
        "천덕": _where(slots, lambda p: (p.heavenly_stem if kind == "천간" else p.earthly_branch) == letter),
        "월덕합": _where(slots, lambda p: p.heavenly_stem == virtue_combination),
        "천덕합": _where(slots, lambda p: p.heavenly_stem == heavenly_combination),
        "금여": _where(stem_slots, lambda p: p.earthly_branch == LITERATURE_GOLDEN_CARRIAGE[stem]),
    }
    return tuple((name, where) for name, where in found.items() if where)


def _sweep(
    *, horse_tiger: bool, yin_blade: bool, xin_rat: bool, year_base: bool = False
) -> list[tuple[str, object, object]]:
    """일주 60 × 월주 60 × 시주 12(갑자~을해)의 원국에서 문헌 표와 다른 결과를 모읍니다.

    연주는 일주·월주 번호의 합으로 60갑자를 돌려, 연주 자리의 괴강 겹침·월덕도 지나게 합니다.
    """
    geng: NobleGeng = "horse_tiger" if horse_tiger else "ox_goat"
    blade: BladeRule = "all" if yin_blade else "yang"
    xin: LiteraryXin = "rat" if xin_rat else "dog"
    base: SpiritBase = "year" if year_base else "day"
    charts = [
        FourPillars(SIXTY[(d + m) % 60], month, day, hour)
        for d, day in enumerate(SIXTY)
        for m, month in enumerate(SIXTY)
        for hour in SIXTY[:12]
    ]
    return [
        (str(four), ours, want)
        for four in charts
        if (
            ours := tuple(
                (s.name, s.positions)
                for s in find_spirits(four, base=base, noble_geng=geng, blade=blade, literary_xin=xin)
            )
        )
        != (want := _expected(four, horse_tiger=horse_tiger, yin_blade=yin_blade, xin_rat=xin_rat, year_base=year_base))
    ]


def _luck_sweep() -> list[tuple[str, str, str, object, object]]:
    """일주 60 × 월주 12(갑자~을해, 열두 월지) × 대운 60 의 원국에 세운(일주·대운 번호의 합)을 더해 문헌 표와 다른
    결과를 모읍니다. 연주·시주는 갑자로 둡니다 — 운 기둥이 놓이는 자리만 보는 대조입니다(기본 관법)."""
    found = []
    for d, day in enumerate(SIXTY):
        for month in SIXTY[:12]:
            for k, luck in enumerate(SIXTY):
                four = FourPillars(SIXTY[0], month, day, SIXTY[0])
                extra = (("luck", luck), ("year_luck", SIXTY[(d + k) % 60]))
                ours = tuple((s.name, s.positions) for s in find_spirits(four, extra=dict(extra)))
                want = _expected(four, horse_tiger=False, yin_blade=False, xin_rat=False, extra=extra)
                if ours != want:
                    found.append((str(four), str(luck), str(extra[1][1]), ours, want))
    return found


# ---------------------------------------------------------------- 문헌 표 전수 대조


@pytest.mark.parametrize("year_base", [False, True], ids=["day-stem", "year-stem"])
@pytest.mark.parametrize("horse_tiger", [False, True])
@pytest.mark.parametrize("yin_blade", [False, True])
@pytest.mark.parametrize("xin_rat", [False, True])
def test_every_chart_matches_the_literature_tables(
    horse_tiger: bool, yin_blade: bool, xin_rat: bool, year_base: bool
) -> None:
    # when
    mismatches = _sweep(horse_tiger=horse_tiger, yin_blade=yin_blade, xin_rat=xin_rat, year_base=year_base)

    # then
    assert mismatches == []


def test_luck_pillars_are_placed_by_the_literature_tables() -> None:
    # when
    mismatches = _luck_sweep()

    # then
    assert mismatches == []


# ---------------------------------------------------------------- 손으로 따진 원국


def test_a_chart_holding_the_first_five_spirits_and_the_month_virtue_combination() -> None:
    # given
    # 1987-12-09 03:30 은 정묘·임자·임진·임인
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)

    # when
    spirits = saju.spirits

    # then
    # 일주 임진은 괴강. 임의 귀인은 묘·사라 연지 묘, 임의 건록 해 앞 한 칸 자가 월지의 양인,
    # 월지 자(신자진)의 월덕 임이 월간·일간·시간, 임의 문창 인이 시지. 신자진월의 월덕합 정이 연간.
    # 자월의 천덕은 巽(사)라 지지 묘·자·진·인에 없고, 팔괘의 달이라 천덕합도 없고,
    # 임의 금여(건록 해 앞 두 칸 축)도 없습니다
    assert str(saju) == "정묘연주, 임자월주, 임진일주, 임인시주"
    assert spirits == (
        Spirit("괴강", ("day",)),
        Spirit("천을귀인", ("year",)),
        Spirit("양인", ("month",)),
        Spirit("월덕", ("month", "day", "hour")),
        Spirit("문창", ("hour",)),
        Spirit("월덕합", ("year",)),
    )


def test_kuigang_day_with_the_geng_reading_as_an_option() -> None:
    # given
    # 음력 2020년 윤4월 15일 10:00 은 경자·임오·경진·신사(docs/four-pillars.md 의 음력 예제)
    saju = calculate_four_pillars(2020, 4, 15, 10, 0, lunar=True, leap_month=True)

    # when
    default = find_spirits(saju)
    horse_tiger = find_spirits(saju, noble_geng="horse_tiger")

    # then
    # 경의 귀인 축·미는 없고 인·오로 읽으면 월지 오. 경의 양인 유·문창 해 없음, 월지 오의 월덕 병 없음.
    # 인오술월의 월덕합 신이 시간. 오월의 천덕은 乾(해)라 없고 천덕합도 없으며,
    # 경의 금여 술(건록 신 앞 두 칸)도 없습니다
    assert default == saju.spirits == (Spirit("괴강", ("day",)), Spirit("월덕합", ("hour",)))
    assert horse_tiger == (Spirit("괴강", ("day",)), Spirit("천을귀인", ("month",)), Spirit("월덕합", ("hour",)))


def test_year_stem_base_reads_the_noble_and_literary_branches_from_the_year_stem() -> None:
    # given
    # 1992-10-24 05:30 은 임신·경술·계유·을묘. 일간 계의 귀인 묘·사와 문창 묘가 시지 묘에 놓이고, 연간 임으로 보면
    # 귀인(묘·사)은 그대로 시지지만 문창은 인이라 없습니다. 양인(임 → 자)·월덕(술월 → 병)은 어느 쪽도 없습니다.
    saju = calculate_four_pillars(1992, 10, 24, 5, 30)

    # when
    by_day = find_spirits(saju)
    by_year = find_spirits(saju, base="year")

    # then
    assert str(saju) == "임신연주, 경술월주, 계유일주, 을묘시주"
    assert (by_day, by_year) == (
        (Spirit("천을귀인", ("hour",)), Spirit("문창", ("hour",))),
        (Spirit("천을귀인", ("hour",)),),
    )


def test_year_stem_base_does_not_count_the_year_branch_itself() -> None:
    # given
    # 연주 정유·월주 계해 — 정의 귀인 해·유 가운데 유는 연지 자신이라 세지 않고(「凡生月日時遇天乙貴人」), 월지 해만
    # 귀인입니다. 일간 갑의 귀인 축·미는 없습니다.
    four = FourPillars(Pillar("정", "유"), Pillar("계", "해"), Pillar("갑", "자"), Pillar("갑", "자"))

    # when
    nobles = [s for s in find_spirits(four, base="year") if s.name == "천을귀인"]

    # then
    assert nobles == [Spirit("천을귀인", ("month",))]


@pytest.mark.parametrize("base", ["day", "year"])
def test_kuigang_and_month_virtue_ignore_the_stem_base(base: SpiritBase) -> None:
    # given
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)

    # when
    names = {s.name: s.positions for s in find_spirits(saju, base=base)}

    # then
    # 괴강은 일주 임진, 월덕은 월지 자(임) — 기준이 천간이 아니라 기둥·월지라 base 와 상관없습니다
    assert (names["괴강"], names["월덕"]) == (("day",), ("month", "day", "hour"))


@pytest.mark.parametrize(
    ("pillars", "name", "positions"),
    [
        # 인월 → 천덕 정(천간의 달) — 연간 정
        (("정묘", "병인", "갑자", "갑자"), "천덕", ("year",)),
        # 묘월 → 천덕 坤(신, 팔괘의 달이라 지지) — 연지 신
        (("갑신", "정묘", "갑자", "갑자"), "천덕", ("year",)),
        # 인월 → 천덕합 임(정과 합) — 일간 임
        (("갑자", "병인", "임자", "갑자"), "천덕합", ("day",)),
        # 오월 → 월덕합 신(병과 합) — 시간 신
        (("갑자", "임오", "갑자", "신미"), "월덕합", ("hour",)),
        # 갑 일간 → 금여 진(건록 인 앞 두 칸) — 시지 진
        (("갑자", "병인", "갑자", "무진"), "금여", ("hour",)),
        # 계 일간 → 금여 인(건록 자 앞 두 칸) — 월지 인
        (("갑자", "병인", "계유", "갑자"), "금여", ("month",)),
    ],
    ids=[
        "heavenly-virtue-stem",
        "heavenly-virtue-trigram",
        "heavenly-combination",
        "month-combination",
        "carriage-jia",
        "carriage-gui",
    ],
)
def test_added_spirits_on_hand_worked_charts(
    pillars: tuple[str, str, str, str], name: str, positions: tuple[str, ...]
) -> None:
    # given
    four = FourPillars(*(_pillar(p) for p in pillars))

    # when
    found = [s.positions for s in find_spirits(four) if s.name == name]

    # then
    assert found == [positions]


@pytest.mark.parametrize("month", ["묘", "오", "유", "자"])
def test_heavenly_virtue_combination_is_absent_in_the_trigram_months(month: str) -> None:
    # given
    # 팔괘의 달(2·5·8·11월)은 「오행정기」 의 천덕합 목록에 없습니다 — 열 천간을 모두 놓아도 나오지 않아야 합니다
    month_pillar = next(p for p in SIXTY if p.earthly_branch == month)
    charts = [FourPillars(SIXTY[i], month_pillar, SIXTY[(i + 1) % 60], SIXTY[(i + 2) % 60]) for i in range(60)]

    # when
    names = {s.name for four in charts for s in find_spirits(four)}

    # then
    assert "천덕합" not in names


def test_a_chart_without_any_spirit_gives_an_empty_tuple() -> None:
    # given
    # 1987-03-08 07:40 은 정묘·계묘·병진·임진 — 병진은 괴강이 아니고, 병의 귀인 해·유, 양인 오, 문창 신이 없고,
    # 월지 묘(해묘미)의 월덕 갑도 없습니다
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when & then
    assert saju.spirits == find_spirits(saju) == ()


# ---------------------------------------------------------------- 괴강


@pytest.mark.parametrize("day", LITERATURE_KUIGANG)
def test_the_four_kuigang_days(day: str) -> None:
    # given
    four = FourPillars(Pillar("정", "묘"), Pillar("계", "묘"), _pillar(day), Pillar("정", "사"))

    # when & then
    assert Spirit("괴강", ("day",)) in find_spirits(four)


@pytest.mark.parametrize("day", ["갑진", "갑술", "병진", "병술", "무진", "임술"])
def test_other_days_on_jin_or_sul_are_not_kuigang(day: str) -> None:
    # given
    # 「獨除甲干」 — 갑진·갑술은 빠지고, 진·술 위의 다른 일주도 네 일주에 들지 않습니다
    four = FourPillars(Pillar("정", "묘"), Pillar("계", "묘"), _pillar(day), Pillar("정", "사"))

    # when & then
    assert "괴강" not in [s.name for s in find_spirits(four)]


def test_kuigang_on_other_pillars_counts_only_with_a_kuigang_day() -> None:
    # given
    # 「此格湏叠化重逄日位」 — 괴강은 일주의 격이고, 다른 기둥의 괴강 간지는 겹침으로 함께 적습니다
    stacked = FourPillars(Pillar("경", "진"), Pillar("무", "술"), Pillar("임", "진"), Pillar("경", "술"))
    not_on_day = FourPillars(Pillar("경", "진"), Pillar("무", "술"), Pillar("갑", "자"), Pillar("경", "술"))

    # when
    on_stacked = [s for s in find_spirits(stacked) if s.name == "괴강"]
    on_other = [s for s in find_spirits(not_on_day) if s.name == "괴강"]

    # then
    assert on_stacked == [Spirit("괴강", ("year", "month", "day", "hour"))]
    assert on_other == []


# ---------------------------------------------------------------- 천을귀인


@pytest.mark.parametrize("day", ["정유", "정해", "계사", "계묘"])
def test_day_noble_days_count_the_day_branch(day: str) -> None:
    # given
    # 「연해자평」 论日贵 — 「止有四日：丁酉、丁亥、癸巳、癸卯」. 일지가 일간의 귀인이면 일지도 자리입니다
    four = FourPillars(Pillar("갑", "자"), Pillar("병", "인"), _pillar(day), Pillar("갑", "진"))

    # when & then
    assert Spirit("천을귀인", ("day",)) in find_spirits(four)


@pytest.mark.parametrize(
    ("noble_geng", "expected"),
    [("ox_goat", ("year", "hour")), ("horse_tiger", ("month", "day"))],
)
def test_geng_noble_reading_moves_between_ox_goat_and_horse_tiger(
    noble_geng: NobleGeng, expected: tuple[str, ...]
) -> None:
    # given
    four = FourPillars(Pillar("기", "축"), Pillar("경", "오"), Pillar("경", "인"), Pillar("계", "미"))

    # when
    nobles = [s.positions for s in find_spirits(four, noble_geng=noble_geng) if s.name == "천을귀인"]

    # then
    assert nobles == [expected]


def test_xin_noble_is_horse_tiger_under_either_reading() -> None:
    # given
    four = FourPillars(Pillar("기", "축"), Pillar("경", "오"), Pillar("신", "묘"), Pillar("경", "인"))

    # when
    readings = {rule: find_spirits(four, noble_geng=rule) for rule in ("ox_goat", "horse_tiger")}

    # then
    assert readings["ox_goat"] == readings["horse_tiger"]
    assert Spirit("천을귀인", ("month", "hour")) in readings["ox_goat"]


# ---------------------------------------------------------------- 양인


@pytest.mark.parametrize("day", ["병오", "무오", "임자"])
def test_day_blade_days_count_the_day_branch(day: str) -> None:
    # given
    # 「연해자평」 论日刃 — 「日刃有戊午、丙午、壬子也」
    four = FourPillars(Pillar("갑", "인"), Pillar("갑", "인"), _pillar(day), Pillar("갑", "인"))

    # when & then
    assert Spirit("양인", ("day",)) in find_spirits(four)


@pytest.mark.parametrize(("stem", "branch"), sorted(LITERATURE_YIN_BLADE.items()))
def test_yin_stems_have_a_blade_only_when_asked(stem: str, branch: str) -> None:
    # given
    hour = {"진": Pillar("갑", "진"), "미": Pillar("을", "미"), "술": Pillar("갑", "술"), "축": Pillar("을", "축")}[
        branch
    ]
    four = FourPillars(Pillar("갑", "인"), Pillar("갑", "인"), _pillar(stem + "묘"), hour)

    # when
    default = [s.positions for s in find_spirits(four) if s.name == "양인"]
    all_stems = [s.positions for s in find_spirits(four, blade="all") if s.name == "양인"]

    # then
    assert (default, all_stems) == ([], [("hour",)])


@pytest.mark.parametrize("stem", sorted(LITERATURE_YANG_BLADE))
def test_yang_blade_sits_where_the_stem_reaches_its_peak(stem: str) -> None:
    # when & then
    # 「極盛之地十干中正處」 — 양간의 양인은 그 천간의 12운성 제왕 자리입니다
    assert get_twelve_stage(stem, LITERATURE_YANG_BLADE[stem]) == "제왕"


# ---------------------------------------------------------------- 월덕


def test_month_virtue_cycles_bing_jia_ren_geng_from_the_tiger_month() -> None:
    # when
    # 「其法從寅上起丙甲壬庚逐月順數周而復始」
    cycle = [
        LITERATURE_MONTH_VIRTUE[b] for b in ("인", "묘", "진", "사", "오", "미", "신", "유", "술", "해", "자", "축")
    ]

    # then
    assert cycle == ["병", "갑", "임", "경"] * 3


@pytest.mark.parametrize("month", ["병인", "병오", "병술", "임자", "임신", "임진", "갑인", "경진"])
def test_month_stem_itself_can_be_the_month_virtue(month: str) -> None:
    # given
    four = FourPillars(Pillar("계", "유"), _pillar(month), Pillar("을", "축"), Pillar("정", "해"))
    want = LITERATURE_MONTH_VIRTUE[month[1]] == month[0]

    # when
    virtue = [s.positions for s in find_spirits(four) if s.name == "월덕"]

    # then
    assert virtue == ([("month",)] if want else [])


def test_si_yu_chou_months_take_geng_not_gui() -> None:
    # given
    # 「삼명통회」 사고전서본 「故壬甲丙庚謂之月徳」 — 다른 전사본의 「壬甲丙癸」 는 따르지 않습니다
    four = FourPillars(Pillar("경", "자"), Pillar("계", "유"), Pillar("계", "묘"), Pillar("경", "신"))

    # when & then
    assert [s for s in find_spirits(four) if s.name == "월덕"] == [Spirit("월덕", ("year", "hour"))]


# ---------------------------------------------------------------- 문창


@pytest.mark.parametrize(("branch", "found"), [("술", True), ("자", False)])
def test_xin_literary_star_is_on_sul_not_ja(branch: str, found: bool) -> None:
    # given
    # 「獨辛不以生而以戌為文昌 … 子丑地下」
    hour = {"술": Pillar("무", "술"), "자": Pillar("무", "자")}[branch]
    four = FourPillars(Pillar("갑", "인"), Pillar("갑", "인"), Pillar("신", "묘"), hour)

    # when
    literary = [s.positions for s in find_spirits(four) if s.name == "문창"]

    # then
    assert literary == ([("hour",)] if found else [])


@pytest.mark.parametrize(("literary_xin", "expected"), [("dog", [("month",)]), ("rat", [("hour",)])])
def test_xin_literary_star_moves_to_ja_only_when_asked(
    literary_xin: LiteraryXin, expected: list[tuple[str, ...]]
) -> None:
    # given
    # 통용 표의 신 → 자는 문헌 근거를 찾지 못한 통설이라 옵션으로만 냅니다
    four = FourPillars(Pillar("갑", "인"), Pillar("갑", "술"), Pillar("신", "묘"), Pillar("무", "자"))

    # when
    literary = [s.positions for s in find_spirits(four, literary_xin=literary_xin) if s.name == "문창"]

    # then
    assert literary == expected


@pytest.mark.parametrize("stem", ["갑", "을", "병", "정", "무", "기", "경", "임", "계"])
def test_xin_literary_option_leaves_other_stems_alone(stem: str) -> None:
    # given
    # 연·월·일지는 어느 천간의 문창도 아닌 진·미·자·축으로 두고, 시지에만 그 천간의 문창을 둡니다
    branch = LITERATURE_LITERARY[stem]
    day = _pillar(stem + ("자" if HEAVENLY_STEMS.index(stem) % 2 == 0 else "축"))
    hour = _pillar(("갑" if EARTHLY_BRANCHES.index(branch) % 2 == 0 else "을") + branch)
    four = FourPillars(Pillar("무", "진"), Pillar("기", "미"), day, hour)

    # when
    readings = [find_spirits(four, literary_xin=rule) for rule in ("dog", "rat")]

    # then
    assert readings[0] == readings[1]
    assert [s.positions for s in readings[0] if s.name == "문창"] == [("hour",)]


@pytest.mark.parametrize(("day", "hour"), [("갑인", "갑오"), ("을묘", "을사"), ("경인", "갑술"), ("신묘", "을해")])
def test_literary_noble_seats_of_munseong_are_not_munchang(day: str, hour: str) -> None:
    # given
    # 문성귀인(「甲馬乙蛇 … 亥辛求庚逢戌狗」)은 갑을·경신 두 조가 문창과 뒤바뀐 다른 신살입니다
    four = FourPillars(Pillar("정", "묘"), Pillar("계", "묘"), _pillar(day), _pillar(hour))

    # when & then
    assert "문창" not in [s.name for s in find_spirits(four)]


# ---------------------------------------------------------------- 결과 모양


def test_spirits_come_in_the_order_of_the_spirit_names() -> None:
    # when
    names = [s.name for s in calculate_four_pillars(1987, 12, 9, 3, 30).spirits]

    # then
    assert (
        names == [name for name in SPIRITS if name in names] == ["괴강", "천을귀인", "양인", "월덕", "문창", "월덕합"]
    )


def test_spirit_names_are_parallel_korean_and_hanja() -> None:
    # when
    pairs = list(zip(pysaju.SPIRITS, pysaju.SPIRITS_HANJA, strict=True))

    # then
    assert pairs == [
        ("괴강", "魁罡"),
        ("천을귀인", "天乙貴人"),
        ("양인", "羊刃"),
        ("월덕", "月德"),
        ("문창", "文昌"),
        ("천덕", "天德"),
        ("월덕합", "月德合"),
        ("천덕합", "天德合"),
        ("금여", "金輿"),
    ]


def test_spirit_name_alias_lists_the_same_names_in_order() -> None:
    # when & then
    assert get_args(pysaju.SpiritName) == pysaju.SPIRITS


def test_spirit_hanja_property_spells_its_name() -> None:
    # when & then
    assert [s.hanja for s in calculate_four_pillars(1987, 12, 9, 3, 30).spirits] == [
        "魁罡",
        "天乙貴人",
        "羊刃",
        "月德",
        "文昌",
        "月德合",
    ]


@pytest.mark.parametrize("field", ["name", "positions"])
def test_spirit_cannot_be_modified(field: str) -> None:
    # given
    spirit = calculate_four_pillars(1987, 12, 9, 3, 30).spirits[0]

    # when & then
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(spirit, field, ())


# ---------------------------------------------------------------- 운의 기둥과 함께(손으로 따진 원국)


def test_luck_pillars_bring_spirits_the_chart_alone_lacks() -> None:
    # given
    # 1987-03-08 07:40 은 정묘·계묘·병진·임진 — 원국만으로는 신살이 없습니다.
    # 2026년(병오)에 걸린 대운은 기해(남자, 역행).
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)
    extra = {"luck": Pillar("기", "해"), "year_luck": Pillar("병", "오")}

    # when
    spirits = find_spirits(saju, extra=extra)

    # then
    # 병 일간의 귀인 해·유 가운데 대운 지지 해, 병의 건록 사 앞 한 칸 오가 세운 지지, 해묘미월의 월덕합 기가 대운
    # 천간. 월지 묘의 월덕 갑, 병의 문창 신, 묘월(坤)의 천덕 신, 병의 금여 미는 어느 운에도 없습니다
    assert (saju.spirits, spirits) == (
        (),
        (Spirit("천을귀인", ("luck",)), Spirit("양인", ("year_luck",)), Spirit("월덕합", ("luck",))),
    )


def test_luck_positions_follow_the_chart_and_then_the_insertion_order() -> None:
    # given
    # 1987-12-09 03:30 은 정묘·임자·임진·임인(괴강 일주). 대운 경술은 괴강 간지, 세운 임오의 천간 임은 자월의 월덕.
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)
    extra = {"luck": Pillar("경", "술"), "year_luck": Pillar("임", "오")}

    # when
    spirits = find_spirits(saju, extra=extra)

    # then
    assert spirits == (
        Spirit("괴강", ("day", "luck")),
        Spirit("천을귀인", ("year",)),
        Spirit("양인", ("month",)),
        Spirit("월덕", ("month", "day", "hour", "year_luck")),
        Spirit("문창", ("hour",)),
        Spirit("월덕합", ("year",)),
    )


def test_kuigang_luck_pillar_does_not_make_kuigang_without_a_kuigang_day() -> None:
    # given
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when
    spirits = find_spirits(saju, extra={"luck": Pillar("경", "진")})

    # then
    assert spirits == ()


def test_luck_pillar_cannot_move_the_bases_of_the_chart() -> None:
    # given
    # 세운 갑자의 지지 자가 월지였다면 월덕은 임이지만, 기준은 원국의 월지 묘(월덕 갑)입니다 — 그래서 갑자의 갑이 월덕.
    saju = calculate_four_pillars(1987, 3, 8, 7, 40)

    # when
    spirits = find_spirits(saju, extra={"year_luck": Pillar("갑", "자")})

    # then
    assert spirits == (Spirit("월덕", ("year_luck",)),)


@pytest.mark.parametrize("extra", [None, {}], ids=["none", "empty"])
def test_no_extra_gives_the_chart_spirits(extra: dict[str, Pillar] | None) -> None:
    # given
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)

    # when
    spirits = find_spirits(saju, extra=extra)

    # then
    assert spirits == saju.spirits


def test_three_pillars_take_luck_pillars_too() -> None:
    # given
    unknown = calculate_four_pillars(1987, 3, 8)

    # when
    spirits = find_spirits(unknown, extra={"luck": Pillar("기", "해")})

    # then
    # 병 일간의 귀인 해가 대운 지지, 묘월(해묘미)의 월덕합 기가 대운 천간
    assert spirits == (Spirit("천을귀인", ("luck",)), Spirit("월덕합", ("luck",)))


@pytest.mark.parametrize(
    ("extra", "error"),
    [
        ({"hour": Pillar("갑", "자")}, InvalidInputError),
        ({"": Pillar("갑", "자")}, InvalidInputError),
        ({"luck": "갑자"}, TypeError),
        ({1: Pillar("갑", "자")}, TypeError),
        ([("luck", Pillar("갑", "자"))], TypeError),
    ],
    ids=["reserved-key", "empty-key", "not-a-pillar", "non-str-key", "not-a-mapping"],
)
def test_invalid_extra_is_rejected(extra: object, error: type[Exception]) -> None:
    # given
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)

    # when & then
    with pytest.raises(error, match="extra"):
        _loose(find_spirits)(saju, extra=extra)


# ---------------------------------------------------------------- 입력 검증


def _loose(fn: Callable[..., object]) -> Callable[..., object]:
    """일부러 틀린 값을 넘기려고 정적 타입만 느슨하게 합니다."""
    return fn


@pytest.mark.parametrize(
    "rule",
    [
        {"noble_geng": "horse"},
        {"blade": "yin"},
        {"literary_xin": "ja"},
        {"base": "month"},
    ],
    ids=repr,
)
def test_unknown_spirit_rule_strings_are_invalid(rule: dict[str, object]) -> None:
    # given
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)

    # when & then
    with pytest.raises(InvalidInputError):
        _loose(find_spirits)(saju, **rule)


@pytest.mark.parametrize("rule", [{"noble_geng": None}, {"blade": True}, {"literary_xin": 0}, {"base": None}], ids=repr)
def test_non_string_spirit_rules_raise_type_error(rule: dict[str, object]) -> None:
    # given
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)

    # when & then
    with pytest.raises(TypeError, match="str"):
        _loose(find_spirits)(saju, **rule)


def test_spirit_rules_are_keyword_only() -> None:
    # given
    saju = calculate_four_pillars(1987, 12, 9, 3, 30)

    # when & then
    with pytest.raises(TypeError):
        _loose(find_spirits)(saju, "horse_tiger")


@pytest.mark.parametrize("bad", ["임진", None, ("임", "진")], ids=repr)
def test_find_spirits_requires_four_pillars(bad: object) -> None:
    # when & then
    with pytest.raises(TypeError):
        _loose(find_spirits)(bad)
