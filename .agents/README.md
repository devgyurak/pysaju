# 에이전트 설정 지도

이 저장소는 **Codex** 와 **Claude Code** 두 코딩 에이전트를 지원합니다. 규범은 루트의
`AGENTS.md` 하나이고, 각 도구는 자기 진입점에서 거기로 수렴합니다. 규칙을 바꿀 때는
`AGENTS.md` 를 고치세요 — 아래 파일들은 도구별 배선일 뿐입니다.

| 도구 | 읽는 것 | 비고 |
| --- | --- | --- |
| **Codex** | `AGENTS.md` + `.agents/skills/` | 서브에이전트 없이 감사 스킬(`audit-*`)을 직접 실행합니다 |
| **Claude Code** | `CLAUDE.md` → `@AGENTS.md` + `.claude/skills/` + `.claude/agents/` | 감사는 서브에이전트에 위임해 병렬로 |

## 파일 배치

```
AGENTS.md                       ← 규범 (Codex 가 직접 읽음)
CLAUDE.md                       ← @AGENTS.md 임포트 + Claude 전용 안내(서브에이전트·위임·훅)

.claude/
├── settings.json               ← Claude Code 훅 설정 (Stop → hooks/docs_sync.py)
├── hooks/docs_sync.py          ← 코드가 문서보다 늦게 바뀌었으면 끝내기 전에 한 번 붙잡음
├── agents/                     ← Claude Code 서브에이전트 (얇은 래퍼 — 본문은 스킬)
│   ├── accuracy-auditor.md     → audit-accuracy 스킬
│   ├── architecture-guard.md   → audit-architecture 스킬
│   ├── provenance-guard.md     → audit-provenance 스킬
│   └── test-author.md          → AGENTS.md §6
└── skills/                     ← 스킬 원본 (두 도구 공용, SKILL.md 표준)
    ├── audit-accuracy/         천문 계산·데이터 정확도 감사
    ├── audit-architecture/     계층·모델 감사
    ├── audit-provenance/       출처 비공개·라이선스 감사
    ├── docs-sync/              바꾼 것 → 고칠 문서 표 (작업 끝마다)
    ├── verify/                 게이트 다섯 개
    ├── commit/                 커밋·PR·브랜치 규약
    └── release/                TestPyPI 리허설 · PyPI 릴리스

.agents/
├── README.md                   ← 이 파일
└── skills → ../.claude/skills  ← 심볼릭 링크 (Codex 가 .agents/skills 를 읽음)

docs/                           ← 사용자 문서 (tests/test_docs.py 가 예제·시그니처를 코드와 대조)
├── README.md                   ← 문서 지도
├── four-pillars.md             ← 사주 계산 안내
├── true-solar-time.md          ← 진태양시 안내
├── calendar.md                 ← 양력·음력과 24절기 안내
├── accuracy.md                 ← 정확도와 데이터 출처
├── reference.md                ← API 레퍼런스
└── site.md                     ← 프로젝트 사이트(유지보수용 — 사이트에는 실리지 않음)

site/                           ← 랜딩·문서 사이트 (Astro Starlight). 페이지는 빌드 때 README.md·docs/·assets/ 에서 만듦
```

## 왜 감사 본문을 스킬에 두나

Codex 와 Claude Code 가 같은 감사를 해야 하는데, 서브에이전트 정의 형식은 도구마다
다릅니다. 그래서 **절차의 본체는 스킬 한 곳**에 두고, Claude Code 의 서브에이전트는
"이 스킬을 읽고 따르라" 는 얇은 래퍼로만 둡니다. 감사 기준을 바꿀 때 한 파일만 고치면
두 도구가 같이 따라옵니다.

## 유지보수

- **규칙은 `AGENTS.md`.** 두 도구가 전부 따라옵니다.
- **절차는 `.claude/skills/` 한 곳만** 고칩니다 — Codex 는 심볼릭 링크로 같은 파일을
  봅니다. 심볼릭 링크를 지원하지 않는 체크아웃(일부 Windows)에서는 Codex 쪽 스킬 탐색만
  비고 `AGENTS.md` 는 그대로 동작합니다.
- **서브에이전트 본문에 규칙을 쓰지 마세요.** 래퍼에는 도구 권한·모델·"어느 스킬을
  따를지" 만 둡니다. 규칙을 거기 쓰면 Codex 가 모릅니다.
- **판단 기준** — 항상 알아야 하는 것(출처 비공개, 수치 의미론, 계층)은 `AGENTS.md`,
  특정 작업을 할 때만 필요한 절차는 스킬. `AGENTS.md` 는 매 세션 컨텍스트에 통째로
  올라가지만 스킬은 필요할 때만 열립니다.
- 에이전트 설정 변경의 커밋 접두사는 `DOCS:` 입니다.
- KASI 전수 대조·생성물 체크섬·교차검증 테스트는 계산 값의 회귀 테스트입니다 — 지우거나 약하게 만들지 않습니다.
