
import re
from typing import TypedDict

from app.agents.registry import route_agent
from app.core.language import detect_language, detect_script


class WorkflowState(TypedDict, total=False):
    # Original input
    message: str

    # Normalized input
    normalized_message: str

    # Language intelligence
    detected_language: str
    script: str

    # Intent intelligence
    intent: str
    intent_confidence: float
    matched_signals: list[str]
    clarification_required: bool

    # Specialist routing
    agent: str


# Deterministic first-pass indicators, not an AI model.
INTENT_SIGNALS = {
    "action_request": (
        "send", "send it", "pathao", "pathiye dao", "bhejo",
        "bhej do", "delete", "remove", "publish", "post",
        "push", "deploy", "purchase", "buy", "kine nao",
        "book", "cancel", "modify", "transfer", "submit",
        "email ta pathao", "message ta pathao",
        "email bhej do", "message bhej do",
        "পাঠাও", "পাঠিয়ে দাও", "মুছে দাও", "ডিলিট করো",
        "भेजो", "भेज दो", "डिलीट करो", "बुक करो",
    ),

    "troubleshooting": (
        "debug", "error", "exception", "bug", "fix",
        "not working", "failed", "failing", "failure",
        "crash", "broken", "issue", "problem",
        "kaj korche na", "kaj hocche na",
        "काम नहीं कर रहा", "समस्या", "त्रुटि",
    ),

    "creation": (
        "create", "build", "write", "draft", "generate",
        "make", "develop", "implement", "design",
        "banao", "banai", "likho", "likhe dao",
        "बनाओ", "लिखो", "तैयार करो",
    ),

    "research": (
        "research", "investigate", "compare", "comparison",
        "analyze", "analysis", "find sources", "evaluate",
        "companies", "conference", "research paper",
        "khojo", "tulona", "gobeshona",
        "तुलना", "खोजो", "विश्लेषण",
    ),

    "planning": (
        "plan", "schedule", "organize", "prioritize",
        "routine", "roadmap", "timeline", "strategy",
        "plan my day", "study plan", "schedule banao",
        "kaj guchiye", "porashona plan",
        "योजना", "समय सारणी", "रूटीन",
    ),

    "question": (
        "what", "why", "how", "when", "where",
        "who", "which", "explain", "tell me",
        "kano", "keno", "ki", "kibhabe", "kothay",
        "kaise", "kya", "kyun", "kab", "kahan",
        "কেন", "কি", "কিভাবে", "কোথায়",
        "क्यों", "क्या", "कैसे", "कहाँ",
    ),
}


SPECIFIC_INTENTS = {
    "action_request",
    "troubleshooting",
    "creation",
    "research",
    "planning",
}


def _contains_signal(text: str, phrase: str) -> bool:
    """Match a phrase without matching it inside unrelated words."""
    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(phrase.lower())
        + r"(?![a-z0-9])"
    )
    return bool(re.search(pattern, text, re.IGNORECASE))


def _normalize_node(state: WorkflowState) -> dict:
    """Normalize whitespace while preserving the original message."""
    message = state["message"]
    normalized = re.sub(r"\s+", " ", message).strip()

    return {
        "normalized_message": normalized,
        "detected_language": detect_language(message),
        "script": detect_script(message),
    }


def _classify_node(state: WorkflowState) -> dict:
    """
    Classify user intent using deterministic signal counts.

    Specific intents take priority over generic question wording.
    Confidence is a heuristic score, not a calibrated probability.
    """
    message = state["normalized_message"].lower()

    scores: dict[str, int] = {}
    matched: dict[str, list[str]] = {}

    for intent, signals in INTENT_SIGNALS.items():
        hits = [
            signal
            for signal in signals
            if _contains_signal(message, signal)
        ]

        scores[intent] = len(hits)
        matched[intent] = hits

    # FIX: Generic question words should not create ambiguity
    # when a more specific task intent has also been detected.
    has_specific_intent = any(
        scores.get(intent, 0) > 0
        for intent in SPECIFIC_INTENTS
    )

    if has_specific_intent:
        scores["question"] = 0

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    best_intent, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score == 0:
        return {
            "intent": "general",
            "intent_confidence": 0.40,
            "matched_signals": [],
            "clarification_required": False,
        }

    ambiguous = (
        second_score > 0
        and best_score == second_score
    )

    confidence = min(
        0.95,
        0.55 + (0.10 * (best_score - 1)),
    )

    if ambiguous:
        confidence = min(confidence, 0.45)

    return {
        "intent": best_intent,
        "intent_confidence": round(confidence, 2),
        "matched_signals": matched[best_intent],
        "clarification_required": ambiguous,
    }


def _route_node(state: WorkflowState) -> dict:
    """Select the existing specialist agent."""
    return {
        "agent": route_agent(state["normalized_message"])
    }


def _run_pipeline(message: str) -> WorkflowState:
    """Run the deterministic fallback pipeline."""
    state: WorkflowState = {
        "message": message,
    }

    state.update(_normalize_node(state))
    state.update(_classify_node(state))
    state.update(_route_node(state))

    return state


# LangGraph implementation with deterministic fallback.
try:
    from langgraph.graph import StateGraph, START, END

    builder = StateGraph(WorkflowState)

    builder.add_node("normalize", _normalize_node)
    builder.add_node("classify", _classify_node)
    builder.add_node("route", _route_node)

    builder.add_edge(START, "normalize")
    builder.add_edge("normalize", "classify")
    builder.add_edge("classify", "route")
    builder.add_edge("route", END)

    _graph = builder.compile()

    def analyze_request(message: str) -> WorkflowState:
        """Analyze a message using the LangGraph workflow."""
        return _graph.invoke({
            "message": message,
        })

    LANGGRAPH_ENABLED = True

except ImportError:

    def analyze_request(message: str) -> WorkflowState:
        """Analyze a message using the deterministic fallback."""
        return _run_pipeline(message)

    LANGGRAPH_ENABLED = False


def route_request(message: str) -> str:
    """Maintain compatibility with existing application code."""
    return analyze_request(message)["agent"]
