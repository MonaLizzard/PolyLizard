import asyncio
import html
import json
import logging
import os
import time
from pathlib import Path

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands
from langdetect import DetectorFactory, LangDetectException, detect

# Make language detection results more consistent.
DetectorFactory.seed = 0

TOKEN = os.getenv("DISCORD_BOT_TOKEN") or os.getenv("DISCORD_TOKEN")
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
DATA_FILE = Path(os.getenv("DATA_FILE", str(DATA_DIR / "languages.json")))
MYMEMORY_URL = "https://api.mymemory.translated.net/get"

LANGUAGES = {
    "Русский": "ru",
    "English": "en",
    "Deutsch": "de",
    "Français": "fr",
    "Italiano": "it",
    "Nederlands": "nl",
}

SUPPORTED_CODES = set(LANGUAGES.values())
LANGUAGE_NAMES = {code: name for name, code in LANGUAGES.items()}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("polylizard")

if not TOKEN:
    raise RuntimeError(
        "Discord token is missing. Configure DISCORD_BOT_TOKEN in Bothost "
        "or DISCORD_TOKEN for local testing. Never put the token in GitHub."
    )


def load_preferences():
    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        log.exception("Could not read the language settings file")
        return {}


preferences = load_preferences()
translation_semaphore = asyncio.Semaphore(3)
last_translation_at = {}


def save_preferences():
    try:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = DATA_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(preferences, file, ensure_ascii=False, indent=2)
        temporary_file.replace(DATA_FILE)
    except OSError:
        log.exception("Could not save language settings")


def split_for_mymemory(text, max_bytes=450):
    """Split text into pieces below MyMemory's 500-byte request limit."""
    words = text.split()
    chunks = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate.encode("utf-8")) <= max_bytes:
            current = candidate
            continue

        if current:
            chunks.append(current)
            current = ""

        # Handle a single unusually long word.
        while len(word.encode("utf-8")) > max_bytes:
            piece = ""
            for character in word:
                if len((piece + character).encode("utf-8")) > max_bytes:
                    break
                piece += character
            if not piece:
                break
            chunks.append(piece)
            word = word[len(piece):]

        current = word

    if current:
        chunks.append(current)

    return chunks


async def translate_piece(session, text, source, target):
    params = {
        "q": text,
        "langpair": f"{source}|{target}",
    }

    async with session.get(MYMEMORY_URL, params=params) as response:
        if response.status == 429:
            raise RuntimeError("MyMemory rate limit reached")
        response.raise_for_status()
        data = await response.json(content_type=None)

    if data.get("responseStatus") != 200:
        detail = data.get("responseDetails") or "Translation service error"
        raise RuntimeError(detail)

    translated = data.get("responseData", {}).get("translatedText", "")
    return html.unescape(translated).strip()


async def translate_message(text, target):
    try:
        source = detect(text)
    except LangDetectException:
        return None, None

    if source not in SUPPORTED_CODES:
        return None, source

    if source == target:
        return None, source

    chunks = split_for_mymemory(text)
    timeout = aiohttp.ClientTimeout(total=25)
    connector = aiohttp.TCPConnector(limit=3)

    async with translation_semaphore:
        async with aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
        ) as session:
            translated_chunks = []
            for chunk in chunks:
                translated_chunks.append(
                    await translate_piece(session, chunk, source, target)
                )

    return " ".join(part for part in translated_chunks if part), source


intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
commands_synced = False


@bot.event
async def on_ready():
    global commands_synced

    if not commands_synced:
        await bot.tree.sync()
        commands_synced = True

    log.info("PolyLizard is online as %s", bot.user)


@bot.tree.command(
    name="language",
    description="Choose your own translation language",
)
@app_commands.choices(
    language=[
        app_commands.Choice(name=name, value=code)
        for name, code in LANGUAGES.items()
    ]
)
async def choose_own_language(
    interaction: discord.Interaction,
    language: app_commands.Choice[str],
):
    key = f"{interaction.guild_id}:{interaction.user.id}"
    preferences[key] = language.value
    save_preferences()

    await interaction.response.send_message(
        f"🌐 Your translation language is now **{language.name}**.",
        ephemeral=True,
    )


@bot.tree.command(
    name="mylanguage",
    description="Show your selected translation language",
)
async def my_language(interaction: discord.Interaction):
    key = f"{interaction.guild_id}:{interaction.user.id}"
    code = preferences.get(key)

    if code in LANGUAGE_NAMES:
        answer = f"Your translation language is **{LANGUAGE_NAMES[code]}**."
    else:
        answer = "You have not selected a translation language yet. Use /language."

    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="language_reset",
    description="Turn off automatic translation for your messages",
)
async def reset_language(interaction: discord.Interaction):
    key = f"{interaction.guild_id}:{interaction.user.id}"
    preferences.pop(key, None)
    save_preferences()

    await interaction.response.send_message(
        "Automatic translation is now turned off for you.",
        ephemeral=True,
    )


