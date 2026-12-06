---
name: verify
description: pysaju 의 전체 품질 게이트를 순서대로 실행하고 실패를 진단합니다. 작업을 끝내기 전, 커밋 전, 또는 "검증해줘"·"게이트 돌려줘" 라고 할 때 사용하세요. 포맷 → 린트 → 타입 → 테스트+커버리지 → 출처 검사 순서입니다.
---

# 게이트 실행

**다섯 개를 전부 통과해야 작업이 끝난 것입니다.** 순서가 중요합니다. 돌리기 전에 `docs-sync` 스킬로 문서를
먼저 맞추세요 — `tests/test_docs.py` 가 문서 예제를 코드와 대조하므로, 문서를 나중에 고치면 게이트를 한 번 더 돌게 됩니다.

```bash
uv run ruff format \
  && uv run ruff check --fix \
  && uv run ty check \
  && uv run pytest \
  && uv run python scripts/check_provenance.py
```

실패하면 **거기서 멈추고 고친 뒤 처음부터 다시** 돌리세요.

## 실패 진단

### `ruff check`

- `A005` (표준 라이브러리 모듈 이름 가림) — `calendar`·`time`·`types` 같은 이름입니다.
  규칙을 끄지 말고 이름을 바꾸세요(AGENTS.md §3).
- `RUF001~003` 은 한글 때문에 꺼져 있습니다. 다른 규칙을 통째로 끄지 마세요.

### `ty check`

- 테스트에서 **일부러** 잘못된 타입을 넘길 때 — `cast` 나 `object` 타입 변수로 의도를
  드러내세요. 런타임 검증 테스트를 지우지 마세요.

### `pytest`

- `test_ephemeris`·`test_lunar_calendar`·`test_solar_terms`·`test_crossvalidation` 실패 — 계산이
  독립 출처(문헌 예제·KASI·`lunar_python`)와 어긋났습니다. **기대값을 고치지 마세요.**
  `audit-accuracy` 스킬로 원인을 찾습니다.
- `test_no_control_flow_statements[...]` — 테스트에 `if`/`for`/`while` 문. parametrize
  하거나 컴프리헨션으로 위반 목록을 만들어 `== []`.
- `test_every_test_follows_given_when_then[...]` — `# when`/`# then` 주석 누락.
- `test_properties` 실패 — hypothesis 가 `Falsifying example` 로 줄인 최소 입력이 규칙과 어긋난 사례입니다. 고정 시드라
  같은 실행 범위면 같은 입력을 보지만, 로컬 모듈 상수를 뽑는 몫 때문에 파일만 돌리면 다른 입력이 나올 수 있습니다 —
  재현은 출력에 찍힌 인자로 하세요. 속성을 약하게 만들거나 입력 범위를 줄여 넘기지 말고, 그 입력을 예시 기반 테스트로
  고정한 뒤 원인을 찾으세요(AGENTS.md §6.2.1).
- `test_no_fromtimestamp_which_rejects_pre_1970_on_windows[...]` — `datetime.fromtimestamp` 사용. 윈도우 CI 에서만
  터지는 버그(1970년 이전 `OSError`)라 로컬에서 미리 막습니다. 기준 시각 + `timedelta`(테스트는 `tests/clock.from_unix`).
- 윈도우 CI 에서만 체크섬이 다르면 — 줄바꿈입니다. `.gitattributes`(`* text=auto eol=lf`)가 지워지지 않았는지 보세요.
- `Required test coverage of 90% not reached` — 게이트를 낮추지 말고 테스트를 쓰세요
  (`test-author`).
- `test_tables` 실패 — 생성물을 손으로 고쳤거나 생성기·엔진이 바뀌었습니다.
  `uv run python scripts/generate_tables.py` 로 다시 만들고, 바뀐 범위(절입·달 개수와 첫 사례)를
  보고하세요. 체크섬 기대값은 의도한 변경일 때만 함께 갱신합니다.
- `test_docs`·`test_readme` 실패 — 문서의 예제나 시그니처가 코드와 어긋났습니다.

### `check_provenance.py`

- 위치만 출력됩니다(토큰은 숨김). 그 줄을 우리 말로 다시 쓰세요. 커밋 메시지에서 걸렸다면
  아직 푸시 전일 때 사람에게 알리고 지시를 받으세요 — 이력 재작성은 사람이 결정합니다.
- "토큰을 모으지 못함" — 금지 토큰 출처(`.upstream/`)가 없거나 `PROVENANCE_DENYLIST` 가 비었습니다.
  **통과로 취급하지 마세요.**
- "검사 불능: git … 실패" — git 저장소가 아니거나 git 을 쓸 수 없습니다(종료 코드 2). 파일·이력 검사를 못 한 것이니
  **통과로 취급하지 마세요.**
- `--dist` 의 "wheel 없음"·"sdist 없음"·"열 수 없음"·"비어 있음" — `uv build` 로 wheel 과 sdist 를 둘 다 만든 뒤
  다시 돌립니다. 둘 중 하나라도 검사하지 못하면 실패입니다.

## 커버리지 자세히

```bash
uv run pytest --cov-report=html && open htmlcov/index.html
```

## 마지막

무엇을 돌렸고 결과가 무엇인지 사실대로 보고하세요. 대조 테스트가 실패했다면 불일치 개수와 첫 사례를 함께.
**통과하지 않았는데 통과했다고 하지 마세요.**
