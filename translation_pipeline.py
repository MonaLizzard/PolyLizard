"""Discord-safe translation pipeline with markup and emoji preservation."""
import re

from translation_text_utils import emoji_token_end


async def translate_message(text, target, source, translate_plain_text, guild_id=None):
    """Translate text segments while preserving Discord markup and Unicode emoji."""
    markup_pattern = re.compile(
        r"<a?:[A-Za-z0-9_]{2,32}:\d{17,20}>"
        r"|<@!?\d{17,20}>"
        r"|<@&\d{17,20}>"
        r"|<#\d{17,20}>"
    )

    output = []
    cursor = 0

    async def translate_segment(segment):
        if not segment or not any(char.isalpha() for char in segment):
            return segment

        whitespace_match = re.match(r"^(\s*)(.*?)(\s*)$", segment, re.DOTALL)
        if not whitespace_match:
            return segment

        leading, core, trailing = whitespace_match.groups()
        if not core or not any(char.isalpha() for char in core):
            return segment

        translated_core, _ = await translate_plain_text(
            core, target, source, guild_id
        )
        return leading + translated_core + trailing

    def append_emoji_aware_segments(segment):
        """Split a segment into translatable text and exact emoji clusters."""
        parts = []
        text_start = 0
        index = 0
        while index < len(segment):
            emoji_end = emoji_token_end(segment, index)
            if emoji_end is None:
                index += 1
                continue
            if text_start < index:
                parts.append(("text", segment[text_start:index]))
            parts.append(("emoji", segment[index:emoji_end]))
            index = emoji_end
            text_start = index
        if text_start < len(segment):
            parts.append(("text", segment[text_start:]))
        return parts

    async def append_safe_segment(segment):
        for kind, value in append_emoji_aware_segments(segment):
            if kind == "emoji":
                output.append(value)
            else:
                output.append(await translate_segment(value))

    for match in markup_pattern.finditer(text):
        await append_safe_segment(text[cursor:match.start()])
        # Preserve the original Discord token exactly, including custom emoji.
        output.append(match.group(0))
        cursor = match.end()

    await append_safe_segment(text[cursor:])
    return "".join(output), source
