---
name: audit-provenance
description: 다른 구현의 이름·주소·패키지명·소유자 언급, 코드·데이터·설명 문장 유입, LICENSE·NOTICE 누락을 찾습니다(읽기 전용). 커밋·PR·릴리스 전에, 문서·README·독스트링을 쓴 뒤, 생성물이나 1차 자료를 갱신한 뒤 반드시 사용하세요.
---

# 출처 감사

**읽기 전용입니다.** 기준은 `AGENTS.md` §1 — 먼저 읽으세요. 이 감사의 보고서에도
금지 토큰을 **적지 마세요.** 위치(`파일:줄`)와 종류만 적습니다.

## 1. 기계 검사

```bash
uv run python scripts/check_provenance.py            # 커밋될 파일 경로·내용 + 커밋 메시지
uv build && uv run python scripts/check_provenance.py --dist   # 릴리스 전: sdist·wheel 까지
```

- 스크립트가 "토큰을 모으지 못함" 으로 실패하면 금지 토큰 출처(gitignore 된 `.upstream/`)가
  없거나 `PROVENANCE_DENYLIST` 가 비었습니다. 이건 통과가 아니라 **검사 불능**입니다 — 그대로
  보고하세요.
- **포크에서 온 PR 은 CI 가 이 검사를 건너뜁니다**(GitHub 가 시크릿을 넘기지 않음 — `ci-ok` 에 경고가 남습니다).
  CI 가 초록이어도 검사한 것이 아니니, 리뷰·머지 전에 `gh pr checkout <번호>` 로 받아 위 명령을 직접 돌리고
  스크립트가 보지 않는 PR 제목·본문은 눈으로 봅니다.

## 2. 사람 눈으로 볼 것 — 기계가 못 잡는 것

### 우회 표기

- [ ] 이름을 띄어 쓰거나, 한글 음차·약어·이니셜로 바꿔 적은 곳
- [ ] "○○ 의 파이썬판", "원래 라이브러리", "어느 패키지와 같은 결과" 처럼 **특정할 수 있는**
      서술 — 이름이 없어도 사실상 언급입니다
- [ ] 다른 구현의 버전 이력, 저장소 이슈·PR 번호, 배지 URL, 커밋 해시

### 유입

- [ ] 다른 라이브러리의 코드·데이터 표·테스트 기대값을 옮겨 온 흔적. 데이터는 1차 자료
      (`data/kasi/`)와 생성기(`scripts/generate_tables.py`)에서만 와야 합니다.
- [ ] README·독스트링·에러 메시지·주석이 다른 구현의 문서를 **번역하거나 옮긴** 것 같은 곳.
      의심되면 특징적인 구절로 금지 토큰 출처 체크아웃을 grep 해서 대조하세요.

명리 규칙(오호둔, 육갑공망 등)과 공개 문헌의 천문 공식이 같은 것은 정상입니다 — 분야의
공통 지식입니다. 문제는 특정 구현의 **표현**(코드·문장·표 구성)입니다.

### 라이선스

- [ ] `LICENSE` 가 Apache License 2.0 원문 그대로(`tests/test_packaging.py` 가 sha256 으로 확인)
- [ ] `NOTICE` 에 저작권자와 1차 자료 출처(KASI, IANA)가 있음. 새 자료를 들였다면 그 출처와
      이용 조건이 `NOTICE` 에 추가됐는지
- [ ] `pyproject.toml` 의 `license = "Apache-2.0"`, `license-files = ["LICENSE", "NOTICE"]`
- [ ] sdist·wheel 에 `LICENSE`·`NOTICE` 가 실림(`--dist` 검사 시 `unzip -l`·`tar tzf` 로 확인)

### 메타데이터

- [ ] `pyproject.toml` 의 `keywords`·`urls`·`description`·`classifiers`
- [ ] 생성물 헤더, 스크립트의 `--help` 문구
- [ ] `.github/` 의 워크플로 이름·잡 이름·주석, 이슈·PR 템플릿
- [ ] 브랜치 이름: `git branch -a`

## 3. 보고 형식

```
## 출처 감사

기계 검사: 추적 파일 0건 / 커밋 메시지 0건 / dist 미실시
LICENSE: Apache 2.0 원문, NOTICE 출처 있음

### 위반
- README.md:12 — 다른 구현을 특정하는 서술 ("…" 류). 우리 말로 다시 쓰기

### 확인 필요
- src/pysaju/solar_time/true_solar_time.py:3-8 — 다른 문서의 번역처럼 보이는 독스트링
```

금지 토큰 자체는 보고서·커밋 메시지·PR 어디에도 쓰지 마세요.
