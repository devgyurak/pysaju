---
name: docs-sync
description: pysaju 에서 코드·자료·설정을 바꾼 뒤, 그것을 설명하는 문서를 같은 변경 안에서 전부 맞춥니다. 작업을 끝내기 전(게이트 직전), 커밋·PR·릴리스 직전, 또는 "문서 맞춰줘"·"문서 따라왔는지 봐줘" 라고 할 때 사용하세요. "바꾼 것 → 고칠 문서" 표, 숫자 재측정 규칙, 보고 형식을 담고 있습니다.
---

# 문서 동기화

**문서가 다시 사실이 될 때까지 작업은 끝난 게 아닙니다.** 바꾼 것을 설명하는 문서는 **같은 변경(같은
커밋·PR)** 에서 고칩니다. "문서는 나중에", TODO 로 미루기는 없습니다.

## 1. 바꾼 파일을 모읍니다

```bash
git status --short && git diff --stat            # 커밋 전 작업
git diff --name-only develop...HEAD              # 브랜치 전체(PR 직전)
```

생성물이 바뀌었다면 그 원인(생성기·엔진·1차 자료)도 "바꾼 것" 으로 셉니다.

## 2. 표를 따라 대상 문서를 모읍니다

바꾼 파일마다 해당하는 줄을 **전부** 봅니다. 한 파일이 여러 줄에 걸릴 수 있습니다.

| 바꾼 것 | 함께 고칠 문서 |
| --- | --- |
| **공개 API** — `__init__.py` 의 `__all__`, 공개 함수 시그니처, 모델 필드·프로퍼티, 예외 | `docs/reference.md`, `README.md` 기능 표·예제, 해당 안내 문서(`docs/four-pillars.md`·`calendar.md`·`true-solar-time.md`), 다음 릴리스 노트 |
| **옵션·상수** — `options.py`, `constants.py` | `docs/reference.md`, 그 옵션을 설명하는 안내 문서의 표(예: `day_boundary` → `four-pillars.md`), `README.md` 예제 |
| **계산 값** — `astro/`·`lunar/`·`solar_time/`·`pillars.py`·`features/`, 생성기, 생성물 | `docs/accuracy.md` 의 수치(재측정 — §3), `docs/calendar.md` 의 2025년 절기 표, 예제의 출력 주석(README·`docs/`·사이트 랜딩 `site/src/content/docs/index.mdx`), 사이트 첫 화면의 명식 카드(`site/src/components/Hero.astro`), 생성물 머리말(생성기 문구), `AGENTS.md` §4 의 숫자(반올림 여유·불확실한 달), `audit-accuracy` 스킬의 "지금 ○ ms", 허용치 근거를 적은 테스트 주석의 실측값, 다음 릴리스 노트의 "계산 값 변화" |
| **천문 공식·상수·시간 척도** | 해당 독스트링의 출처(장·식·절), `docs/accuracy.md` 요소 표, `AGENTS.md` 머리말의 근거 목록과 §1 의 "적어도 되는 이름", `CONTRIBUTING.md` 의 근거 목록, 새 자료라면 `NOTICE` |
| **생성물 추가·삭제·이름 변경** | `AGENTS.md` §3 계층도·§4.1 표, `CONTRIBUTING.md` 생성물 목록, `commit`·`audit-accuracy`·`audit-architecture` 스킬의 생성물 목록, `tests/test_tables.py` 의 `GENERATED`, `.agents/README.md`(구조가 바뀌면) |
| **1차 자료·스냅샷** — `data/`, `scripts/fetch_*.py` | `NOTICE`, `AGENTS.md` §2 명령·§4.1, `CLAUDE.md` 도구 사용, `CONTRIBUTING.md`, `docs/accuracy.md` 출처, `.gitignore` 주석(커밋 여부), 다음 릴리스 노트(ΔT 스냅샷 날짜·불확실한 달) |
| **테스트의 기대값 출처·허용치** | `AGENTS.md` §6.4 표, `docs/accuracy.md` "다른 구현과 맞대어 보기" |
| **명령·스크립트·인자** | `AGENTS.md` §2, `CLAUDE.md`, `CONTRIBUTING.md`, `README.md` 개발 절, `verify` 스킬, 그 명령을 인용한 다른 스킬·스크립트 독스트링 |
| **파이썬 버전·의존성** | `pyproject.toml`(`requires-python`·classifier·dependency-groups), `_compat.MIN_PYTHON`, CI 매트릭스, `README.md` 설치, `AGENTS.md` §5 |
| **워크플로·브랜치·룰셋** — `.github/` | `AGENTS.md` §7, `commit`·`release` 스킬, `CONTRIBUTING.md` |
| **스킬·서브에이전트 추가·이름 변경** | `CLAUDE.md` 목록, `.agents/README.md` 지도, 그 스킬을 부르는 다른 스킬 |
| **`docs/` 문서 추가·이름 변경·앵커 변경** | `docs/README.md` 문서 지도, `README.md` 문서 표, 그 앵커로 링크한 문서, `.agents/README.md`, 사이트에 싣는 문서라면 `site/scripts/sync-docs.mjs` 의 `PAGES`·`site/astro.config.mjs` 의 `sidebar`·`docs/site.md` 의 경로 표 (`cd site && npm run build` 가 링크·앵커를 검사) |
| **사이트** — `site/`, `.github/workflows/site.yml` | `docs/site.md`, `AGENTS.md` §7. 예제 사주 값이 바뀌면 `site/src/components/Hero.astro` 의 명식 카드와 `site/src/content/docs/index.mdx` 의 출력 주석 |
| **라이선스·저작권·데이터 출처** | `LICENSE`·`NOTICE`, `pyproject.toml` `license-files`, `README.md` 라이선스 절 |
| **훅** — `.claude/hooks/`, `.claude/settings.json` | `CLAUDE.md` 훅 절, `.agents/README.md` 지도, 이 스킬의 §6, 훅의 `TRIGGERS`·`DOCS` 목록이 이 표와 맞는지 |
| **규범 자체** — `AGENTS.md` 의 규칙 | 그 규칙을 풀어 쓴 스킬·서브에이전트 래퍼·`CONTRIBUTING.md`·PR 템플릿, 그리고 **이 표** |

