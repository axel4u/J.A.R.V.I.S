from app.core.cloud_speech import transcription_fields

def test_bengali_native_script():
    fields = transcription_fields("bengali")
    assert fields["model"] == "whisper-large-v3"
    assert fields["language"] == "bn"
    assert "বাংলা" in fields["prompt"]

def test_auto_uses_full_model_without_language_bias():
    fields = transcription_fields("auto")
    assert fields["model"] == "whisper-large-v3"
    assert "language" not in fields
    assert "prompt" not in fields

def test_english_and_hindi_keep_turbo():
    for language, code in (("english", "en"), ("hindi", "hi")):
        fields = transcription_fields(language)
        assert fields["model"] == "whisper-large-v3-turbo"
        assert fields["language"] == code
