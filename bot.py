import asyncio
import gc
import html
import json
import logging
import os
import random
import re
import time
import threading
import unicodedata
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks
from langdetect import DetectorFactory, LangDetectException, detect

# Make language detection results more consistent.
DetectorFactory.seed = 0

TOKEN = os.getenv("DISCORD_BOT_TOKEN") or os.getenv("DISCORD_TOKEN")
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
ARGOS_PACKAGES_DIR = DATA_DIR / "argos" / "packages"
os.environ.setdefault("ARGOS_PACKAGES_DIR", str(ARGOS_PACKAGES_DIR))
os.environ.setdefault("ARGOS_DEVICE_TYPE", "cpu")
os.environ.setdefault("ARGOS_COMPUTE_TYPE", "int8")
os.environ.setdefault("ARGOS_INTER_THREADS", "1")
os.environ.setdefault("ARGOS_INTRA_THREADS", "1")
os.environ.setdefault("ARGOS_CHUNK_TYPE", "MINISBD")
DATA_FILE = Path(os.getenv("DATA_FILE", str(DATA_DIR / "server_languages.json")))
CHANNELS_FILE = Path(os.getenv("CHANNELS_FILE", str(DATA_DIR / "translation_channels.json")))
MORNING_FILE = Path(os.getenv("MORNING_FILE", str(DATA_DIR / "morning_settings.json")))
MORNING_IMAGES_DIR = Path(__file__).resolve().parent / "morning_images"
MOSCOW_TZ = ZoneInfo("Europe/Moscow")
MYMEMORY_URL = "https://api.mymemory.translated.net/get"
MYMEMORY_EMAIL = os.getenv("MYMEMORY_EMAIL", "").strip()

LANGUAGES = {
    "Русский": "ru",
    "English": "en",
    "Deutsch": "de",
    "Français": "fr",
    "Italiano": "it",
    "Nederlands": "nl",
    "Español": "es",
    "Português": "pt",
}

SUPPORTED_CODES = set(LANGUAGES.values())
LANGUAGE_NAMES = {code: name for name, code in LANGUAGES.items()}
MORNING_GREETINGS = {
    "ru": "Доброе утро! ☀️",
    "en": "Good morning! ☀️",
    "de": "Guten Morgen! ☀️",
    "fr": "Bonjour ! ☀️",
    "it": "Buongiorno! ☀️",
    "nl": "Goedemorgen! ☀️",
    "es": "¡Buenos días! ☀️",
    "pt": "Bom dia! ☀️",
}

LANGUAGE_FLAGS = {
    "ru": "🇷🇺",
    "en": "🇬🇧",
    "de": "🇩🇪",
    "fr": "🇫🇷",
    "it": "🇮🇹",
    "nl": "🇳🇱",
    "es": "🇪🇸",
    "pt": "🇵🇹",
}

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


def load_enabled_channels():
    try:
        with CHANNELS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        log.exception("Could not read the translation channel settings")
        return {}


enabled_channels = load_enabled_channels()


def load_morning_settings():
    try:
        with MORNING_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        log.exception("Could not read morning greeting settings")
        return {}


morning_settings = load_morning_settings()
translation_semaphore = asyncio.Semaphore(3)
last_translation_at = {}
HTTP_SESSION = None
ARGOS_LOCK = threading.Lock()
ARGOS_LOADED_TRANSLATION = None
ARGOS_AVAILABLE_PACKAGES = None


def save_preferences():
    try:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = DATA_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(preferences, file, ensure_ascii=False, indent=2)
        temporary_file.replace(DATA_FILE)
    except OSError:
        log.exception("Could not save language settings")


def save_enabled_channels():
    try:
        CHANNELS_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = CHANNELS_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(enabled_channels, file, ensure_ascii=False, indent=2)
        temporary_file.replace(CHANNELS_FILE)
    except OSError:
        log.exception("Could not save translation channel settings")


