---
name: audit-architecture
description: pysaju 의 계층·모델·생성물 규약 위반을 찾습니다(읽기 전용). 새 모듈을 추가했거나 models/·saju.py·__init__.py·서브패키지 구조를 바꾼 뒤 사용하세요. 계층을 거스르는 import, 가변 모델, 손으로 고친 생성물, 공개 API 누락, 따라오지 못한 문서(docs-sync 표)를 잡아냅니다.
---

# 아키텍처 감사

**읽기 전용입니다.** 코드를 고치지 말고 위반을 보고하세요. 기준은 `AGENTS.md` §3 과
§5 입니다 — 먼저 읽으세요.

## 1. 계층 방향

허용되는 의존(위가 아래를 import):

```
__init__ → saju → features → pillars → {solar_time, lunar, astro} → {elements, ganji}
        → models → _validation → {constants, options, exceptions, _compat}
```

- `solar_time` 은 `astro`(균시차)를 import 할 수 있습니다. 반대는 안 됩니다.
- `lunar` 에서 `astro` 를 쓰는 곳은 생성·검증 전용 `lunar/_rules.py` 뿐입니다. 런타임 경로
  (`convert`·`calendar_table`)가 `astro` 를 import 하면 위반입니다. `astro` 는 `lunar` 를 import
  하지 않습니다.
- `constants`·`options`·`exceptions`·`_compat` 는 표준 라이브러리만 import 합니다.
- `__init__.py` 는 재수출만 — 함수 정의·계산이 있으면 위반.

import 그래프 추출:

```bash
grep -rnE "^(from|import) pysaju|^\s+from pysaju" src/pysaju
```

순환이 없는지, 위 화살표를 거스르는 줄이 없는지 확인합니다. `if TYPE_CHECKING:` 안의
import 도 방향 규칙을 따릅니다(타입만이라도 역방향 의존은 구조 신호입니다).

## 2. 모델

`src/pysaju/models/` 의 모든 클래스가:

- [ ] `@dataclass(frozen=True, slots=True)`
- [ ] 컬렉션 필드는 `tuple`(기본값 `()`), `list`·`dict` 필드 없음
- [ ] 어디서도 사후 대입이 없음: `grep -rnE "\.\w+ = |object\.__setattr__" src/pysaju` 결과를
      모델 인스턴스 기준으로 확인
- [ ] 파생값(한자·오행·음양)은 `@property` 또는 생성 전 계산
- [ ] 상속은 "A는 B다" 가 참일 때만. `SajuResult` 가 `FourPillars` 를 상속하는 것은 허용
      (사주 결과는 네 기둥에 정보를 더한 것), 기둥에 계산 메서드를 섞는 것은 아님

## 3. 이름·형태

- [ ] 서브패키지·모듈 이름이 표준 라이브러리와 겹치지 않음(`calendar`, `time`, `types`,
      `datetime`, `math`, `random`, `string`, `enum`). 타입 별칭은 `options.py`, 결과 모델은
      `models/` 에 둡니다(`types.py` 를 만들면 위반).
- [ ] `Enum` 사용 없음 — `Final` 상수 + `Literal`.
- [ ] 클래스 안에 빌트인 이름(`list`, `dict`, `type`, `str`) 메서드 없음 — 어노테이션을 가림.
- [ ] 공개 함수에 타입 힌트, `Any` 없음.

## 4. 생성물

- [ ] `astro/_terms_table.py`·`astro/_delta_t_table.py`·`lunar/_table.py`·`solar_time/_kst_table.py` 헤더에 "자동 생성 —
      직접 수정 금지" 와 생성 명령·체크섬이 있음
- [ ] 이번 diff 에서 생성물이 바뀌었다면 생성기(`scripts/generate_tables.py`)나 그 입력
      (`data/kasi/`, 천문 엔진)도 함께 바뀌었고, 생성기를 다시 돌린 결과와 같음:
      ```bash
      uv run python scripts/generate_tables.py --check
      ```
- [ ] 런타임이 생성물 대신 무거운 계산(합삭, 1800~2300 절기 재계산)을 하지 않음

## 5. 공개 API

- [ ] `pysaju.__all__` 의 이름이 전부 실제로 있고 중복이 없음, 전부 `docs/reference.md` 에
      설명이 있음(`tests/test_docs.py`)
- [ ] 내부 이름(`_` 접두사 모듈의 것)이 `__all__` 에 없음
- [ ] `py.typed` 존재

## 6. 문서 드리프트

- [ ] 이번 변경의 파일마다 `docs-sync` 스킬의 표를 걸었을 때, 요구되는 문서가 같은 변경에서 고쳐졌는가.
      빠진 문서는 **위반** 으로, 낡은 문장(파일:줄과 그 문장)과 함께 보고합니다.

## 7. 보고 형식

```
## 아키텍처 감사

### 위반
- src/pysaju/astro/solar_terms.py:5 — `from pysaju.lunar import …` : astro → lunar 의존 금지

### 확인 필요
- …

### 확인한 항목
계층 / 모델 / 이름 / 생성물 / 공개 API
```

위반이 없으면 "위반 없음" 과 확인한 범위를 적으세요.
