"""Language detection and conservative fallbacks for Discord messages."""
import logging
import re

from langdetect import DetectorFactory, LangDetectException, detect, detect_langs

DetectorFactory.seed = 0


# Conservative vocabulary for very short messages. A phrase is accepted only
# when every token belongs to exactly one supported language vocabulary.
_SHORT_PHRASE_WORDS = {
    "de": {
        "hallo", "guten", "morgen", "tag", "abend", "nacht", "danke",
        "dankeschön", "dankeschon", "bitte", "willkommen", "tschüss",
        "tschuss", "wie", "geht", "dir", "gut",
    },
    "en": {
        "hello", "hey", "hi", "good", "morning", "afternoon", "evening",
        "night", "thanks", "thank", "you", "welcome", "please", "sorry",
        "how", "are", "doing", "everyone", "friend", "friends", "have",
        "a", "great", "day", "see", "later", "what", "is", "up",
        "catnip", "dealer",
    },
    "fr": {
        "bonjour", "salut", "merci", "bienvenue", "bonsoir", "bonne",
        "nuit", "journée", "journee", "comment", "ça", "va", "vous",
        "allez", "à", "bientôt", "bientot", "s'il", "te", "plaît",
        "plait", "tout", "le", "monde",
    },
    "it": {
        "ciao", "grazie", "buongiorno", "buonasera", "buonanotte",
        "benvenuto", "benvenuta", "buona", "notte", "come", "stai",
        "state", "tutto", "bene", "per", "favore", "arrivederci",
    },
    "nl": {
        "hallo", "hoi", "bedankt", "dank", "goedemorgen", "goedemiddag",
        "goedenavond", "welkom", "alsjeblieft", "alsjeblieft", "goed",
        "morgen", "avond", "nacht", "hoe", "gaat", "het", "met", "jou",
    },
    "es": {
        "hola", "gracias", "buenos", "días", "dias", "buenas", "noches",
        "bienvenido", "bienvenida", "por", "favor", "cómo", "como",
        "estás", "estas", "está", "esta", "muy", "bien", "hasta", "luego",
    },
    "pt": {
        "olá", "ola", "obrigado", "obrigada", "bom", "dia", "boa",
        "noite", "bem", "vindo", "vinda", "por", "favor", "como",
        "está", "esta", "tudo", "bem", "até", "mais", "logo",
    },
}


def _detect_short_supported_phrase(text: str, supported_codes: set[str]):
    """Return a language only for an unambiguous, fully-known short phrase."""
    tokens = re.findall(r"[a-zà-öø-ÿ]+", text.casefold())
    if not tokens or len(tokens) > 5:
        return None

    matches = []
    for language, vocabulary in _SHORT_PHRASE_WORDS.items():
        if language not in supported_codes:
            continue
        if all(token in vocabulary for token in tokens):
            matches.append(language)

    return matches[0] if len(matches) == 1 else None