def save_morning_settings():
    try:
        MORNING_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = MORNING_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(morning_settings, file, ensure_ascii=False, indent=2)
        temporary_file.replace(MORNING_FILE)
    except OSError:
        log.exception("Could not save morning greeting settings")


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


async def translate_piece(text, source, target):
    if HTTP_SESSION is None or HTTP_SESSION.closed:
        raise RuntimeError("HTTP session is not ready")

    params = {
        "q": text,
        "langpair": f"{source}|{target}",
    }
    if MYMEMORY_EMAIL:
        params["de"] = MYMEMORY_EMAIL

    async with translation_semaphore:
        async with HTTP_SESSION.get(MYMEMORY_URL, params=params) as response:
            if response.status == 429:
                raise RuntimeError("MyMemory rate limit reached")
            response.raise_for_status()
            data = await response.json(content_type=None)

    if data.get("responseStatus") != 200:
        detail = data.get("responseDetails") or "Translation service error"
        raise RuntimeError(detail)

    translated = data.get("responseData", {}).get("translatedText", "")
    return html.unescape(translated).strip()


def translate_with_argos_sync(text, source, target):
    """Use Argos only when an installed or downloadable DIRECT model exists."""
    global ARGOS_LOADED_TRANSLATION, ARGOS_AVAILABLE_PACKAGES

    with ARGOS_LOCK:
        import argostranslate.package as argos_package
        import argostranslate.translate as argos_translate

        ARGOS_PACKAGES_DIR.mkdir(parents=True, exist_ok=True)

        def get_direct_translation():
            try:
                candidate = argos_translate.get_translation_from_codes(source, target)
            except AttributeError:
                return None

            # Argos wraps installed PackageTranslation objects in CachedTranslation.
            # Accept that wrapper only when its underlying model is a direct package.
            # Reject CompositeTranslation so we never use an intermediate-language route.
            if isinstance(candidate, argos_translate.PackageTranslation):
                return candidate
            if (
                isinstance(candidate, argos_translate.CachedTranslation)
                and isinstance(
                    candidate.underlying, argos_translate.PackageTranslation
                )
            ):
                return candidate.underlying
            return None

        translation = get_direct_translation()

        if translation is None:
            log.info("Checking direct Argos model availability for %s -> %s", source, target)
            if ARGOS_AVAILABLE_PACKAGES is None:
                argos_package.update_package_index()
                ARGOS_AVAILABLE_PACKAGES = argos_package.get_available_packages()

            package = next(
                (
                    item for item in ARGOS_AVAILABLE_PACKAGES
                    if item.from_code == source and item.to_code == target
                ),
                None,
            )

            # No direct model: return None so the caller can use MyMemory.
            # Never install or use an intermediate-language route.
            if package is None:
                log.info("No direct Argos model available for %s -> %s", source, target)
                return None

            log.info("Downloading direct Argos model for %s -> %s", source, target)
            package.install()
            translation = get_direct_translation()
            if translation is None:
                raise RuntimeError(
                    f"Direct Argos model installation failed for {source} -> {target}"
                )

            log.info("Direct Argos model installed for %s -> %s", source, target)

        # Keep at most one model loaded to reduce memory use on the hosting plan.
        if (
            ARGOS_LOADED_TRANSLATION is not None
            and ARGOS_LOADED_TRANSLATION is not translation
        ):
            ARGOS_LOADED_TRANSLATION.translator = None
            gc.collect()

        ARGOS_LOADED_TRANSLATION = translation
        return translation.translate(text)


async def translate_message(text, target, source):
    try:
        translated = await asyncio.to_thread(
            translate_with_argos_sync, text, source, target
        )
        if translated is not None:
            log.info("ARGOS DIRECT: %s -> %s (translation completed)", source, target)
            return translated, source
        log.info("Argos has no direct model for %s -> %s; using MyMemory", source, target)
    except Exception as error:
        log.warning(
            "Argos direct translation %s -> %s failed; using MyMemory: %s",
            source,
            target,
            error,
        )

    chunks = split_for_mymemory(text)
    translated_chunks = []

    # Keep chunks in their original order; different target languages run concurrently.
    for chunk in chunks:
        translated_chunks.append(await translate_piece(chunk, source, target))

    translated = " ".join(part for part in translated_chunks if part).strip()
    log.info("MYMEMORY: %s -> %s (translation completed)", source, target)
    return translated, source


