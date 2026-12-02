from app.core.language import detect_language, response_language_instruction

def test_detects_bengali_script():
    assert detect_language("জার্ভিস, আমার কাজগুলো গুছিয়ে দাও") == "bn"

def test_detects_hindi_script():
    assert detect_language("जार्विस, मेरा शेड्यूल व्यवस्थित करो") == "hi"

def test_detects_english():
    assert detect_language("Jarvis, organize my schedule") == "en"

def test_latin_transliteration_uses_auto_model_interpretation():
    assert "transliteration" in response_language_instruction("auto", "en")

def test_forced_bengali_response():
    assert "Bengali" in response_language_instruction("bengali", "en")

def test_detects_banglish_transliteration():
    assert detect_language("Tumi kemon acho?") == "bn"

def test_detects_hinglish_transliteration():
    assert detect_language("Tum kaise ho?") == "hi"

def test_detects_banglish_with_english_terms():
    assert detect_language(
        "amar kalke ekta important exam ache"
    ) == "bn"

def test_detects_hinglish_with_english_terms():
    assert detect_language(
        "mujhe kal exam dena hai"
    ) == "hi"

def test_detects_writing_script():
    from app.core.language import detect_script
    assert detect_script("Tumi kemon acho?") == "Latin"
    assert detect_script("তুমি কেমন আছো?") == "Bengali"
    assert detect_script("तुम कैसे हो?") == "Devanagari"

def test_preserves_romanized_bengali():
    instruction = response_language_instruction(
        "auto", "bn", "Tumi kemon acho?"
    )
    assert "Romanized language" in instruction

def test_preserves_romanized_hindi():
    instruction = response_language_instruction(
        "auto", "hi", "Tum kaise ho?"
    )
    assert "Romanized language" in instruction
