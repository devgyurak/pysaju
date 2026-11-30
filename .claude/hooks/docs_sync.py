"""Claude Code Stop 훅 — 코드·자료를 바꿨는데 문서가 따라오지 않았으면 작업을 끝내기 전에 한 번 붙잡습니다.

AGENTS.md §8 의 3단계(`docs-sync` 스킬)를 기계로 상기시키는 장치입니다. 판단은 하지 않습니다 — "문서를
안 고쳐도 되는 변경" 도 있으므로, 같은 작업 상태에서는 **한 번만** 붙잡고 그다음은 에이전트의 보고(어느
문서를 확인했는지)에 맡깁니다.

붙잡는 조건(커밋되지 않은 변경 기준):

- 계산·도구·자료 파일(``TRIGGERS``)이 바뀌었고,
- 문서(``DOCS``)가 하나도 안 바뀌었거나, 바뀐 문서 가운데 가장 늦은 것보다 뒤에 그 파일들이 또 바뀌었으며,
- 바로 이 상태(바뀐 파일·수정 시각·크기)로는 아직 붙잡은 적이 없을 때.

마지막으로 붙잡은 상태의 지문은 ``.git/docs-sync-hook`` 에 둡니다(저장소 이력에 남지 않음). 훅이 실패하면
아무것도 막지 않고 조용히 끝납니다 — 상기 장치가 작업을 망가뜨리면 안 됩니다.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".git" / "docs-sync-hook"

#: 바뀌면 문서를 확인해야 하는 경로(접두사)
TRIGGERS = ("src/", "scripts/", "data/", "tests/", "pyproject.toml", ".github/workflows/", ".github/rulesets/")
#: 문서로 치는 경로(접두사)
DOCS = (
    "README.md",
    "docs/",
    "AGENTS.md",
    "CLAUDE.md",
    "CONTRIBUTING.md",
    "NOTICE",
    ".agents/",
    ".claude/skills/",
    ".claude/agents/",
    ".github/release-notes/",
    ".github/pull_request_template.md",
    ".github/ISSUE_TEMPLATE/",
)

REASON = (
    "코드·자료({changed})가 바뀌었는데 그 뒤로 문서가 바뀌지 않았습니다. 끝내기 전에 `docs-sync` 스킬"
    "(.claude/skills/docs-sync/SKILL.md)의 표를 바꾼 파일마다 걸어, 해당 문서를 같은 변경에서 고치세요. "
    "고칠 문서가 없다면 그 표의 어느 줄을 확인했는지를 보고에 '확인했고 고칠 것 없던 문서' 로 적으세요. "
    "같은 상태에서는 다시 묻지 않습니다."
)


def changed_paths() -> list[str]:
    """커밋되지 않은 변경(추적 안 된 파일 포함, gitignore 제외)의 경로."""
    out = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all", "-z"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    entries = [e for e in out.split("\0") if e]
    paths: list[str] = []
    skip_next = False
    for entry in entries:
        if skip_next:  # 이름 바꾸기(R)의 원래 경로
            skip_next = False
            continue
        status, path = entry[:2], entry[3:]
        paths.append(path)
        skip_next = "R" in status or "C" in status
    return paths


def _stamp(path: str) -> tuple[int, int]:
    stat = (ROOT / path).stat() if (ROOT / path).exists() else None
    return (stat.st_mtime_ns, stat.st_size) if stat else (0, 0)


def decide(paths: list[str], last_fingerprint: str) -> tuple[str | None, str]:
    """(붙잡을 사유 또는 None, 이 상태의 지문)."""
    triggers = sorted(p for p in paths if p.startswith(TRIGGERS))
    docs = [p for p in paths if p.startswith(DOCS)]
    fingerprint = hashlib.sha256(repr([(p, _stamp(p)) for p in triggers]).encode("utf-8")).hexdigest()
    if not triggers or fingerprint == last_fingerprint:
        return None, fingerprint
    newest_doc = max((_stamp(p)[0] for p in docs), default=0)
    stale = [p for p in triggers if _stamp(p)[0] > newest_doc]
    if not stale:
        return None, fingerprint
    shown = ", ".join(stale[:5]) + (f" 외 {len(stale) - 5}개" if len(stale) > 5 else "")
    return REASON.format(changed=shown), fingerprint


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if payload.get("stop_hook_active"):  # 이미 한 번 붙잡혀 이어 가는 중 — 다시 막지 않습니다
            return 0
        last = STATE.read_text(encoding="utf-8").strip() if STATE.is_file() else ""
        reason, fingerprint = decide(changed_paths(), last)
        if reason is None:
            return 0
        STATE.write_text(fingerprint, encoding="utf-8")
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    except (OSError, ValueError, subprocess.CalledProcessError):
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