class PolyLizardBot(commands.Bot):
    async def setup_hook(self):
        global HTTP_SESSION
        timeout = aiohttp.ClientTimeout(total=25)
        connector = aiohttp.TCPConnector(limit=20, limit_per_host=10)
        HTTP_SESSION = aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
        )

    async def close(self):
        global HTTP_SESSION
        if HTTP_SESSION is not None and not HTTP_SESSION.closed:
            await HTTP_SESSION.close()
        await super().close()


intents = discord.Intents.default()
intents.message_content = True

bot = PolyLizardBot(command_prefix="!", intents=intents)
commands_synced = False


@tasks.loop(minutes=1)
async def morning_greetings_loop():
    now = datetime.now(MOSCOW_TZ)
    if now.hour != 9 or now.minute != 0:
        return

    today = now.date().isoformat()
    for guild_key, settings in list(morning_settings.items()):
        if not isinstance(settings, dict) or not settings.get("enabled"):
            continue
        if settings.get("last_sent_date") == today:
            continue

        channel_id = settings.get("channel_id")
        channel = bot.get_channel(int(channel_id)) if channel_id else None
        if channel is None:
            try:
                channel = await bot.fetch_channel(int(channel_id))
            except (TypeError, ValueError, discord.NotFound, discord.Forbidden, discord.HTTPException):
                log.warning("Morning greeting channel unavailable for guild %s", guild_key)
                continue

        if not isinstance(channel, discord.TextChannel):
            log.warning("Morning greeting target is not a text channel for guild %s", guild_key)
            continue

        enabled = [
            code for code in preferences.get(guild_key, [])
            if code in MORNING_GREETINGS
        ]
        language = random.choice(enabled or list(MORNING_GREETINGS))
        greeting = f"{LANGUAGE_FLAGS.get(language, '🌐')} {MORNING_GREETINGS[language]}"

        image_files = [
            path for path in MORNING_IMAGES_DIR.iterdir()
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp"}
        ] if MORNING_IMAGES_DIR.is_dir() else []

        try:
            if image_files:
                image_path = random.choice(image_files)
                await channel.send(greeting, file=discord.File(image_path))
            else:
                await channel.send(greeting)
                log.warning("No images found in %s", MORNING_IMAGES_DIR)
            settings["last_sent_date"] = today
            save_morning_settings()
        except (discord.Forbidden, discord.HTTPException, OSError):
            log.exception("Could not send morning greeting to guild %s", guild_key)


@morning_greetings_loop.before_loop
async def before_morning_greetings_loop():
    await bot.wait_until_ready()


