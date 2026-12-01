<!-- 제목: `<PREFIX>: <요약>` — ADD · FIX · REF · DEL · DOCS · UPT (CONTRIBUTING.md).
     작업 PR 은 develop 으로, 릴리스 PR(develop → main)만 main 으로 보냅니다.
     다른 라이브러리의 이름·주소는 제목·본문에도 적지 않습니다. -->

## 무엇을

Closes #

## 왜·어떻게

<!-- 계산 규칙을 바꿨다면 근거(문헌·공식 자료)를 적어 주세요. -->

## 계산 값이 바뀌나요?

- [ ] 아니요 — 같은 입력에 같은 사주·음력·절기가 나옵니다
- [ ] 예 — 아래에 바뀐 범위(개수·첫 사례)와 근거를 적었습니다

<!-- 예: 1800~2300년 절입 12,024개 중 3개가 1분 이동(첫 사례 1856년 입추), 원인 … -->

## 검증

- [ ] `uv run ruff format` · `uv run ruff check` · `uv run ty check`
- [ ] `uv run pytest` (커버리지 ≥ 90%)
- [ ] `uv run python scripts/check_provenance.py` (금지 토큰 목록이 없어 돌릴 수 없으면 비워 두세요 — 포크에서 온 PR 은 메인테이너가 머지 전에 돌립니다)
- [ ] 바꾼 것을 설명하는 문서를 이 PR 에서 함께 고쳤습니다(`docs-sync` 스킬의 표 — README·`docs/`·AGENTS.md·NOTICE·릴리스 노트, 숫자는 다시 잰 값)
- [ ] 데이터 표를 건드렸다면 `uv run python scripts/generate_tables.py` 로 다시 만들었고 손으로 고치지 않았습니다
- [ ] 새 테스트의 기대값은 독립 출처(KASI·문헌·IANA·규칙)에서 왔습니다 — 구현을 돌려 얻은 값이 아닙니다
