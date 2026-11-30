"""pysaju 의 예외."""

from __future__ import annotations


class PysajuError(Exception):
    """pysaju 가 내는 모든 예외의 기반 클래스."""


class InvalidInputError(PysajuError, ValueError):
    """입력 값이 지원 범위를 벗어났거나 존재하지 않는 날짜·간지일 때.

    ``ValueError`` 의 하위형이라 ``except ValueError`` 로도 잡힙니다. 타입 자체가 틀린 입력
    (정수 자리에 문자열 등)은 이 예외가 아니라 ``TypeError`` 입니다.
    """