@bot.tree.command(
    name="morning_enable",
    description="Enable daily morning greetings at 09:00 Moscow time (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def morning_enable(interaction: discord.Interaction, channel: discord.TextChannel):
    guild_key = str(interaction.guild_id)
    morning_settings[guild_key] = {
        "enabled": True,
        "channel_id": str(channel.id),
        "last_sent_date": morning_settings.get(guild_key, {}).get("last_sent_date"),
    }
    save_morning_settings()
    await interaction.response.send_message(
        f"☀️ Daily morning greetings enabled in {channel.mention}. They will be sent at 09:00 Moscow time.",
        ephemeral=True,
    )


@bot.tree.command(
    name="morning_disable",
    description="Disable daily morning greetings (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def morning_disable(interaction: discord.Interaction):
    guild_key = str(interaction.guild_id)
    settings = morning_settings.get(guild_key, {})
    settings["enabled"] = False
    morning_settings[guild_key] = settings
    save_morning_settings()
    await interaction.response.send_message("⛔ Daily morning greetings disabled.", ephemeral=True)


@bot.tree.command(
    name="morning_status",
    description="Show daily morning greeting settings (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def morning_status(interaction: discord.Interaction):
    settings = morning_settings.get(str(interaction.guild_id), {})
    if settings.get("enabled"):
        channel_text = f"<#{settings.get('channel_id')}>" if settings.get("channel_id") else "channel not set"
        answer = f"☀️ Morning greetings: enabled\nChannel: {channel_text}\nTime: 09:00 Europe/Moscow"
    else:
        answer = "Morning greetings are disabled. Use /morning_enable to enable them."
    await interaction.response.send_message(answer, ephemeral=True)


@bot.event
async def on_ready():
    global commands_synced

    if not commands_synced:
        await bot.tree.sync()
        commands_synced = True

    if not morning_greetings_loop.is_running():
        morning_greetings_loop.start()

    log.info("PolyLizard is online as %s", bot.user)


@bot.tree.command(
    name="translation_enable",
    description="Enable a translation language for the whole server (admins only)",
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
async def translation_enable(
    interaction: discord.Interaction,
    language: app_commands.Choice[str],
):
    guild_key = str(interaction.guild_id)
    enabled = set(preferences.get(guild_key, []))
    if language.value in enabled:
        answer = f"Translation into **{language.name}** is already enabled."
    else:
        enabled.add(language.value)
        preferences[guild_key] = sorted(enabled)
        save_preferences()
        answer = f"✅ Translation into **{language.name}** enabled for the whole server."
    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="translation_disable",
    description="Disable a translation language for the whole server (admins only)",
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
async def translation_disable(
    interaction: discord.Interaction,
    language: app_commands.Choice[str],
):
    guild_key = str(interaction.guild_id)
    enabled = set(preferences.get(guild_key, []))
    if language.value not in enabled:
        answer = f"Translation into **{language.name}** is already disabled."
    else:
        enabled.remove(language.value)
        preferences[guild_key] = sorted(enabled)
        save_preferences()
        answer = f"⛔ Translation into **{language.name}** disabled for the whole server."
    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="translation_languages",
    description="Show enabled translation languages for this server (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def translation_languages(interaction: discord.Interaction):
    enabled = [
        code for code in preferences.get(str(interaction.guild_id), [])
        if code in SUPPORTED_CODES
    ]
    if not enabled:
        answer = "No translation languages are enabled. Use /translation_enable."
    else:
        flags = " ".join(LANGUAGE_FLAGS[code] for code in sorted(enabled))
        names = ", ".join(LANGUAGE_NAMES[code] for code in sorted(enabled))
        answer = f"🌐 **Enabled for this server:** {flags}\n{names}"
    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="translation_channel_enable",
    description="Enable translations in a server channel (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def translation_channel_enable(
    interaction: discord.Interaction,
    channel: discord.TextChannel,
):
    guild_key = str(interaction.guild_id)
    channels = set(enabled_channels.get(guild_key, []))
    channel_id = str(channel.id)
    if channel_id in channels:
        answer = f"Translations are already enabled in {channel.mention}."
    else:
        channels.add(channel_id)
        enabled_channels[guild_key] = sorted(channels)
        save_enabled_channels()
        answer = f"✅ Translations enabled in {channel.mention}."
    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="translation_channel_disable",
    description="Disable translations in a server channel (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def translation_channel_disable(
    interaction: discord.Interaction,
    channel: discord.TextChannel,
):
    guild_key = str(interaction.guild_id)
    channels = set(enabled_channels.get(guild_key, []))
    channel_id = str(channel.id)
    if channel_id not in channels:
        answer = f"Translations are already disabled in {channel.mention}."
    else:
        channels.remove(channel_id)
        enabled_channels[guild_key] = sorted(channels)
        save_enabled_channels()
        answer = f"⛔ Translations disabled in {channel.mention}."
    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="translation_channels",
    description="List channels where translations are enabled (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def translation_channels(interaction: discord.Interaction):
    channels = enabled_channels.get(str(interaction.guild_id), [])
    if not channels:
        answer = "No translation channels are enabled. Use /translation_channel_enable."
    else:
        mentions = [f"<#{channel_id}>" for channel_id in channels]
        answer = "🌐 **Translation is enabled in:**\n" + "\n".join(mentions)
    await interaction.response.send_message(
        answer,
        ephemeral=True,
        allowed_mentions=discord.AllowedMentions.none(),
    )


def is_emoji_only(text: str) -> bool:
    """Return True when a message contains only Unicode or custom Discord emoji."""
    # Discord represents custom emoji in message.content as <:name:id> or <a:name:id>.
    text = re.sub(r"<a?:[A-Za-z0-9_]{2,32}:\\d{17,20}>", "", text).strip()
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
            if next_index < len(text) and text[next_index] == "\\ufe0f":
                next_index += 1
            if next_index < len(text) and text[next_index] == "\\u20e3":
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


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or message.guild is None:
        return

    text = message.content.strip()
    if not text or is_emoji_only(text):
        return

    # Translation languages are enabled once for the entire server.
    target_languages = {
        code for code in preferences.get(str(message.guild.id), [])
        if code in SUPPORTED_CODES
    }

    if not target_languages:
        return

    # Only translate messages in channels explicitly enabled by an administrator.
    allowed_channel_ids = enabled_channels.get(str(message.guild.id), [])
    if str(message.channel.id) not in allowed_channel_ids:
        return

    # A small cooldown helps avoid flooding the free translation service.
    now = time.monotonic()
    user_id = message.author.id
    if now - last_translation_at.get(user_id, 0) < 2:
        return
    last_translation_at[user_id] = now

    try:
        try:
            source = detect(text)
        except LangDetectException:
            return

        if source not in SUPPORTED_CODES:
            return

        # Translate into different languages concurrently.
        async def translate_target(target):
            try:
                translated, _ = await translate_message(text, target, source)
                return target, translated
            except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError) as error:
                log.warning("Translation to %s failed: %s", target, error)
                return target, None
            except Exception:
                log.exception("Unexpected translation error for %s", target)
                return target, None

        targets = [target for target in sorted(target_languages) if target != source]
        results = await asyncio.gather(
            *(translate_target(target) for target in targets)
        )

        # Split all successful translations into Discord-sized messages.
        translation_blocks = []

        for target, translated in results:
            if translated:
                prefix = f"-# {LANGUAGE_FLAGS.get(target, '🌐')} "
                max_text_length = 1900 - len(prefix)
                remaining = translated.strip()

                while remaining:
                    if len(remaining) <= max_text_length:
                        piece = remaining
                        remaining = ""
                    else:
                        split_at = remaining.rfind(" ", 0, max_text_length + 1)
                        if split_at <= 0:
                            split_at = max_text_length
                        piece = remaining[:split_at].rstrip()
                        remaining = remaining[split_at:].lstrip()

                    if piece:
                        translation_blocks.append(prefix + piece)

        if not translation_blocks:
            return

        # Pack whole translation lines into messages under Discord's 2,000-char limit.
        message_chunks = []
        current_chunk = ""

        for block in translation_blocks:
            candidate = f"{current_chunk}\n{block}" if current_chunk else block
            if len(candidate) <= 1900:
                current_chunk = candidate
            else:
                if current_chunk:
                    message_chunks.append(current_chunk)
                current_chunk = block

        if current_chunk:
            message_chunks.append(current_chunk)

        # Reply to the original message once, then send any remaining parts normally.
        await message.reply(
            message_chunks[0],
            mention_author=False,
            allowed_mentions=discord.AllowedMentions.none(),
        )

        for chunk in message_chunks[1:]:
            await message.channel.send(
                chunk,
                allowed_mentions=discord.AllowedMentions.none(),
            )

    except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError) as error:
        log.warning("Translation failed: %s", error)
    except Exception:
        log.exception("Unexpected error while translating a message")

bot.run(TOKEN)
