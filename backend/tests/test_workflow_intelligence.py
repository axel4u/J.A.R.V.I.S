
import pytest

from app.core.workflow import analyze_request


@pytest.mark.parametrize(
    "message, expected_intent, expected_agent",
    [
        (
            "Why is my API failing?",
            "troubleshooting",
            "developer",
        ),
        (
            "Build a React dashboard",
            "creation",
            "developer",
        ),
        (
            "Organize my exam schedule",
            "planning",
            "academic",
        ),
        (
            "Compare AWS and Azure",
            "research",
            "research",
        ),
        (
            "email ta pathao",
            "action_request",
            "communication",
        ),
        (
            "What is LangGraph?",
            "question",
            "executive",
        ),
    ],
)
def test_intent_classification_and_agent_routing(
    message,
    expected_intent,
    expected_agent,
):
    result = analyze_request(message)

    assert result["intent"] == expected_intent
    assert result["agent"] == expected_agent


def test_specific_intent_overrides_generic_question():
    result = analyze_request("Why is my API failing?")

    assert result["intent"] == "troubleshooting"
    assert result["clarification_required"] is False
    assert result["intent_confidence"] == 0.55


def test_general_message_falls_back_to_general_intent():
    result = analyze_request("Hello JARVIS")

    assert result["intent"] == "general"
    assert result["clarification_required"] is False


def test_banglish_detection_is_preserved():
    result = analyze_request("email ta pathao")

    assert result["detected_language"] == "bn"
    assert result["script"] == "Latin"
