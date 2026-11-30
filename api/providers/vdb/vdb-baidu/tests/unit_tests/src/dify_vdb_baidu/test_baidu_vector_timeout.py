from types import SimpleNamespace
from unittest.mock import patch

import pytest
from dify_vdb_baidu.baidu_vector import BaiduVector


class ForwardJumpClock:
    """Wall clock jumping an hour forward after the first read; monotonic advancing one second per read."""

    def __init__(self) -> None:
        self._wall = 1_000.0
        self._monotonic = 0.0
        self._reads = 0

    def time(self) -> float:
        self._reads += 1
        if self._reads > 1:
            self._wall += 3_600.0
        return self._wall

    def monotonic(self) -> float:
        self._monotonic += 1.0
        return self._monotonic

    def sleep(self, seconds: float) -> None:
        pass


def test_index_wait_uses_the_configured_timeout_not_the_wall_clock() -> None:
    """A clock correction must not end the index wait early.

    The loop compares against a deadline, so it has to read a clock that cannot be
    stepped: with `time.time()` an NTP correction that moves the wall clock forward
    makes every wait fail on its first poll with a `TimeoutError`, even though the
    index is still building.
    """
    polls: list[str] = []

    def describe_index(index: str) -> SimpleNamespace:
        polls.append(index)
        return SimpleNamespace(state="CREATING")

    vector = SimpleNamespace(vector_index="dify_index")
    table = SimpleNamespace(describe_index=describe_index)

    with patch("dify_vdb_baidu.baidu_vector.time", ForwardJumpClock()):
        with pytest.raises(TimeoutError):
            BaiduVector._wait_for_index_ready(vector, table, timeout=3)  # type: ignore[arg-type]

    assert len(polls) > 1, "the wait ended on its first poll, so it followed the wall clock"
