"""Central orchestrator: compose project + git + prompt + LLM into a TaskPlan."""

from __future__ import annotations

from pathlib import Path

from .config import NxdoSettings, get_settings
from .git_reader import read_git_context
from .intent_risk import IntentRiskRequest, build_intent_risk_preview
from .llm_client import build_user_prompt
from .models import TaskPlan
from .project_analyzer import analyze_project
from .providers import LLMProvider, OpenAICompatProvider, PlanRequest


def generate_next_tasks(
    repo_path: Path,
    extra_context: str = "",
    provider: LLMProvider | None = None,
    settings: NxdoSettings | None = None,
    koru_aware: bool = False,
    intent_risk: IntentRiskRequest | None = None,
) -> TaskPlan:
    """Analyze *repo_path* and return a TaskPlan with the next 10 tasks.

    Args:
        repo_path: Path to the git repository to analyze.
        extra_context: Optional additional guidance to include in the prompt.
        provider: An LLMProvider instance. Defaults to OpenAICompatProvider.
        settings: Configuration override; uses environment defaults if omitted.
        koru_aware: If True, load koru integration schema and include in prompt.
        intent_risk: Optional opt-in advisory intent and regression risk request.
            When omitted, planner behavior and prompt text are unchanged.

    Returns:
        A validated TaskPlan containing up to 10 prioritized tasks.
    """
    settings = settings or get_settings()

    snapshot = analyze_project(repo_path)
    git_context = read_git_context(repo_path, max_commits=settings.max_commits)

    prompt_extra = extra_context
    if intent_risk is not None:
        risk_report = build_intent_risk_preview(git_context, intent_risk)
        risk_block = risk_report.bounded_prompt_block()
        prompt_extra = f"{extra_context}\n\n{risk_block}" if extra_context else risk_block

    koru_schema = _koru_schema_text(repo_path, koru_aware)

    user_prompt = build_user_prompt(
        snapshot.to_text(),
        git_context.to_text(),
        prompt_extra,
        koru_schema=koru_schema,
    )

    llm = OpenAICompatProvider(settings=settings, koru_aware=koru_aware) if provider is None else provider

    return llm.generate_plan(
        PlanRequest(user_prompt=user_prompt, project_name=snapshot.name)
    )


def _koru_schema_text(repo_path: Path, koru_aware: bool) -> str:
    """Return the koru integration schema text, or "" if unavailable/not requested."""
    if not koru_aware:
        return ""

    from .koru_context import build_koru_context

    koru_ctx = build_koru_context(repo_path, include_project_state=True)
    if koru_ctx.available:
        return koru_ctx.schema_text
    return ""
