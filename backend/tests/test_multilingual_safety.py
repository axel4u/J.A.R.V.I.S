from app.core.orchestrator import SIDE_EFFECT_PATTERNS


def test_english_side_effect_detection():
    assert SIDE_EFFECT_PATTERNS.search("Send this email")


def test_banglish_side_effect_detection():
    assert SIDE_EFFECT_PATTERNS.search("email ta pathao")


def test_banglish_delete_detection():
    assert SIDE_EFFECT_PATTERNS.search("file ta delete koro")


def test_hinglish_side_effect_detection():
    assert SIDE_EFFECT_PATTERNS.search("message bhej do")


def test_hinglish_delete_detection():
    assert SIDE_EFFECT_PATTERNS.search("file mita do")


def test_bengali_script_side_effect_detection():
    assert SIDE_EFFECT_PATTERNS.search("ফাইলটা মুছে দাও")


def test_hindi_script_side_effect_detection():
    assert SIDE_EFFECT_PATTERNS.search("फाइल हटा दो")


def test_normal_question_does_not_trigger():
    assert not SIDE_EFFECT_PATTERNS.search(
        "How does email delivery work?"
    )
