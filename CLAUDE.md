# CLAUDE.md

@AGENTS.md

위 파일이 이 저장소의 규범입니다 — 출처, 아키텍처, 데이터와 정확도, 테스트 규약이 전부 거기
있습니다. 아래는 Claude Code 에서만 의미 있는 내용입니다.

## 서브에이전트

본문은 대부분 같은 이름의 스킬을 읽고 따르게 되어 있습니다 — Codex 는 서브에이전트
없이 같은 스킬을 직접 씁니다. 규칙을 바꿀 땐 스킬을 고치세요.

- `accuracy-auditor` (읽기 전용) — 천문 계산·생성물·KASI 자료·날짜 경계의 정확도와
  기대값의 출처를 봅니다. **수치 코드나 생성물을 건드린 뒤 반드시.**
- `architecture-guard` (읽기 전용) — 계층 방향, 불변 모델, 생성물 손편집, 문서 드리프트(`docs-sync` 표).
- `provenance-guard` (읽기 전용) — 다른 구현의 언급·코드·문장 유입, LICENSE·NOTICE.
  **커밋·PR·릴리스 전에 반드시.**
- `test-author` (쓰기) — 규약에 맞는 행동 테스트. 커버리지가 떨어졌을 때.

감사 셋은 서로 독립이라 병렬로 띄워도 됩니다.

## 스킬

- `audit-accuracy` · `audit-architecture` · `audit-provenance` — 위 세 감사의 본문.
- `docs-sync` — 바꾼 것을 설명하는 문서를 같은 변경에서 맞춥니다. **작업을 끝내기 전에 매번.**
- `verify` — 게이트 다섯 개(format → lint → type → test → provenance).
- `commit` — 커밋·PR·브랜치 이름 규약.
- `release` — TestPyPI 리허설과 PyPI 릴리스.

## 훅

- **Stop 훅** (`.claude/settings.json` → `.claude/hooks/docs_sync.py`) — 코드·자료가 문서보다 늦게 바뀐 채로
  작업을 끝내려 하면 한 번 붙잡고 `docs-sync` 스킬을 따르라고 알립니다. 같은 상태에서는 다시 묻지 않습니다.
  붙잡히면 표를 걸어 문서를 고치거나, 고칠 것이 없던 문서를 보고에 적으세요.

## 도구 사용

- 셸에서 `python`/`pip` 대신 항상 `uv run`.
- `.upstream/` 은 출처 검사의 금지 토큰을 뽑는 데만 씁니다. 그 안의 코드·데이터를 읽어
  구현이나 테스트에 쓰지 마세요.
- 데이터 표는 `scripts/generate_tables.py` 로만 만듭니다. KASI 자료를 다시 받는
  `scripts/fetch_kasi.py`·`fetch_delta_t.py`·`fetch_kasi_almanac.py` 는 네트워크를 쓰므로 필요할 때만
  돌리세요. 특히 ΔT 스냅샷 갱신은 미래 절입을 바꾸므로 릴리스 단위로만 합니다.
- 커밋은 사용자가 요청할 때만 합니다.
