"""테스트용 시각 헬퍼.

윈도우의 ``datetime.fromtimestamp`` 는 1970년 이전(음수) 유닉스 초를 받지 않으므로(``OSError``), 유닉스 초에서
``datetime`` 을 만들 때는 기준 시각에 ``timedelta`` 를 더한 뒤 시간대로 옮깁니다.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, tzinfo

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def from_unix(seconds: float, tz: tzinfo = UTC) -> datetime:
    """유닉스 초 → ``tz`` 의 시각. 1970년 이전도 모든 플랫폼에서 같게 동작합니다."""
    return (EPOCH + timedelta(seconds=seconds)).astimezone(tz)
