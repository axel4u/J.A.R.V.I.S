
import re
from collections import Counter

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "bn": "Bengali",
    "mixed": "Mixed Hindi/Bengali/English",
}

# Common Bengali words written using Latin characters.
BENGALI_LATIN_WORDS = {
    "ami", "amar", "amra", "amader", "tumi", "tomar", "tomake",
    "apni", "apnar", "amake", "kemon", "acho", "achho", "achhe",
    "ache", "acche", "bhalo", "valo", "khub", "ajke", "kalke",
    "ekta", "duita", "kaj", "kaaj", "korbo", "korte", "koro",
    "korar", "kore", "korechi", "chai", "lagbe", "hobe", "hocche",
    "hochhe", "baniye", "dao", "dekhte", "bolo", "bolbe", "ki",
    "kothay", "keno", "kibhabe", "jonno", "theke", "shathe",
    "sathe", "porashona", "porikkha", "bujhi", "bujhte",
    "na", "nei", "nai", "hoye", "geche", "gechhe",

    # Additional conversational Banglish
    "ta", "pathao", "pathiye", "pathiyecho", "pathabi",
    "korchi", "korche", "korchho", "korechi", "koredao",
    "likhe", "likho", "likhedao", "dekho", "bolo",
    "hoyeche", "hoyechhe", "parbo", "parbe", "parchi",
    "amar", "tomar", "etar", "otar", "ekhane", "okhane",
    "shob", "sob", "kichu", "onek", "ekhon", "abar",
    "lagbe", "dorkar", "hoye", "jacche", "jabe",
}

# Common Hindi words written using Latin characters.
HINDI_LATIN_WORDS = {
    "mujhe", "mera", "meri", "mere", "hum", "hamara", "tum",
    "tumhara", "tumhari", "aap", "aapka", "aapki", "kaise",
    "kaisa", "kaisi", "ho", "hai", "hain", "tha", "thi",
    "the", "kya", "kyun", "kyu", "kab", "kahan", "batao",
    "bataiye", "banao", "banana", "banaiye", "karna", "karne",
    "karo", "kare", "karunga", "karungi", "chahiye", "sakta",
    "sakti", "sakte", "madad", "padhai", "kaam", "liye",
    "mein", "me", "aaj", "kal", "abhi", "accha", "achha",
    "theek", "thik", "bahut", "kuch", "nahi", "nahin",
    "raha", "rahi", "rahe", "hoon", "hun", "hoga", "hogi",
    "honge", "apna", "apne", "apni", "chalo", "samjhao",
    "samajh", "likho", "padho", "padhna",

    # Additional conversational Hinglish
    "bhej", "bhejo", "do", "dijiye", "de", "dedo",
    "kardo", "karlo", "karna", "karwao", "bata",
    "batao", "samjha", "samjhao", "dikhao",
    "kaise", "waise", "aisa", "waisa", "abhi",
    "baad", "pehle", "phir", "mera", "meri",
}


def detect_script(text: str) -> str:
    """Detect the writing system independently of the language."""
    bengali = bool(re.search(r"[\u0980-\u09FF]", text))
    devanagari = bool(re.search(r"[\u0900-\u097F]", text))
    latin = bool(re.search(r"[A-Za-z]", text))

    scripts = sum((bengali, devanagari, latin))

    if scripts > 1:
        return "mixed"
    if bengali:
        return "Bengali"
    if devanagari:
        return "Devanagari"
    if latin:
        return "Latin"

    return "unknown"


def _transliteration_scores(text: str) -> tuple[int, int]:
    words = re.findall(r"[a-zA-Z]+", text.lower())
    counts = Counter(words)

    bengali_score = sum(
        min(counts[word], 3)
        for word in BENGALI_LATIN_WORDS
    )

    hindi_score = sum(
        min(counts[word], 3)
        for word in HINDI_LATIN_WORDS
    )

    return bengali_score, hindi_score


def detect_language(text: str) -> str:
    """
    Detect Bengali, Hindi, English and common Latin transliteration.

    English technical words can appear inside Banglish or Hinglish
    without changing the dominant conversational language.
    """
    if not text or not text.strip():
        return "mixed"

    bengali_chars = len(re.findall(r"[\u0980-\u09FF]", text))
    devanagari_chars = len(re.findall(r"[\u0900-\u097F]", text))

    if bengali_chars and devanagari_chars:
        return "mixed"

    if bengali_chars:
        return "bn"

    if devanagari_chars:
        return "hi"

    latin_chars = len(re.findall(r"[A-Za-z]", text))

    if not latin_chars:
        return "mixed"

    bengali_score, hindi_score = _transliteration_scores(text)

    if bengali_score >= 2 and hindi_score >= 2:
        return "mixed"

    if bengali_score >= 2 and bengali_score > hindi_score:
        return "bn"

    if hindi_score >= 2 and hindi_score > bengali_score:
        return "hi"

    return "en"


def response_language_instruction(
    preference: str,
    detected: str,
    text: str = "",
) -> str:
    """Build language and writing-script instructions for the model."""

    script = detect_script(text) if text else "unknown"

    if preference == "english":
        return "Reply in natural English."

    if preference == "hindi":
        script_instruction = (
            "Use Roman Hindi because the user's message uses Latin transliteration."
            if script == "Latin"
            else "Use Devanagari script."
        )

        return (
            "Reply in natural conversational Hindi (हिन्दी). "
            + script_instruction
        )

    if preference == "bengali":
        script_instruction = (
            "Use Romanized Bengali because the user's message uses Latin transliteration."
            if script == "Latin"
            else "Use Bengali script."
        )

        return (
            "Reply in natural conversational Bengali (বাংলা). "
            + script_instruction
        )

    language_instruction = {
        "bn": "The user's language is Bengali.",
        "hi": "The user's language is Hindi.",
        "en": "The user's language appears to be English.",
        "mixed": "The user's message contains mixed or ambiguous language.",
    }.get(
        detected,
        "Identify the user's language from the message.",
    )

    script_instruction = {
        "Bengali": (
            "The user writes in Bengali script. Reply in Bengali script."
        ),
        "Devanagari": (
            "The user writes in Devanagari. Reply in Devanagari."
        ),
        "Latin": (
            "The user writes in Latin script. If the language is Bengali "
            "or Hindi transliteration, reply in the same Romanized language. "
            "Do not automatically convert it into another script."
        ),
        "mixed": (
            "The user mixes writing systems. Follow the dominant language "
            "and preserve the user's natural writing style."
        ),
    }.get(
        script,
        "Choose a natural writing style based on the user's message.",
    )

    return (
        "You are a multilingual conversational assistant. "
        + language_instruction + " "
        + script_instruction + " "
        "Understand Bengali, Hindi, English, Banglish, Hinglish, "
        "transliteration and code-switching. "
        "Match the user's conversational tone. "
        "Do not translate everything into formal language. "
        "Preserve technical terms, code, filenames and API names exactly. "
        "Be concise, avoid repetition, and fulfil the actual task requested. "
        "Never invent completed actions or capabilities."
    )