표에 없는 것을 바꿨는데 어디선가 설명하고 있을 것 같다면 §2.1 로 찾고, 찾은 자리를 이 표에 한 줄 더합니다.

### 2.1 표 밖의 언급 찾기

바꾼 **식별자·명령·경로·숫자** 로 찾습니다. 옛 값으로도 찾으세요 — 낡은 문장은 옛 값을 들고 있습니다.

```bash
grep -rn -e "<옛 값>" -e "<새 값>" \
  README.md CONTRIBUTING.md AGENTS.md CLAUDE.md NOTICE pyproject.toml \
  docs .agents .claude .github scripts src tests
```

## 3. 숫자는 옮겨 적지 말고 다시 잽니다

문서의 숫자(일치 개수, 최대 차이, 반올림 여유, 합삭 여유, 테스트 수)는 **바꾼 뒤의 코드로 다시 잰 값**만
씁니다. 앞 문서·보고에서 베끼지 마세요. 잰 방법이 문서에 드러나지 않으면 그 숫자 옆이나 테스트 주석에
남깁니다. 재지 못한 숫자는 고치지 말고 보고에 "재측정 못 함" 으로 적습니다.

## 4. 같이 지킬 것

- **§1(출처)은 문서에도 적용됩니다.** 다른 구현의 이름·주소·문장을 넣지 마세요.
- 사용자 문서(`README.md`·`docs/`)는 사용자 말로, 규범·스킬은 에이전트가 따를 수 있는 말로 씁니다. 같은
  사실을 둘 다 고쳐야 할 때가 많습니다.
- `tests/test_docs.py` 가 README·`docs/` 의 예제 실행, `docs/reference.md` 시그니처, 2025년 절기 표를
  코드와 대조합니다. 이 테스트가 통과해도 **산문은 검사하지 않습니다** — 표를 따라 직접 읽으세요.
- 고친 뒤 게이트를 다시 돌립니다(`verify` 스킬).

## 5. 보고 형식

```
## 문서 동기화
바꾼 것: <파일·변경 요약>

### 고친 문서
- docs/accuracy.md — 1900~2015년 최대 차이 35초 → 31초(재측정)

### 확인했고 고칠 것 없던 문서
- README.md — 해당 서술 없음

### 못 고친 것
- <문서> — <이유, 예: 재측정에 KASI 자료 필요>
```

"고칠 것 없던 문서" 를 빼먹지 마세요 — 표의 어느 줄을 봤는지가 남아야 리뷰어가 빠진 곳을 압니다.

## 6. Claude Code 의 Stop 훅

Claude Code 에서는 `.claude/hooks/docs_sync.py` 가 작업을 끝낼 때마다 돌아, 커밋되지 않은 변경 중 코드·자료
(`src/`·`scripts/`·`data/`·`tests/`·`pyproject.toml`·워크플로·룰셋)가 마지막으로 바뀐 문서보다 늦게 바뀌었으면
한 번 붙잡고 이 스킬을 따르라고 알립니다. 같은 상태에서는 다시 붙잡지 않으니, 고칠 문서가 없었다면 §5 의
"확인했고 고칠 것 없던 문서" 로 답하면 됩니다. 훅은 상기 장치일 뿐 — 훅이 조용하다고 문서가 맞는 것은
아닙니다(예: 문서 하나만 고치고 다른 문서를 빠뜨려도 훅은 통과합니다). Codex 에는 이 훅이 없으므로
`AGENTS.md` §8 의 규칙을 그대로 따릅니다.
