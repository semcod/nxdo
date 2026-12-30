"""nxdo package."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .config import NxdoSettings, get_settings
    from .git_reader import GitContext, read_git_context
    from .llm_client import (
        OpenAICompatibleLLMClient,
        build_user_prompt,
        parse_task_plan_response,
    )
    from .models import Priority, Task, TaskPlan, TaskType
    from .planner import generate_next_tasks
    from .project_analyzer import ProjectSnapshot, analyze_project
    from .providers import LLMProvider, OpenAICompatProvider

_EXPORTS: dict[str, tuple[str, str]] = {
    "NxdoSettings": (".config", "NxdoSettings"),
    "get_settings": (".config", "get_settings"),
    "GitContext": (".git_reader", "GitContext"),
    "read_git_context": (".git_reader", "read_git_context"),
    "OpenAICompatibleLLMClient": (".llm_client", "OpenAICompatibleLLMClient"),
    "build_user_prompt": (".llm_client", "build_user_prompt"),
    "parse_task_plan_response": (".llm_client", "parse_task_plan_response"),
    "Priority": (".models", "Priority"),
    "Task": (".models", "Task"),
    "TaskPlan": (".models", "TaskPlan"),
    "TaskType": (".models", "TaskType"),
    "generate_next_tasks": (".planner", "generate_next_tasks"),
    "ProjectSnapshot": (".project_analyzer", "ProjectSnapshot"),
    "analyze_project": (".project_analyzer", "analyze_project"),
    "LLMProvider": (".providers", "LLMProvider"),
    "OpenAICompatProvider": (".providers", "OpenAICompatProvider"),
}

__all__ = [
    "GitContext",
    "LLMProvider",
    "NxdoSettings",
    "OpenAICompatProvider",
    "OpenAICompatibleLLMClient",
    "Priority",
    "ProjectSnapshot",
    "Task",
    "TaskPlan",
    "TaskType",
    "analyze_project",
    "build_user_prompt",
    "generate_next_tasks",
    "get_settings",
    "parse_task_plan_response",
    "read_git_context",
]

__version__ = "0.2.27"


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    value = getattr(importlib.import_module(module_name, __name__), attr_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
