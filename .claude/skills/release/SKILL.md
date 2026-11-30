---
name: release
description: pysaju 를 PyPI 에 배포합니다 — TestPyPI 리허설, 릴리스 PR, 태그, Trusted Publishing. "릴리스해줘"·"PyPI 에 올려줘"·"버전 올려줘" 라고 할 때 사용하세요. 되돌릴 수 없는 단계마다 사람의 확인을 받습니다.
---

# 릴리스

PyPI 업로드는 **되돌릴 수 없습니다.** 파일을 지워도 같은 버전 번호는 다시 쓸 수 없고,
한 번 공개된 sdist 는 미러에 남습니다 — 출처가 새어 나간 산출물을 올리면 회수할 방법이
없습니다. 그래서 아래 순서를 건너뛰지 않고, ⛔ 표시마다 사람의 명시적 승인을 받습니다.

## 1. 사전 점검

```bash
git switch develop && git pull --ff-only
uv run ruff format --check && uv run ruff check && uv run ty check && uv run pytest
uv build
uv run python scripts/check_provenance.py --dist       # sdist·wheel 내용·메타데이터까지
unzip -l dist/*.whl | grep -E "LICENSE|NOTICE|py.typed"   # 셋 다 실렸는지
tar tzf dist/*.tar.gz | grep -vE "^[^/]+/(src|tests|LICENSE|NOTICE|README.md|pyproject.toml|PKG-INFO|\.gitignore)"   # 예상 밖 파일
```

- sdist 에 `.upstream/`·`.claude/`·`.agents/`·`data/` 가 실리면 안 됩니다.
  `pyproject.toml` 의 `[tool.hatch.build.targets.sdist] include` 를 확인하세요.
- `audit-provenance` 스킬(또는 `provenance-guard`)을 한 번 더 — README 는 PyPI 첫 화면입니다.

## 2. TestPyPI 리허설

```bash
gh workflow run release.yml --ref develop -f target=testpypi
gh run watch
```

그다음 **깨끗한 환경**에서 설치해 README 예제를 그대로 돌립니다:

```bash
uvx --index-url https://test.pypi.org/simple/ --from pysaju python -c "import pysaju; print(pysaju.__version__)"
```

README 의 코드 블록을 하나씩 실행해 출력이 문서와 같은지 확인하세요. 다르면 멈춥니다.

## 3. 릴리스 PR ⛔

`develop` → `main` PR 을 엽니다. 제목은 `릴리스 v<버전>`. 본문에 지난 태그 이후 변경
요약(커밋 접두사별), 게이트 결과, TestPyPI 리허설 결과. **머지는 merge 커밋으로** —
develop 이력이 main 에 닿아야 hatch-vcs 가 태그를 제대로 읽습니다.

사람이 머지합니다.

## 4. 태그 ⛔

버전 규칙: 첫 공개는 `v0.1.0`. 공개 API 가 바뀌면 minor, 계산 값이 바뀌는 수정(생성물 갱신,
천문 엔진·계산 규칙 변경)도 **minor** 입니다 — 같은 생년월일시에 다른 사주가 나오는 건
사용자에게 breaking 입니다.

```bash
git switch main && git pull --ff-only
git tag -a v0.1.0 -m "v0.1.0"      # 태그 메시지에도 AGENTS.md §1
git push origin v0.1.0
```

`release.yml` 이: 태그가 main 이력인지 → 태그와 패키지 버전 일치 → 전 버전 게이트 →
출처 검사(`--dist`) → `pypi` environment 승인 대기 → Trusted Publishing 업로드 →
GitHub 릴리스 노트.

태그 전에 `develop...main` 의 바뀐 파일 전체로 `docs-sync` 스킬을 한 번 더 걸어, 릴리스에 들어가는
문서가 전부 사실인지 확인합니다. 릴리스 노트는 태그를 밀기 전에 `.github/release-notes/<태그>.md` 로 써서 릴리스 PR 에 담습니다(파일이 없으면
`release.yml` 이 GitHub 자동 노트를 씁니다). 릴리스 노트에는 계산 값 변화를 적습니다 — 바뀐 절입·음력 달의 개수와 첫 사례, 그리고 **음력 표
머리말의 불확실한 달(지금 2051년 9·10월, 2074년 윤6·7월, 2096년 11·12월)이 바뀌었는지**를 매번
적습니다. 특히 ΔT 스냅샷을 갱신한 릴리스에서는 2096년 12월 초하루(2097-01-13/14)를 확인하세요.

## 5. 승인 ⛔

`pypi` environment 의 승인은 사람이 GitHub 에서 누릅니다. 에이전트는 누르지 않습니다.

## 6. 확인과 역머지

```bash
uvx --from pysaju==0.1.0 python -c "import pysaju; print(pysaju.__version__)"
git switch develop && git merge --no-ff main -m "main 의 v0.1.0 태그를 develop 으로" && git push
```

## 문제가 생기면

- 업로드 전 실패 → 원인을 고치고 **새 패치 버전 태그**로. 태그를 지우고 다시 밀지 마세요.
- 업로드 후 문제 발견 → PyPI 에서 **yank**(삭제 아님)하고 패치 버전 릴리스. yank 는 사람이.
- 출처가 새어 나간 버전이 올라갔다면 → 즉시 사람에게 알리세요. 판단은 사람이 합니다.
