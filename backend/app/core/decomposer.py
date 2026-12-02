
import re
from uuid import uuid4

from app.agents.registry import route_agent
from app.core.task_planner import Task, TaskPlan


# Recognized action verbs.
# These are deterministic language signals, not an NLP model.
ACTION_VERBS = (
    "research",
    "investigate",
    "compare",
    "analyze",
    "analyse",
    "evaluate",
    "identify",
    "find",
    "extract",
    "summarize",
    "summarise",
    "tailor",
    "update",
    "rewrite",
    "improve",
    "prepare",
    "draft",
    "write",
    "create",
    "generate",
    "build",
    "develop",
    "implement",
    "design",
    "debug",
    "fix",
    "test",
    "deploy",
    "send",
    "delete",
    "remove",
    "publish",
    "plan",
    "schedule",
    "organize",
    "organise",
    "prioritize",
    "book",
    "cancel",
    "review",
    "translate",
    "explain",
    "submit",
    "transfer",
    "banao",
    "banai",
    "likho",
    "khojo",
    "tulona",
)

# Actions that must be treated as consequential.
APPROVAL_VERBS = {
    "send",
    "delete",
    "remove",
    "publish",
    "deploy",
    "book",
    "cancel",
    "submit",
    "transfer",
}


MAX_TASKS = 12


def _build_action_pattern() -> re.Pattern:
    """Build a word-boundary regex for recognized action verbs."""
    alternatives = "|".join(
        re.escape(verb)
        for verb in sorted(ACTION_VERBS, key=len, reverse=True)
    )

    return re.compile(
        rf"(?<![a-z0-9])({alternatives})(?![a-z0-9])",
        re.IGNORECASE,
    )


ACTION_PATTERN = _build_action_pattern()


def _extract_action_segments(message: str) -> list[str]:
    """
    Extract action-oriented clauses from a user request.

    Example:
        Research companies, compare requirements and tailor my resume.

    Produces:
        Research companies
        compare requirements
        tailor my resume
    """
    matches = list(ACTION_PATTERN.finditer(message))

    if not matches:
        return [message.strip()]

    segments = []

    for index, match in enumerate(matches):
        start = match.start()

        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            end = len(message)

        segment = message[start:end].strip()

        # Remove separators and conjunctions at clause boundaries.
        segment = re.sub(
            r"^[\s,;:]+|[\s,;:.]+$",
            "",
            segment,
        )

        segment = re.sub(
            r"^(?:and then|then|and|also)\s+",
            "",
            segment,
            flags=re.IGNORECASE,
        )

        if segment:
            segments.append(segment)

    # Remove duplicate clauses while preserving order.
    unique_segments = []
    seen = set()

    for segment in segments:
        normalized = segment.casefold()

        if normalized not in seen:
            seen.add(normalized)
            unique_segments.append(segment)

    return unique_segments[:MAX_TASKS]


def _requires_approval(description: str) -> bool:
    """Identify tasks that may require explicit user approval."""
    first_word = re.match(r"[a-z]+", description.strip(), re.IGNORECASE)

    if not first_word:
        return False

    return first_word.group(0).lower() in APPROVAL_VERBS


def _assign_dependencies(
    descriptions: list[str],
) -> list[list[str]]:
    """
    Assign dependencies to extracted tasks.

    Default behavior is sequential execution.

    Special case:
    Resume tailoring and email drafting can run in parallel
    after a comparison task has completed.
    """
    dependencies = []

    for index, description in enumerate(descriptions):
        if index == 0:
            dependencies.append([])
            continue

        normalized = description.lower()

        is_resume_task = "resume" in normalized
        is_email_task = (
            "email" in normalized
            or "application" in normalized
        )

        comparison_indices = [
            previous_index
            for previous_index, previous in enumerate(descriptions[:index])
            if any(
                word in previous.lower()
                for word in ("compare", "comparison", "evaluate")
            )
        ]

        if (
            (is_resume_task or is_email_task)
            and comparison_indices
        ):
            # Both tasks can start after the same comparison task.
            dependency_index = comparison_indices[-1]
        else:
            dependency_index = index - 1

        dependencies.append([
            f"task-{dependency_index + 1:03d}"
        ])

    return dependencies


def _assign_agent(description: str) -> str:
    """
    Assign an agent using task-specific signals first,
    then fall back to the existing specialist registry.
    """
    text = description.lower()

    # Communication tasks
    communication_signals = (
        "email",
        "emails",
        "message",
        "messages",
        "application letter",
        "cover letter",
        "reply",
        "respond",
        "outreach",
    )

    if any(signal in text for signal in communication_signals):
        return "communication"

    # Research tasks
    research_signals = (
        "research",
        "investigate",
        "compare",
        "comparison",
        "analyze",
        "analyse",
        "evaluate",
        "find sources",
    )

    if any(signal in text for signal in research_signals):
        return "research"

    # Development tasks
    developer_signals = (
        "code",
        "debug",
        "implement",
        "build",
        "develop",
        "test",
        "deploy",
        "resume",
        "dashboard",
        "software",
    )

    if any(signal in text for signal in developer_signals):
        return "developer"

    # Existing registry remains the fallback.
    return route_agent(description)



def decompose_request(message: str) -> TaskPlan:
    """
    Convert a natural-language request into a structured TaskPlan.

    This is the deterministic first version of the decomposer.
    It does not execute tasks or invoke external services.
    """
    if not isinstance(message, str) or not message.strip():
        raise ValueError("User request cannot be empty.")

    descriptions = _extract_action_segments(message)

    if not descriptions:
        descriptions = [message.strip()]

    dependencies = _assign_dependencies(descriptions)

    tasks = []

    for index, description in enumerate(descriptions):
        task_id = f"task-{index + 1:03d}"

        # Reuse the existing specialist routing registry.
        agent = _assign_agent(description)

        task = Task(
            task_id=task_id,
            description=description,
            agent=agent,
            dependencies=dependencies[index],
            priority=3,
            requires_approval=_requires_approval(description),
        )

        tasks.append(task)

    return TaskPlan(
        plan_id=f"plan-{uuid4().hex[:12]}",
        user_request=message.strip(),
        tasks=tasks,
    )
