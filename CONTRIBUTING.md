# 기여 안내

pysaju 에 관심 가져 주셔서 고맙습니다. 버그 신고, 계산 오류 제보, 문서 보강, 새 기능 모두 환영합니다.

## 이슈부터

- **계산 결과가 다르면** "계산 결과가 다릅니다" 양식을 써 주세요. 호출한 코드(옵션 포함), pysaju 결과,
  기대한 값과 **그 출처**가 있으면 원인을 빨리 찾을 수 있습니다. 다른 만세력과 다를 때는 자시 관법
  (`day_boundary`)이나 진태양시 설정이 다른 경우가 많습니다.
- 큰 변경(새 계산, 공개 API 변경)은 PR 전에 이슈로 먼저 이야기해 주세요.

## 개발 환경

[uv](https://docs.astral.sh/uv/) 만 씁니다. `pip` 이나 맨몸 `python` 대신 `uv run` 을 쓰세요.

```bash
git clone https://github.com/devgyurak/pysaju && cd pysaju
uv sync --all-groups
```

PR 을 열기 전에 아래 다섯 개가 모두 통과해야 합니다. CI 도 같은 것을 돌립니다.

```bash
uv run ruff format
uv run ruff check --fix
uv run ty check
uv run pytest                               # 커버리지 90% 미만이면 실패
uv run python scripts/check_provenance.py   # 다른 구현의 이름이 섞였는지 검사
```

출처 검사는 금지 토큰 목록이 필요한데, 그 목록은 저장소에 없습니다(적는 순간 언급이 되기 때문입니다). 그래서
외부 기여자의 로컬에서는 "검사 불능" 으로 실패합니다 — 괜찮습니다. PR 템플릿의 그 칸은 비워 두세요.

- 저장소 안의 브랜치에서 연 PR 은 CI 가 시크릿의 목록으로 검사합니다.
- **포크에서 연 PR 에는 GitHub 가 시크릿을 넘기지 않아 CI 도 이 검사를 돌리지 못합니다.** CI 는 그 잡만 건너뛰고
  `ci-ok` 에 경고를 남기며, 메인테이너가 머지 전에 직접 돌립니다([아래](#포크에서-온-pr-을-머지하기-전에-메인테이너)).
- 처음 기여하시는 분의 PR 은 메인테이너가 워크플로 실행을 승인한 뒤에 CI 가 돕니다.

## 지켜 주세요

### 다른 구현을 가져오지 않습니다

pysaju 는 공개 1차 자료(한국천문연구원 음양력 자료, IERS·USNO 의 관측 ΔT, IANA tz database)와 공개 문헌의
천문 공식(Meeus, VSOP87, IERS Conventions 의 세차 보정, Espenak & Meeus 의 ΔT)만으로 만든 독립 구현입니다. 다른 사주·만세력 라이브러리의 **코드, 데이터
표, 테스트 기대값, 설명 문장**을 옮겨 오는 기여는 받을 수 없습니다. 그런 라이브러리의 이름이나 주소도
코드·문서·커밋 메시지에 적지 말아 주세요. 계산 규칙(오호둔, 육갑공망 같은 명리의 일반 규칙)은 분야의
상식이라 괜찮고, 근거가 된 문헌을 적어 주시면 더 좋습니다.

### 계산 값

- 사주는 절입 1분, 자정, 23시에서 결과가 뒤집힙니다. 계산 값이 바뀌는 PR 은 **바뀐 범위(개수와 첫
  사례)와 근거**를 PR 본문에 적어 주세요. 같은 생년월일시에 다른 사주가 나오는 변경은 사용자에게
  큰 변화라서, 계산 값을 바꾸는 수정과 구조 정리는 다른 PR 로 나눠 주세요.
- `src/pysaju/lunar/_table.py`·`astro/_terms_table.py`·`astro/_delta_t_table.py`·`solar_time/_kst_table.py` 는
  **생성물**입니다.
  손으로 고치지 말고 `uv run python scripts/fetch_kasi.py` 로 KASI 자료를 받은 뒤
  `uv run python scripts/generate_tables.py` 로 다시 만드세요. 생성기는 천문 계산이
  1912~2050년 한국천문연구원 음력과 한 달이라도 다르면 멈춥니다.
- 바꾼 것을 설명하는 문서(README·`docs/`·NOTICE 등)는 같은 PR 에서 고쳐 주세요. 무엇을 고칠지는
  [`.claude/skills/docs-sync/SKILL.md`](.claude/skills/docs-sync/SKILL.md) 의 표에 있습니다.
- `data/kasi/` 의 원자료는 `scripts/fetch_kasi.py`·`scripts/fetch_kasi_almanac.py` 로 받아 로컬에만 둡니다(커밋하지
  않습니다 — CI 에서는 KASI 대조가 건너뛰어지니, 생성물을 바꾸면 로컬에서 확인해 주세요), `data/delta_t/` 는
  `scripts/fetch_delta_t.py` 로만 받습니다.

### 코드

- 파이썬 3.11 이상 문법만, 런타임 의존성 0. 모든 모듈은 `from __future__ import annotations` 로 시작합니다.
- 결과 모델은 `@dataclass(frozen=True, slots=True)`, 컬렉션 필드는 `tuple` 입니다.
- 공개 함수에는 타입 힌트를 달고, 독스트링·에러 메시지는 한국어로 씁니다.
- 잘못된 타입은 `TypeError`, 범위 밖 값은 `pysaju.InvalidInputError` 입니다.
- 주석에는 "무엇" 보다 "왜" 를 적어 주세요.
- 유닉스 초에서 `datetime` 을 만들 때 `datetime.fromtimestamp` 를 쓰지 마세요 — 윈도우는 1970년 이전에서 `OSError`
  를 냅니다(`tests/test_style.py` 가 검사). 테스트에서는 `tests/clock.py` 의 `from_unix` 를 씁니다.

### 테스트

`tests/test_style.py` 가 아래 규칙을 자동으로 검사합니다.

- 테스트 함수 안에 `if`/`for`/`while` 를 쓰지 않습니다. 여러 케이스는 `@pytest.mark.parametrize`, 대량
  대조는 컴프리헨션으로 불일치 목록을 만들어 `== []` 로 비교합니다.
- `# given`(필요할 때) → `# when` → `# then` 주석을 순서대로 답니다. 실행과 검증이 한 덩어리면
  `# when & then`. 단계 주석 줄에는 그것만 쓰고 설명은 다음 줄에 씁니다.
- **기대값은 독립 출처에서** — 한국천문연구원 자료, 문헌의 풀이 예제, IANA, 명리 규칙, 손으로 따질 수
  있는 산술. 우리 구현을 돌려 얻은 값을 기대값으로 쓰면 아무것도 검증하지 못합니다.
- 무작위 입력 전체에서 성립해야 하는 규칙은 `tests/test_properties.py` 에 `hypothesis` 속성 테스트로 둡니다.
  `@given`·`@settings` 는 함수 밖에, 설정은 그 파일의 `PROPERTY`(고정 시드)를 씁니다.
- 테스트 이름은 행동을 말하게 지어 주세요(`test_year_pillar_switches_at_the_lichun_minute`).

## 브랜치 · 커밋 · PR

- `develop` 에서 브랜치를 따서 `develop` 으로 PR 을 보냅니다. `main` 은 릴리스 전용입니다.
- 브랜치 이름: `<접두사 소문자>/<요약-kebab>` (예: `fix/late-zi-hour-stem`)
- 커밋·PR 제목: `<PREFIX>: <요약>`

  | 접두사 | 쓰는 때 |
  | --- | --- |
  | `ADD:` | 새 기능·테스트·데이터·워크플로 |
  | `FIX:` | 의도와 다르게 동작하던 것을 바로잡음 |
  | `REF:` | 구조만 바꿈 — 계산 값은 그대로 |
  | `DEL:` | 제거 |
  | `DOCS:` | 문서만 |
  | `UPT:` | 의존성 버전만 |

- PR 템플릿의 체크리스트를 채워 주세요. 메인테이너 리뷰 뒤 머지합니다.

### 포크에서 온 PR 을 머지하기 전에 (메인테이너)

CI 가 출처 검사를 건너뛴 PR 입니다(`ci-ok` 의 경고로 알 수 있습니다). 머지 전에 직접 돌립니다.

```bash
gh pr checkout <번호>
uv run python scripts/check_provenance.py   # 파일과 그 브랜치의 커밋 메시지
```

PR 제목과 본문은 스크립트가 보지 않으니 눈으로 확인합니다. 머지 뒤에는 `develop` 의 CI 가 시크릿을 갖고 저장소와
이력을 다시 검사하지만, 거기서 걸리면 이미 이력에 들어간 뒤입니다 — 머지 전 확인을 건너뛰지 마세요.

## 라이선스

pysaju 는 [Apache License 2.0](LICENSE) 입니다. PR 을 보내시면 그 기여도 같은 라이선스로 배포되는 데
동의하는 것으로 봅니다(라이선스 제5조). 다른 곳에서 가져온 코드·데이터가 섞여 있다면 PR 본문에 출처와
라이선스를 꼭 밝혀 주세요.
