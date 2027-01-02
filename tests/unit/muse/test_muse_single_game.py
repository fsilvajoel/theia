"""Contratos do Muse no jogo único: campos antigos nulos, dias ativos no lugar."""

from uuid import uuid4

from tehia.apps.api.muse.contracts import (
    RECORD_COMPLETION,
    SHOW_PROGRESS,
    CompletionOutput,
    ProgressOutput,
    TaskOutput,
    tool_description,
)


def test_new_fields_are_absent_when_the_flag_is_off() -> None:
    progress = ProgressOutput(
        message="m",
        points_today=1,
        daily_goal=3,
        completed_today=1,
        current_streak=1,
        longest_streak=2,
    )
    completion = CompletionOutput(message="m", completed=False)

    assert "active_days" not in progress.model_dump(mode="json")
    assert completion.model_dump(mode="json") == {
        "message": "m",
        "completed": False,
        "points_today": None,
        "daily_goal": None,
    }


def test_single_game_sends_nulls_and_active_days() -> None:
    progress = ProgressOutput(
        message="m",
        points_today=None,
        daily_goal=None,
        completed_today=1,
        current_streak=2,
        longest_streak=None,
        active_days=4,
    )
    task = TaskOutput(task_id=uuid4(), text="t", points=None)

    dumped = progress.model_dump(mode="json")
    assert dumped["points_today"] is None
    assert dumped["daily_goal"] is None
    assert dumped["longest_streak"] is None
    assert dumped["active_days"] == 4
    assert task.model_dump(mode="json")["points"] is None


def test_descriptions_follow_the_flag() -> None:
    for spec in (SHOW_PROGRESS, RECORD_COMPLETION):
        assert tool_description(spec, single_game=False) == spec.description
        single = tool_description(spec, single_game=True).lower()
        assert "meta" not in single
    assert "pontos de hoje" in tool_description(SHOW_PROGRESS, single_game=True)