def detect_source_language(text: str, supported_codes: set[str], log: logging.Logger):
    """Detect a supported source language while preserving PolyLizard's existing fallbacks."""
    # Remove Discord custom emoji markup from the detection copy.
    # Examples: <:emoji_44:123456789> and <a:animated:123456789>.
    # Keep the original message unchanged for translation.
    detection_source = re.sub(
        r"<a?:[A-Za-z0-9_~]+:\d+>",
        " ",
        text,
    )
    # Ignore remaining emoji and punctuation during language detection.
    detection_text = "".join(
        char for char in detection_source if char.isalpha()
    )
    detected_candidates = []
    try:
        detected_candidates = detect_langs(detection_text) if detection_text else []
        supported_candidates = [
            candidate for candidate in detected_candidates
            if candidate.lang in supported_codes
        ]
        source = supported_candidates[0].lang if supported_candidates else None
        log.info(
            "LANGUAGE DETECTED: %s (supported_candidates=%s, chars=%s, letters=%s)",
            source,
            ",".join(
                f"{candidate.lang}:{candidate.prob:.2f}"
                for candidate in supported_candidates
            ) or "none",
            len(text),
            len(detection_text),
        )
    except LangDetectException:
        source = None
        log.warning("LANGUAGE DETECTION FAILED: chars=%s", len(text))
    
    # langdetect is unreliable for isolated Italian words. These exact
    # single-token overrides prevent common words such as "Nipote???" from
    # being skipped or assigned to the wrong language.
    normalized_single_word = re.sub(
        r"[^a-zà-öø-ÿ]", "", detection_source.casefold()
    )
    italian_short_words = {"nipote"}
    german_short_words = {"danke", "dankeschön", "dankeschon"}
    if normalized_single_word in italian_short_words:
        source = "it"
        log.info(
            "LANGUAGE FALLBACK: exact Italian short-word match (%s)",
            normalized_single_word,
        )
    elif normalized_single_word in german_short_words:
        source = "de"
        log.info(
            "LANGUAGE FALLBACK: exact German short-word match (%s)",
            normalized_single_word,
        )
    
    # Mixed Cyrillic/Latin messages can fool langdetect (for example,
    # "Как с Энн? Who is this Anne?" may be detected as Estonian).
    # Detect the Cyrillic part separately so the message is not discarded.
    cyrillic_letters = [
        char for char in detection_text
        if "А" <= char <= "я" or char in "Ёё"
    ]
    alphabetic_letters = list(detection_text)
    has_other_cyrillic_markers = any(
        char.lower() in "іїєґѓќѕјљњџ"
        for char in detection_text
    )
    cyrillic_ratio = (
        len(cyrillic_letters) / len(alphabetic_letters)
        if alphabetic_letters else 0
    )
    latin_letters = [
        char for char in detection_text
        if ("A" <= char <= "Z") or ("a" <= char <= "z")
    ]
    is_mixed_script = bool(cyrillic_letters and latin_letters)
    
    if is_mixed_script and len(cyrillic_letters) >= 4:
        cyrillic_text = "".join(cyrillic_letters)
        try:
            cyrillic_source = detect(cyrillic_text)
        except LangDetectException:
            cyrillic_source = None
    
        if cyrillic_source in supported_codes:
            log.info(
                "LANGUAGE MIXED-SCRIPT: using Cyrillic segment language %s "
                "(detector=%s, cyrillic_letters=%s, latin_letters=%s)",
                cyrillic_source,
                source,
                len(cyrillic_letters),
                len(latin_letters),
            )
            source = cyrillic_source
        elif not has_other_cyrillic_markers:
            log.info(
                "LANGUAGE MIXED-SCRIPT FALLBACK: treating Cyrillic segment as Russian "
                "(detector=%s, cyrillic_detector=%s)",
                source,
                cyrillic_source or "unknown",
            )
            source = "ru"
    
    # This Discord server uses Russian as its only Cyrillic language.
    # Treat messages written mostly in Cyrillic as Russian instead of
    # allowing langdetect to misclassify short phrases as Macedonian,
    # Bulgarian, or another language.
    if alphabetic_letters and cyrillic_ratio >= 0.5:
        log.info(
            "LANGUAGE FALLBACK: Cyrillic text treated as Russian "
            "(detector=%s, chars=%s, cyrillic_ratio=%.2f)",
            source or "unknown",
            len(text),
            cyrillic_ratio,
        )
        source = "ru"
    elif source not in supported_codes:
        log.info(
            "LANGUAGE FALLBACK NOT USED: detector=%s, letters=%s, "
            "cyrillic_ratio=%.2f, other_markers=%s",
            source or "unknown",
            len(alphabetic_letters),
            cyrillic_ratio,
            has_other_cyrillic_markers,
        )
    
    # Short Latin phrases are often misclassified by langdetect
    # (for example, "Mad cat" may be labelled Catalan). For a small,
    # explicit set of common English words, use English only when every
    # token is recognised; otherwise keep the safe skip behaviour.
    if source not in supported_codes and latin_letters and len(latin_letters) <= 20:
        english_short_words = {
            "a", "about", "after", "again", "all", "am", "an", "and",
            "are", "as", "at", "bad", "be", "beautiful", "big", "bird",
            "boy", "but", "cat", "cool", "crazy", "cute", "day", "do",
            "dog", "good", "great", "happy", "he", "hello", "her",
            "here", "hey", "hi", "his", "how", "i", "is", "it", "love",
            "mad", "man", "me", "my", "no", "not", "of", "oh", "ok",
            "on", "one", "or", "our", "please", "pretty", "sad", "she",
            "small", "so", "the", "this", "to", "very", "we", "what",
            "who", "why", "yes", "you", "your",
        }
        short_tokens = re.findall(r"[a-z]+", detection_source.lower())
        if short_tokens and all(token in english_short_words for token in short_tokens):
            source = "en"
            log.info(
                "LANGUAGE FALLBACK: short Latin phrase matched English word list"
            )
    
    
    # A fully-known short phrase can be more reliable than langdetect's
    # probabilistic guess. Override only when every token matches exactly
    # one supported language vocabulary.
    short_phrase_source = _detect_short_supported_phrase(
        detection_source, supported_codes
    )
    if short_phrase_source:
        if source != short_phrase_source:
            log.info(
                "LANGUAGE FALLBACK: unambiguous short phrase matched %s "
                "(detector=%s)",
                short_phrase_source,
                source or "unknown",
            )
        source = short_phrase_source
    
    return source, detected_candidates
