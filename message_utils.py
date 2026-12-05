"""Pure helpers for preserving Discord markup and filtering simple messages."""
import re
import unicodedata

def protect_discord_markup(text):
    """Protect Discord mentions and custom emojis from machine translation."""
    pattern = re.compile(
        r"<a?:[A-Za-z0-9_]{2,32}:\d{17,20}>"  # custom emoji
        r"|<@!?\d{17,20}>"                    # user mention
        r"|<@&\d{17,20}>"                     # role mention
        r"|<#\d{17,20}>"                      # channel mention
    )
    protected_tokens = {}

    def replace_match(match):
        token = f"ZXQPLZMARKUP{len(protected_tokens):04d}QXZ"
        protected_tokens[token] = match.group(0)
        return token

    return pattern.sub(replace_match, text), protected_tokens


def restore_discord_markup(text, protected_tokens):
    """Restore exact Discord markup after machine translation."""
    for token, original_markup in protected_tokens.items():
        text = re.sub(
            re.escape(token),
            lambda _match: original_markup,
            text,
            flags=re.IGNORECASE,
        )
    return text

def is_emoji_only(text: str) -> bool:
    """Return True when a message contains only Unicode or custom Discord emoji."""
    # Discord represents custom emoji in message.content as <:name:id> or <a:name:id>.
    text = re.sub(r"<a?:[A-Za-z0-9_]{2,32}:\d{17,20}>", "", text).strip()
    if not text:
        return True

    visible_emoji = False
    index = 0

    while index < len(text):
        char = text[index]

        if char.isspace():
            index += 1
            continue

        # Keycap emoji: digit, # or *, optional variation selector, then U+20E3.
        if char in "0123456789#*":
            next_index = index + 1
            if next_index < len(text) and text[next_index] == "\ufe0f":
                next_index += 1
            if next_index < len(text) and text[next_index] == "\u20e3":
                visible_emoji = True
                index = next_index + 1
                continue
            return False

        category = unicodedata.category(char)
        if category not in {"So", "Sk", "Mn", "Me", "Cf"}:
            return False

        if category == "So":
            visible_emoji = True

        index += 1

    return visible_emoji


def is_single_link(text: str) -> bool:
    """Return True when a message contains only one URL or Markdown link."""
    value = text.strip()
    if not value:
        return False

    # Discord can display a URL wrapped in angle brackets to suppress embeds.
    if value.startswith("<") and value.endswith(">"):
        value = value[1:-1].strip()

    # A Markdown link with no other message content.
    if re.fullmatch(r"\[[^\]\n]+\]\((?:https?://|www\.)[^)\s]+\)", value, re.IGNORECASE):
        return True

    # Explicit URLs, www links, and bare domains with an optional path.
    return bool(re.fullmatch(
        r"(?:(?:https?://|www\.)\S+|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?::\d+)?(?:/\S*)?)",
        value,
        re.IGNORECASE,
    ))