@bot.tree.command(
    name="set_language",
    description="Set a translation language for a server member (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.choices(
    language=[
        app_commands.Choice(name=name, value=code)
        for name, code in LANGUAGES.items()
    ]
)
async def admin_set_language(
    interaction: discord.Interaction,
    member: discord.Member,
    language: app_commands.Choice[str],
):
    key = f"{interaction.guild_id}:{member.id}"
    preferences[key] = language.value
    save_preferences()

    await interaction.response.send_message(
        f"🌐 Translation for {member.mention} is now set to **{language.name}**.",
        ephemeral=True,
    )


@bot.tree.command(
    name="show_languages",
    description="Show translation languages set for server members (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def show_languages(interaction: discord.Interaction):
    prefix = f"{interaction.guild_id}:"
    entries = [
        (user_id, code)
        for key, code in preferences.items()
        if key.startswith(prefix)
        for user_id in [key.split(":", 1)[1]]
        if code in SUPPORTED_CODES
    ]

    if not entries:
        await interaction.response.send_message(
            "No members have selected a translation language yet.",
            ephemeral=True,
        )
        return

    lines = [
        f"<@{user_id}> — **{LANGUAGE_NAMES[code]}**"
        for user_id, code in sorted(entries)
    ]
    chunks = []
    current = "🌐 **Translation languages on this server:**\n"
    for line in lines:
        if len(current) + len(line) + 1 > 1900:
            chunks.append(current)
            current = ""
        current += line + "\n"
    if current:
        chunks.append(current)

    await interaction.response.send_message(chunks[0], ephemeral=True)
    for chunk in chunks[1:]:
        await interaction.followup.send(chunk, ephemeral=True)


@bot.tree.command(
    name="reset_user_language",
    description="Clear a member's translation language (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def reset_user_language(
    interaction: discord.Interaction,
    member: discord.Member,
):
    key = f"{interaction.guild_id}:{member.id}"
    existed = preferences.pop(key, None)
    save_preferences()

    if existed:
        answer = f"Automatic translation has been turned off for {member.mention}."
    else:
        answer = f"{member.mention} did not have a translation language set."

    await interaction.response.send_message(answer, ephemeral=True)


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or message.guild is None:
        return

    text = message.content.strip()
    if not text:
        return

    # Collect every configured member on this server and group them by target language.
    prefix = f"{message.guild.id}:"
    language_groups = {}

    for key, language_code in preferences.items():
        if not key.startswith(prefix) or language_code not in SUPPORTED_CODES:
            continue

        member_id = key.split(":", 1)[1]
        language_groups.setdefault(language_code, []).append(member_id)

    if not language_groups:
        return

    # A small cooldown helps avoid flooding the free translation service.
    now = time.monotonic()
    user_id = message.author.id
    if now - last_translation_at.get(user_id, 0) < 2:
        return
    last_translation_at[user_id] = now

    try:
        # Detect the source language once for this original message.
        try:
            source = detect(text)
        except LangDetectException:
            return

        if source not in SUPPORTED_CODES:
            return

        source_name = LANGUAGE_NAMES.get(source, source.upper())

        # Translate once per distinct target language, not once per member.
        for target, member_ids in language_groups.items():
            if source == target:
                # Members whose language matches the original need no duplicate.
                continue

            try:
                translated, detected_source = await translate_message(text, target)
            except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError) as error:
                log.warning("Translation to %s failed: %s", target, error)
                continue

            if not translated:
                continue

            target_name = LANGUAGE_NAMES.get(target, target.upper())
            recipients = ", ".join(f"<@{member_id}>" for member_id in member_ids)
            reply = (
                f"🌐 **{source_name} → {target_name}**\n"
                f"**Для:** {recipients}\n"
                f"{translated}"
            )

            # Discord messages have a 2,000-character limit.
            parts = [
                reply[index:index + 1900]
                for index in range(0, len(reply), 1900)
            ]
            if parts:
                await message.reply(
                    parts[0],
                    mention_author=False,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                for part in parts[1:]:
                    await message.channel.send(
                        part,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )

    except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError) as error:
        log.warning("Translation failed: %s", error)
    except Exception:
        log.exception("Unexpected error while translating a message")

bot.run(TOKEN)
