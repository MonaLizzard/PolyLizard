import asyncio
import html
import hashlib
import io
import json
import logging
import os
import random
import re
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks
from language_detection import detect_source_language
from json_storage import read_json_dict, write_json_atomic
from message_utils import (
    is_emoji_only,
    is_single_link,
    protect_discord_markup,
    restore_discord_markup,
)
from translation_cache_utils import get_cached_translation, make_translation_cache_key
from glossary_utils import apply_glossary, restore_glossary
from translation_pipeline import translate_message
from translation_text_utils import (
    build_translation_embed_pages,
    emoji_token_end,
    is_suspicious_translation,
    split_for_mymemory,
    split_for_yandex,
)
from googletrans import Translator as GoogleTranslator
from googletrans import RateLimitError as GoogleRateLimitError
from ai_assistant import ai_assistant
from video_generator import VideoGenerationError, generate_video
from welcome_utils import build_welcome_translations
from game_utils import resolve_rock_paper_scissors, apply_tic_tac_toe_move
from activity_points_utils import (
    qualifies_for_activity_points,
    qualifies_for_video_channel,
    award_activity_points,
    catnip_plant_emojis,
    get_daily_task_matches,
    claim_daily_task,
    DAILY_TASKS,
)


TOKEN = os.getenv("DISCORD_BOT_TOKEN") or os.getenv("DISCORD_TOKEN")
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
DATA_FILE = Path(os.getenv("DATA_FILE", str(DATA_DIR / "server_languages.json")))
CHANNELS_FILE = Path(os.getenv("CHANNELS_FILE", str(DATA_DIR / "translation_channels.json")))
MORNING_FILE = Path(os.getenv("MORNING_FILE", str(DATA_DIR / "morning_settings.json")))
COMMUNITY_FILE = Path(os.getenv("COMMUNITY_FILE", str(DATA_DIR / "community_settings.json")))
TRANSLATION_CACHE_FILE = Path(
    os.getenv("TRANSLATION_CACHE_FILE", str(DATA_DIR / "translation_cache.json"))
)
TRANSLATION_MESSAGES_FILE = Path(
    os.getenv("TRANSLATION_MESSAGES_FILE", str(DATA_DIR / "translation_messages.json"))
)
GLOSSARY_FILE = Path(os.getenv("GLOSSARY_FILE", str(DATA_DIR / "glossary.json")))
ACTIVITY_POINTS_FILE = Path(
    os.getenv("ACTIVITY_POINTS_FILE", str(DATA_DIR / "activity_points.json"))
)
ACTIVITY_GUILD_ID = 1509541128796508244
ACTIVITY_SOURCE_CHANNEL_IDS = {
    1509866658611597452,
    1509866622779920484,
    1512508044200906883,
}
ACTIVITY_LOG_CHANNEL_ID = 1509541130193342577
ACTIVITY_POINTS_PER_POST = 1
GAMES_GUILD_ID = ACTIVITY_GUILD_ID
GAMES_ANNOUNCEMENT_CHANNEL_ID = ACTIVITY_LOG_CHANNEL_ID
GAMES_STATE_FILE = DATA_DIR / "games_state.json"
GAME_CHANNEL_NAMES = {
    "rock_paper_scissors": ("rock-paper-scissors", "Play Rock, Paper, Scissors with other members."),
    "tic_tac_toe": ("tic-tac-toe", "Challenge another member to Tic-Tac-Toe."),
    "gecko_hunt": ("gecko-hunt", "Catch the gecko when it appears!"),
    "viral_video": ("viral-video", "Share viral videos and earn Catnip."),
}
GECKO_HUNT_INTERVAL_MIN = 40 * 60
GECKO_HUNT_INTERVAL_MAX = 2 * 60 * 60

def random_gecko_hunt_interval():
    return random.randint(GECKO_HUNT_INTERVAL_MIN, GECKO_HUNT_INTERVAL_MAX)
GECKO_HUNT_DURATION = 5 * 60
GECKO_HUNT_REWARD = 5
GECKO_HUNT_BIG_REWARD = 10
GECKO_HUNT_BIG_CHANCE = 0.20
GECKO_HUNT_SANTA_REWARD = 20
GECKO_HUNT_SANTA_CHANCE = 0.05
GECKO_HUNT_CRAZY_INTERVAL = 3 * 60 * 60
GECKO_HUNT_CRAZY_DURATION = 15
GECKO_HUNT_CRAZY_REWARD = 7
TRANSLATION_CACHE_TTL = 30 * 24 * 60 * 60  # 30 days
TRANSLATION_CACHE_MAX_ENTRIES = 5000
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

LANGUAGE_EMBED_COLORS = {
    "de": 0x1E90FF,
    "fr": 0x0055A4,
    "it": 0x009246,
    "nl": 0xF28C28,
    "ru": 0xD52B1E,
    "es": 0xAA151B,
    "pt": 0x006600,
    "en": 0x5865F2,
}

# Keywords that trigger a heart reaction. Covers the languages currently supported by PolyLizard.
HEART_KEYWORD_PATTERN = re.compile(
    r"(?<!\w)(?:"
    r"ящер\w*|ящериц\w*|переводчик\w*|переводит\w*|переводить|перевожу|"
    r"lizard\w*|translator\w*|translat(?:e|es|ed|ing|or|ors|ion)|"
    r"eidechse\w*|übersetzer\w*|übersetzt|übersetzen|"
    r"lézard\w*|traducteur\w*|traduit|traduire|"
    r"lucertol\w*|traduttor\w*|traduce|tradurre|"
    r"hagedis\w*|vertaler\w*|vertaalt|vertalen|"
    r"lagart\w*|traductor\w*|traduz\w*|"
    r"ящір\w*|перекладач\w*|перекладає|"
    r"jaszczurk\w*|tłumacz\w*|tłumaczy|"
    r"ödla\w*|översättare\w*|översätter|"
    r"øgle\w*|oversetter\w*|"
    r"lisko\w*|kääntäjä\w*|kääntää|"
    r"kertenkele\w*|çevirmen\w*|çeviriyor|"
    r"蜥蜴|翻译员|翻译|トカゲ|翻訳者|翻訳|도마뱀|번역가|번역"
    r")(?!\w)",
    re.IGNORECASE,
)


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
    return read_json_dict(
        DATA_FILE, log, "Could not read the language settings file"
    )


preferences = load_preferences()


def load_enabled_channels():
    return read_json_dict(
        CHANNELS_FILE, log, "Could not read the translation channel settings"
    )


enabled_channels = load_enabled_channels()


def load_morning_settings():
    return read_json_dict(
        MORNING_FILE, log, "Could not read morning greeting settings"
    )


morning_settings = load_morning_settings()


def load_community_settings():
    return read_json_dict(
        COMMUNITY_FILE, log, "Could not read community activity settings"
    )


community_settings = load_community_settings()

games_state = read_json_dict(
    GAMES_STATE_FILE, log, "Could not read games state"
)
if not isinstance(games_state.get("channels"), dict):
    games_state["channels"] = {}
if not isinstance(games_state.get("gecko_hunt"), dict):
    games_state["gecko_hunt"] = {}
if not isinstance(games_state.get("lobby_messages"), dict):
    games_state["lobby_messages"] = {}
if not isinstance(games_state.get("gecko_collection"), dict):
    games_state["gecko_collection"] = {}


GECKO_COLLECTION_TYPES = {
    "normal": {"name": "Common Gecko", "emoji": "🦎", "rarity": "Common", "reward": GECKO_HUNT_REWARD},
    "big": {"name": "Big Gecko", "emoji": "🦎", "rarity": "Rare", "reward": GECKO_HUNT_BIG_REWARD},
    "crazy": {"name": "Crazy Gecko", "emoji": "🤪", "rarity": "Special", "reward": GECKO_HUNT_CRAZY_REWARD},
    "santa": {"name": "Santa Gecko", "emoji": "🎅", "rarity": "Festive", "reward": GECKO_HUNT_SANTA_REWARD},
    "crystal": {"name": "Crystal Gecko", "emoji": "💎", "rarity": "Rare", "reward": 5},
    "golden": {"name": "Golden Gecko", "emoji": "🪙", "rarity": "Epic", "reward": 5},
    "ghost": {"name": "Ghost Gecko", "emoji": "👻", "rarity": "Rare", "reward": 5},
    "fire": {"name": "Fire Gecko", "emoji": "🔥", "rarity": "Uncommon", "reward": 5},
    "forest": {"name": "Forest Gecko", "emoji": "🌿", "rarity": "Uncommon", "reward": 5},
    "magic": {"name": "Magic Gecko", "emoji": "🔮", "rarity": "Epic", "reward": 5},
    "ice": {"name": "Ice Gecko", "emoji": "❄️", "rarity": "Uncommon", "reward": 5},
    "pirate": {"name": "Pirate Gecko", "emoji": "🏴‍☠️", "rarity": "Rare", "reward": 5},
    "cosmic": {"name": "Cosmic Gecko", "emoji": "🌌", "rarity": "Legendary", "reward": 5},
    "rainbow": {"name": "Rainbow Gecko", "emoji": "🌈", "rarity": "Legendary", "reward": 5},
    "vampire": {"name": "Vampire Gecko", "emoji": "🧛", "rarity": "Epic", "reward": 5},
    "wizard": {"name": "Wizard Gecko", "emoji": "🧙", "rarity": "Epic", "reward": 5},
    "ninja": {"name": "Ninja Gecko", "emoji": "🥷", "rarity": "Rare", "reward": 5},
    "robot": {"name": "Robot Gecko", "emoji": "🤖", "rarity": "Rare", "reward": 5},
    "dragon": {"name": "Dragon Gecko", "emoji": "🐉", "rarity": "Legendary", "reward": 5},
    "lucky": {"name": "Lucky Gecko", "emoji": "🍀", "rarity": "Uncommon", "reward": 5},
    "bee": {"name": "Bee Gecko", "emoji": "🐝", "rarity": "Uncommon", "reward": 5},
    "pumpkin": {"name": "Pumpkin Gecko", "emoji": "🎃", "rarity": "Uncommon", "reward": 5},
    "sea": {"name": "Sea Gecko", "emoji": "🧜", "rarity": "Rare", "reward": 5},
    "royal": {"name": "Royal Gecko", "emoji": "👑", "rarity": "Legendary", "reward": 5},
    "prehistoric": {"name": "Prehistoric Gecko", "emoji": "🦖", "rarity": "Epic", "reward": 5},
    "mushroom": {"name": "Mushroom Gecko", "emoji": "🍄", "rarity": "Uncommon", "reward": 5},
    "gentleman": {"name": "Gentleman Gecko", "emoji": "🎩", "rarity": "Rare", "reward": 5},
    "night": {"name": "Night Gecko", "emoji": "🦇", "rarity": "Rare", "reward": 5},
    "skeleton": {"name": "Skeleton Gecko", "emoji": "💀", "rarity": "Epic", "reward": 5},
    "bat": {"name": "Bat Gecko", "emoji": "🦇", "rarity": "Unique", "reward": 5},
    "white": {"name": "White Gecko", "emoji": "🤍", "rarity": "Unique", "reward": 5},
    "fluffy": {"name": "Fluffy Gecko", "emoji": "🧸", "rarity": "Unique", "reward": 5},
    "pink": {"name": "Pink Gecko", "emoji": "🌸", "rarity": "Unique", "reward": 5},
    "polar_star": {"name": "Polar Star Gecko", "emoji": "🌟", "rarity": "Unique", "reward": 5},
    "shadow_lord": {"name": "Shadow Lord Gecko", "emoji": "🌑", "rarity": "Unique", "reward": 5},
    "cosmic_wanderer": {"name": "Cosmic Wanderer Gecko", "emoji": "🌌", "rarity": "Unique", "reward": 5},
    "punk": {"name": "Punk Gecko", "emoji": "🤘", "rarity": "Unique", "reward": 5},
    "love": {"name": "Love Gecko", "emoji": "💗", "rarity": "Unique", "reward": 5},
    "black": {"name": "Black Gecko", "emoji": "⚫", "rarity": "Unique", "reward": 5},
    "phoenix": {"name": "Phoenix Gecko", "emoji": "🔥", "rarity": "Unique", "reward": 5},
    "detective": {"name": "Detective Gecko", "emoji": "🕵️", "rarity": "Unique", "reward": 5},
}
GECKO_UNIQUE_TYPE_KEYS = (
    "bat", "white", "fluffy", "pink", "polar_star", "shadow_lord",
    "cosmic_wanderer", "punk", "love", "black", "phoenix", "detective",
)
GECKO_NEW_TYPE_KEYS = tuple(
    key for key in GECKO_COLLECTION_TYPES
    if key not in {"normal", "big", "crazy", "santa"}
    and key not in GECKO_UNIQUE_TYPE_KEYS
)

GECKO_EVOLUTION_FORMS = {
    "normal": ("Emerald Gecko", "Nature Guardian"),
    "big": ("Colossal Gecko", "Titan Gecko"),
    "crazy": ("Mad Gecko", "Chaos Gecko"),
    "santa": ("Winter Santa", "Christmas Guardian"),
    "crystal": ("Diamond Gecko", "Crystal Emperor"),
    "golden": ("Golden King", "Midas Gecko"),
    "ghost": ("Phantom Gecko", "Spirit Guardian"),
    "fire": ("Flame Gecko", "Inferno Dragon"),
    "forest": ("Ancient Forest Gecko", "Forest Guardian"),
    "magic": ("Enchanted Gecko", "Arcane Master"),
    "ice": ("Frost Gecko", "Eternal Frost"),
    "pirate": ("Captain Gecko", "Pirate Legend"),
    "cosmic": ("Nebula Gecko", "Cosmic Overlord"),
    "rainbow": ("Prism Gecko", "Rainbow Phoenix"),
    "vampire": ("Vampire Lord", "Lord of Darkness"),
    "wizard": ("Archwizard Gecko", "Supreme Sorcerer"),
    "ninja": ("Shadow Ninja", "Shadow Master"),
    "robot": ("Cyber Gecko", "Cyber Overlord"),
    "dragon": ("Elder Dragon", "Dragon Emperor"),
    "lucky": ("Fortune Gecko", "Luck Deity"),
    "bee": ("Honey Guardian", "Queen Bee Gecko"),
    "pumpkin": ("Pumpkin Knight", "Pumpkin King"),
    "sea": ("Ocean Guardian", "Poseidon Gecko"),
    "royal": ("Royal Monarch", "Imperial Gecko"),
    "prehistoric": ("Ancient Gecko", "Jurassic Titan"),
    "mushroom": ("Mushroom Guardian", "Mycelium Lord"),
    "gentleman": ("Aristocrat Gecko", "Grand Duke Gecko"),
    "night": ("Night Stalker", "Eclipse Gecko"),
    "skeleton": ("Bone Guardian", "Lich Gecko"),
    "bat": ("Batwing Gecko", "Nocturnal Guardian"),
    "white": ("Snowfall Gecko", "Winter Spirit"),
    "fluffy": ("Fluffball Gecko", "Cloud Guardian"),
    "pink": ("Rose Gecko", "Blossom Guardian"),
    "polar_star": ("Aurora Gecko", "Northern Light Guardian"),
    "shadow_lord": ("Shadow Emperor", "Eternal Night"),
    "cosmic_wanderer": ("Nebula Wanderer", "Universe Guardian"),
    "punk": ("Rebel Gecko", "Punk Legend"),
    "love": ("Cupid Gecko", "Heart Guardian"),
    "black": ("Obsidian Gecko", "Midnight Guardian"),
    "phoenix": ("Flame Phoenix", "Eternal Phoenix"),
    "detective": ("Master Detective", "Legendary Detective"),
}


def ensure_gecko_evolution_inventory(user_data):
    """Create persistent stage inventory without losing legacy collection counts."""
    inventory = user_data.get("evolution_inventory")
    if not isinstance(inventory, dict):
        inventory = {}
        user_data["evolution_inventory"] = inventory
    if not user_data.get("evolution_inventory_initialized"):
        for gecko_type, count in user_data.get("geckos", {}).items():
            if gecko_type in GECKO_COLLECTION_TYPES:
                inventory[gecko_type] = {"1": max(0, int(count)), "2": 0, "3": 0}
        user_data["evolution_inventory_initialized"] = True
    for gecko_type in GECKO_COLLECTION_TYPES:
        stages = inventory.setdefault(gecko_type, {})
        for stage in ("1", "2", "3"):
            try:
                stages[stage] = max(0, int(stages.get(stage, 0)))
            except (TypeError, ValueError):
                stages[stage] = 0
    return inventory




def record_gecko_collection_catch(guild_id, user_id, gecko_type, caught_at, started_at=None):
    guild_data = games_state["gecko_collection"].setdefault(str(guild_id), {})
    user_data = guild_data.setdefault(str(user_id), {
        "total": 0, "geckos": {}, "first_caught_at": caught_at,
    })
    previous_achievements = set(user_data.get("achievements", []))
    inventory = ensure_gecko_evolution_inventory(user_data)
    user_data["total"] = int(user_data.get("total", 0)) + 1
    user_data.setdefault("geckos", {})
    user_data["geckos"][gecko_type] = int(user_data["geckos"].get(gecko_type, 0)) + 1
    inventory[gecko_type]["1"] = int(inventory[gecko_type].get("1", 0)) + 1
    if gecko_type in GECKO_UNIQUE_TYPE_KEYS:
        unique_caught = games_state.setdefault("unique_geckos_caught", [])
        if gecko_type not in unique_caught:
            unique_caught.append(gecko_type)
    user_data.setdefault("first_caught_at", caught_at)
    user_data["last_caught_at"] = caught_at

    local_now = datetime.fromtimestamp(float(caught_at), MOSCOW_TZ)
    catch_date = local_now.date().isoformat()
    catch_dates = user_data.setdefault("catch_dates", [])
    if catch_date not in catch_dates:
        catch_dates.append(catch_date)
    catch_dates[:] = sorted(set(catch_dates))[-365:]

    caught_types = {key for key, count in user_data["geckos"].items() if int(count) > 0}
    rare_types = {key for key in caught_types if GECKO_COLLECTION_TYPES.get(key, {}).get("rarity") == "Rare"}
    epic_types = {key for key in caught_types if GECKO_COLLECTION_TYPES.get(key, {}).get("rarity") == "Epic"}
    legendary_types = {key for key in caught_types if GECKO_COLLECTION_TYPES.get(key, {}).get("rarity") == "Legendary"}

    consecutive_days = 0
    if catch_dates:
        from datetime import date, timedelta
        expected = date.fromisoformat(catch_dates[-1])
        for saved_day in reversed(catch_dates):
            current_day = date.fromisoformat(saved_day)
            if current_day != expected:
                break
            consecutive_days += 1
            expected -= timedelta(days=1)

    achievements = set(previous_achievements)
    total = int(user_data["total"])
    counts = user_data["geckos"]
    if total >= 1: achievements.add("first_catch")
    if total >= 10: achievements.add("collector_10")
    if total >= 50: achievements.add("hunter_50")
    if total >= 100: achievements.add("master_100")
    if total >= 250: achievements.add("count_250")
    if total >= 500: achievements.add("count_500")
    if total >= 1000: achievements.add("count_1000")
    if len(caught_types) >= 5: achievements.add("collection_5")
    if len(caught_types) >= 10: achievements.add("collection_10")
    if len(rare_types) >= 5: achievements.add("rare_collector")
    if len(epic_types) >= 5: achievements.add("epic_collector")
    if len(legendary_types) >= 3: achievements.add("legendary_collector")
    if set(GECKO_COLLECTION_TYPES).issubset(caught_types):
        achievements.add("full_set")
    if all(int(counts.get(key, 0)) >= 3 for key in GECKO_COLLECTION_TYPES):
        achievements.add("perfect_collection")
    if "santa" in caught_types: achievements.add("santa_caught")
    if "crazy" in caught_types: achievements.add("crazy_caught")
    for gecko_key in ("lucky", "dragon", "ghost", "vampire", "prehistoric", "gentleman", "rainbow"):
        if gecko_key in caught_types:
            achievements.add(f"{gecko_key}_discovered")
    if int(counts.get("lucky", 0)) >= 5: achievements.add("super_lucky")
    if int(counts.get("dragon", 0)) >= 10: achievements.add("dragon_master")
    rare_catch_total = sum(int(counts.get(key, 0)) for key, details in GECKO_COLLECTION_TYPES.items() if details["rarity"] == "Rare")
    if rare_catch_total >= 5: achievements.add("mystery_hunter")
    if started_at is not None and float(caught_at) - float(started_at) <= 60:
        achievements.add("quick_catch")
    if local_now.hour >= 22 or local_now.hour < 5: achievements.add("night_hunter")
    if 5 <= local_now.hour < 9: achievements.add("early_bird")
    if consecutive_days >= 7: achievements.add("dedicated_7_days")
    if len(catch_dates) >= 30: achievements.add("veteran_30_days")

    user_data["achievements"] = sorted(achievements)
    user_data["new_achievements"] = sorted(achievements - previous_achievements)
    return user_data

def save_games_state():
    write_json_atomic(
        GAMES_STATE_FILE, games_state, log, "Could not save games state", indent=2
    )


activity_points_data = read_json_dict(
    ACTIVITY_POINTS_FILE, log, "Could not read activity points"
)
if not isinstance(activity_points_data.get("points"), dict):
    activity_points_data["points"] = {}
if not isinstance(activity_points_data.get("processed_messages"), list):
    activity_points_data["processed_messages"] = []
if not isinstance(activity_points_data.get("history"), list):
    activity_points_data["history"] = []
if not isinstance(activity_points_data.get("daily_tasks"), dict):
    activity_points_data["daily_tasks"] = {}


def save_activity_points():
    write_json_atomic(
        ACTIVITY_POINTS_FILE,
        activity_points_data,
        log,
        "Could not save activity points",
        indent=2,
    )


async def process_activity_points(message: discord.Message):
    """Award one point for qualifying posts in the configured community channels."""
    if (
        message.guild is None
        or message.guild.id != ACTIVITY_GUILD_ID
        or (
            message.channel.id not in ACTIVITY_SOURCE_CHANNEL_IDS
            and message.channel.name != "viral-video"
        )
        or message.author.bot
        or message.webhook_id is not None
    ):
        return

    is_viral_video_channel = message.channel.name == "viral-video"
    qualifies = (
        qualifies_for_video_channel(message.content, message.attachments)
        if is_viral_video_channel
        else qualifies_for_activity_points(message.content, message.attachments)
    )
    if not qualifies:
        return

    points_added = award_activity_points(
        activity_points_data,
        message.guild.id,
        message.author.id,
        message.id,
        points=ACTIVITY_POINTS_PER_POST,
        reason="media_post",
        source_channel_id=message.channel.id,
    )
    if not points_added:
        return

    day_key = datetime.now(ZoneInfo("Europe/Moscow")).date().isoformat()
    task_bonuses = []
    for task_key in get_daily_task_matches(message.content, message.attachments):
        bonus = claim_daily_task(
            activity_points_data, message.guild.id, message.author.id,
            task_key, day_key, source_channel_id=message.channel.id,
        )
        if bonus:
            task_bonuses.append((task_key, bonus))

    save_activity_points()
    total = activity_points_data["points"][str(message.guild.id)][str(message.author.id)]

    try:
        member_name = discord.utils.escape_markdown(message.author.display_name)
        await message.author.send(
            f"🐾 **{member_name}** shared a post in <#{message.channel.id}>.",
            allowed_mentions=discord.AllowedMentions.none(),
        )
        log.info(
            "ACTIVITY POINTS AWARDED: guild=%s user=%s message=%s total=%s",
            message.guild.id,
            message.author.id,
            message.id,
            total,
        )
    except discord.Forbidden:
        log.warning(
            "Catnip was awarded but the private notification could not be sent: "
            "user=%s message=%s (DMs may be disabled)",
            message.author.id,
            message.id,
        )
    except discord.HTTPException:
        log.exception("Could not send private Catnip notice for message %s", message.id)




def load_translation_cache():
    """Load unexpired translations from persistent JSON storage."""
    try:
        with TRANSLATION_CACHE_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            return {}

        now = time.time()
        return {
            key: item
            for key, item in data.items()
            if isinstance(item, dict)
            and isinstance(item.get("translation"), str)
            and isinstance(item.get("created_at"), (int, float))
            and 0 <= now - item["created_at"] < TRANSLATION_CACHE_TTL
        }
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        log.exception("Could not read translation cache")
        return {}


translation_cache = load_translation_cache()


def load_translation_messages():
    try:
        with TRANSLATION_MESSAGES_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            return {}
        return {
            str(message_id): [int(item) for item in message_ids]
            for message_id, message_ids in data.items()
            if isinstance(message_ids, list)
        }
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError, TypeError, ValueError):
        log.exception("Could not read translation message map")
        return {}


translation_messages = load_translation_messages()


def load_glossary():
    """Load per-server terminology entries from persistent JSON storage."""
    try:
        with GLOSSARY_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            return {}
        cleaned = {}
        for guild_id, entries in data.items():
            if not isinstance(entries, list):
                continue
            cleaned[str(guild_id)] = [
                {
                    "source_language": item["source_language"],
                    "target_language": item["target_language"],
                    "term": item["term"],
                    "translation": item["translation"],
                }
                for item in entries
                if isinstance(item, dict)
                and item.get("source_language") in SUPPORTED_CODES
                and item.get("target_language") in SUPPORTED_CODES
                and isinstance(item.get("term"), str)
                and item.get("term", "").strip()
                and isinstance(item.get("translation"), str)
                and item.get("translation", "").strip()
            ]
        return cleaned
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError, TypeError, KeyError):
        log.exception("Could not read glossary")
        return {}


glossary = load_glossary()


def save_glossary():
    write_json_atomic(GLOSSARY_FILE, glossary, log, "Could not save glossary", indent=2)



def save_translation_messages():
    write_json_atomic(
        TRANSLATION_MESSAGES_FILE, translation_messages, log,
        "Could not save translation message map"
    )



async def remove_translation_messages(original_message_id, channel):
    message_ids = translation_messages.pop(str(original_message_id), [])
    save_translation_messages()
    for message_id in message_ids:
        try:
            translated_message = await channel.fetch_message(message_id)
            await translated_message.delete()
        except discord.NotFound:
            continue
        except (discord.Forbidden, discord.HTTPException):
            log.exception(
                "Could not remove translated message %s for original %s",
                message_id,
                original_message_id,
            )


cache_lock = asyncio.Lock()
translation_semaphore = asyncio.Semaphore(3)
last_translation_at = {}
HTTP_SESSION = None
GOOGLE_TRANSLATOR = None
YANDEX_URL = "https://api.browser.yandex.com/instaserp/translate"
YANDEX_LOCK = asyncio.Lock()
YANDEX_LAST_REQUEST_AT = 0.0
YANDEX_COOLDOWN_UNTIL = 0.0
try:
    YANDEX_MIN_REQUEST_INTERVAL = max(
        0.1, min(5.0, float(os.getenv("YANDEX_MIN_REQUEST_INTERVAL", "0.25")))
    )
except (TypeError, ValueError):
    YANDEX_MIN_REQUEST_INTERVAL = 0.25
try:
    YANDEX_COOLDOWN_SECONDS = max(
        10.0, min(600.0, float(os.getenv("YANDEX_COOLDOWN_SECONDS", "60")))
    )
except (TypeError, ValueError):
    YANDEX_COOLDOWN_SECONDS = 60.0

def save_preferences():
    write_json_atomic(DATA_FILE, preferences, log, "Could not save language settings", indent=2)



def save_enabled_channels():
    write_json_atomic(
        CHANNELS_FILE, enabled_channels, log,
        "Could not save translation channel settings", indent=2
    )



def save_morning_settings():
    write_json_atomic(
        MORNING_FILE, morning_settings, log,
        "Could not save morning greeting settings", indent=2
    )







def save_translation_cache():
    """Persist cache atomically so a restart does not erase it."""
    write_json_atomic(
        TRANSLATION_CACHE_FILE, translation_cache, log,
        "Could not save translation cache", separators=(",", ":"),
    )



def set_cached_translation(key, translated):
    translation_cache[key] = {
        "translation": translated,
        "created_at": time.time(),
    }

    if len(translation_cache) > TRANSLATION_CACHE_MAX_ENTRIES:
        oldest_keys = sorted(
            translation_cache,
            key=lambda cache_key: translation_cache[cache_key]["created_at"],
        )
        for old_key in oldest_keys[:len(translation_cache) - TRANSLATION_CACHE_MAX_ENTRIES]:
            translation_cache.pop(old_key, None)

    save_translation_cache()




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
        timeout = aiohttp.ClientTimeout(total=10, connect=4, sock_read=8)
        async with HTTP_SESSION.get(
            MYMEMORY_URL, params=params, timeout=timeout
        ) as response:
            if response.status == 429:
                raise RuntimeError("MyMemory rate limit reached")
            response.raise_for_status()
            data = await response.json(content_type=None)

    if data.get("responseStatus") != 200:
        detail = data.get("responseDetails") or "Translation service error"
        raise RuntimeError(detail)

    translated = data.get("responseData", {}).get("translatedText", "")
    return html.unescape(translated).strip()




async def translate_yandex_piece(text, target):
    """Use Yandex's unofficial browser endpoint with pacing and rate-limit cooldown."""
    global YANDEX_LAST_REQUEST_AT, YANDEX_COOLDOWN_UNTIL

    if HTTP_SESSION is None or HTTP_SESSION.closed:
        raise RuntimeError("HTTP session is not ready")

    form = {
        "text": text,
        "brandID": "int",
        "statLang": target,
        "targetLang": "auto",
        "locale": target,
        "clid": "2270494",
        "disable": "serp",
        "use_llm_srv": "0",
    }
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
    }

    # Avoid a slow queue when Yandex has rate-limited this unofficial endpoint.
    if time.monotonic() < YANDEX_COOLDOWN_UNTIL:
        raise RuntimeError("Yandex temporarily paused after a rate limit")

    async with YANDEX_LOCK:
        now = time.monotonic()
        if now < YANDEX_COOLDOWN_UNTIL:
            raise RuntimeError("Yandex temporarily paused after a rate limit")

        wait_for = YANDEX_MIN_REQUEST_INTERVAL - (now - YANDEX_LAST_REQUEST_AT)
        if wait_for > 0:
            await asyncio.sleep(wait_for)
        YANDEX_LAST_REQUEST_AT = time.monotonic()

        timeout = aiohttp.ClientTimeout(total=10, connect=4, sock_read=8)
        async with HTTP_SESSION.post(
            YANDEX_URL,
            data=form,
            headers=headers,
            allow_redirects=False,
            timeout=timeout,
        ) as response:
            if response.status in (403, 429):
                YANDEX_COOLDOWN_UNTIL = time.monotonic() + YANDEX_COOLDOWN_SECONDS
                raise RuntimeError(
                    f"Yandex access limited (HTTP {response.status}); "
                    f"cooling down for {YANDEX_COOLDOWN_SECONDS:g}s"
                )
            response.raise_for_status()
            data = await response.json(content_type=None)

    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        raise RuntimeError("Yandex returned an unexpected response")
    translated = data[0].get("text")
    if not isinstance(translated, str) or not translated.strip():
        raise RuntimeError("Yandex returned an empty translation")
    return translated.strip()


async def translate_with_yandex(text, target):
    chunks = split_for_yandex(text)
    translated_chunks = []
    for chunk in chunks:
        translated_chunks.append(await translate_yandex_piece(chunk, target))
    return "".join(translated_chunks).strip()








async def _translate_plain_text(text, target, source, guild_id=None):
    """Translate a plain-text segment that contains no Discord markup."""
    translation_text = text
    translation_text, glossary_replacements = apply_glossary(
        translation_text, guild_id, source, target, glossary
    )
    glossary_signature = hashlib.sha256(
        json.dumps(
            glossary_replacements,
            ensure_ascii=False,
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()[:16]
    cache_scope = (
        f"discord-markup-and-emoji-safe-v9:google-primary:guild-{guild_id}:"
        f"glossary-{glossary_signature}"
    )
    cache_key = make_translation_cache_key(
        translation_text, source, target + ":" + cache_scope
    )

    async with cache_lock:
        cached = get_cached_translation(translation_cache, cache_key, time.time(), TRANSLATION_CACHE_TTL)

    if cached is not None:
        if is_suspicious_translation(text, cached, source, target):
            log.warning("CACHE REJECTED: known incorrect translation %s -> %s", source, target)
            async with cache_lock:
                translation_cache.pop(cache_key, None)
                save_translation_cache()
        else:
            log.info("CACHE HIT: %s -> %s", source, target)
            return cached, source

    log.info("CACHE MISS: %s -> %s", source, target)
    translated = None

    # Primary provider: Google Translate.
    if not translated and GOOGLE_TRANSLATOR is not None:
        try:
            log.info("GOOGLETRANS PRIMARY: %s -> %s", source, target)
            result = await GOOGLE_TRANSLATOR.translate(
                translation_text,
                dest=target,
                src=source,
            )
            candidate = (result.text or "").strip()
            if candidate and is_suspicious_translation(text, candidate, source, target):
                raise RuntimeError("Googletrans returned a known incorrect translation")
            if not candidate:
                raise RuntimeError("Googletrans returned an empty translation")
            translated = candidate
            log.info("GOOGLETRANS PRIMARY OK: %s -> %s", source, target)
        except asyncio.CancelledError:
            raise
        except GoogleRateLimitError as error:
            log.warning("Googletrans rate limit reached: %s", error)
        except Exception as error:
            log.warning(
                "Googletrans primary failed (%s -> %s): %s",
                source,
                target,
                error,
            )

    # Secondary provider: Yandex, used if Google Translate fails.
    if not translated:
        try:
            log.info("YANDEX FALLBACK: %s -> %s", source, target)
            candidate = await translate_with_yandex(translation_text, target)
            if not candidate:
                raise RuntimeError("Yandex returned an empty translation")
            if is_suspicious_translation(text, candidate, source, target):
                raise RuntimeError("Yandex returned a known incorrect translation")
            translated = candidate
            log.info("YANDEX FALLBACK OK: %s -> %s", source, target)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            log.warning(
                "Yandex fallback failed (%s -> %s): %s",
                source,
                target,
                error,
            )


    # Final provider: MyMemory.
    if not translated:
        try:
            log.info("MYMEMORY FINAL FALLBACK: %s -> %s", source, target)
            chunks = split_for_mymemory(translation_text)
            translated_chunks = []
            for chunk in chunks:
                translated_chunks.append(await translate_piece(chunk, source, target))

            candidate = " ".join(part for part in translated_chunks if part).strip()
            if not candidate:
                raise RuntimeError("MyMemory returned an empty translation")
            if is_suspicious_translation(text, candidate, source, target):
                raise RuntimeError("MyMemory returned a known incorrect translation")
            translated = candidate
            log.info("MYMEMORY FINAL FALLBACK OK: %s -> %s", source, target)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            log.warning(
                "MyMemory final fallback failed (%s -> %s): %s",
                source,
                target,
                error,
            )

    if not translated:
        raise RuntimeError("Google Translate, Yandex and MyMemory all failed")

    translated = restore_glossary(translated, glossary_replacements)

    async with cache_lock:
        set_cached_translation(cache_key, translated)

    return translated, source






class PolyLizardBot(commands.Bot):
    async def setup_hook(self):
        global HTTP_SESSION, GOOGLE_TRANSLATOR
        self.add_view(GeckoHuntView())
        self.add_view(CatnipCenterView())
        self.add_view(GameLobbyView("rock_paper_scissors"))
        self.add_view(GameLobbyView("tic_tac_toe"))
        timeout = aiohttp.ClientTimeout(total=25)
        connector = aiohttp.TCPConnector(limit=20, limit_per_host=10)
        HTTP_SESSION = aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
        )
        GOOGLE_TRANSLATOR = GoogleTranslator(
            timeout=aiohttp.ClientTimeout(total=12),
            connector_limit=10,
        )

    async def close(self):
        global HTTP_SESSION, GOOGLE_TRANSLATOR
        if GOOGLE_TRANSLATOR is not None:
            await GOOGLE_TRANSLATOR.close()
            GOOGLE_TRANSLATOR = None
        if HTTP_SESSION is not None and not HTTP_SESSION.closed:
            await HTTP_SESSION.close()
        await super().close()


intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = PolyLizardBot(command_prefix="!", intents=intents)
commands_synced = False

class CatnipCenterView(discord.ui.View):
    """Persistent private navigation for the Catnip center."""
    def __init__(self):
        super().__init__(timeout=None)

    @staticmethod
    def state(interaction):
        footer = interaction.message.embeds[0].footer.text if interaction.message and interaction.message.embeds else ""
        parts = footer.split("|")
        mode = parts[0].replace("catnip:", "") if parts and parts[0].startswith("catnip:") else "menu"
        try:
            page = int(parts[1]) if len(parts) > 1 else 0
        except ValueError:
            page = 0
        category = parts[2] if len(parts) > 2 else ""
        return mode, page, category

    @staticmethod
    def labels():
        return {
            "first_catch":"🥇 First Catch — first gecko",
            "collector_10":"📦 Collector — 10 catches",
            "hunter_50":"🏹 Gecko Hunter — 50 catches",
            "master_100":"👑 Gecko Master — 100 catches",
            "count_250":"🦎 Gecko Addict — 250 catches",
            "count_500":"👑 Legendary Hunter — 500 catches",
            "count_1000":"💯 Gecko Legend — 1,000 catches",
            "collection_5":"🧩 First Collection — 5 species",
            "collection_10":"🌿 Nature Lover — 10 species",
            "rare_collector":"💎 Rare Collector — 5 rare species",
            "epic_collector":"🔥 Epic Collector — 5 epic species",
            "legendary_collector":"🌟 Legendary Collector — 3 legendary species",
            "full_set":f"🏆 Complete Collection — all {len(GECKO_COLLECTION_TYPES)} species",
            "perfect_collection":"🏅 Perfect Collection — every species caught 3 times",
            "santa_caught":"🎅 Christmas Miracle — caught Santa Gecko",
            "crazy_caught":"🤪 Unexpected Encounter — caught Crazy Gecko",
            "lucky_discovered":"🍀 Lucky Day — caught Lucky Gecko",
            "dragon_discovered":"🐉 Dragon Tamer — caught Dragon Gecko",
            "ghost_discovered":"👻 Ghostbuster — caught Ghost Gecko",
            "vampire_discovered":"🧛 Night Stalker — caught Vampire Gecko",
            "prehistoric_discovered":"🦖 Prehistoric Hunter — caught Prehistoric Gecko",
            "gentleman_discovered":"🎩 Distinguished Hunter — caught Gentleman Gecko",
            "rainbow_discovered":"🌈 Rainbow Catcher — caught Rainbow Gecko",
            "quick_catch":"⚡ Quick Catch — caught within the first minute",
            "night_hunter":"🌙 Night Hunter — caught between 22:00 and 05:00 Moscow time",
            "early_bird":"🌅 Early Bird — caught between 05:00 and 09:00 Moscow time",
            "dedicated_7_days":"📅 Dedicated Hunter — 7 days in a row",
            "veteran_30_days":"🗓️ Veteran — 30 different days",
            "mystery_hunter":"🕵️ Mystery Hunter — 5 rare geckos",
            "super_lucky":"🍀 Super Lucky — 5 Lucky Geckos",
            "dragon_master":"🐲 Dragon Master — 10 Dragon Geckos",
            "first_evolution":"🧬 First Evolution — first evolution",
            "evolution_fan":"✨ Evolution Fan — 10 evolutions",
            "evolution_master":"👑 Evolution Master — first Stage III",
            "perfect_evolution":"🏆 Perfect Evolution — Stage III of 5 species",
            "evolution_legend":"🌟 Evolution Legend — Stage III of 10 species",
        }

    @classmethod
    def embed_for(cls, interaction, mode="menu", page=0, category=""):
        guild_id, user_id = str(interaction.guild_id), str(interaction.user.id)
        balance = int(activity_points_data.get("points", {}).get(guild_id, {}).get(user_id, 0))
        embed = discord.Embed(color=0x75B85A)
        if mode == "menu":
            embed.title = "🪴 Catnip Center"
            embed.description = f"**Баланс:** {balance} Catnip {catnip_plant_emojis(balance)}\n\nВыбери раздел кнопками ниже."
        elif mode == "shop":
            embed.title = "🛍️ Catnip Shop"
            embed.description = (
                f"**Баланс:** {balance} Catnip {catnip_plant_emojis(balance)}\n\n"
                "Выбери категорию в меню ниже:\n🎀 Аксессуары · 🎨 Внешний вид · "
                "🏠 Домики · 🧸 Игрушки · ✨ Особые предметы"
            )
        elif mode == "shop_category":
            catalog = {
                "accessories":("🎀 Аксессуары","Украшения и аксессуары для виртуальной кошки."),
                "appearance":("🎨 Внешний вид","Цвет шерсти и её длина."),
                "home":("🏠 Домики и лежанки","Домики, лежанки и уютные места."),
                "toys":("🧸 Игрушки","Игрушки и предметы для взаимодействия с питомцем."),
                "special":("✨ Особые предметы","Редкие и тематические предметы."),
            }
            embed.title, desc = catalog.get(category, ("🛍️ Магазин",""))
            embed.description = desc + "\n\nКаталог и цены ещё не утверждены. Покупки пока не списывают Catnip."
        elif mode == "collection":
            data = games_state.get("gecko_collection", {}).get(guild_id, {}).get(user_id, {})
            counts = data.get("geckos", {})
            inventory = ensure_gecko_evolution_inventory(data)
            caught = [(k,v,int(counts.get(k,0))) for k,v in GECKO_COLLECTION_TYPES.items()
                      if int(counts.get(k,0)) > 0 or any(int(inventory[k][st]) > 0 for st in ("1","2","3"))]
            pages = [caught[i:i+6] for i in range(0,len(caught),6)] or [[]]
            page = min(page, len(pages)-1)
            embed.title = "🦎 Gecko Collection"
            embed.description = f"**Всего поймано:** {int(data.get('total',0))} · **Видов:** {len(caught)}/{len(GECKO_COLLECTION_TYPES)}"
            if pages[page]:
                for key, details, count in pages[page]:
                    embed.add_field(name=f"{details['emoji']} {details['name']} · {details['rarity']}",
                        value=(f"Поймано: **{count}**\nI · {details['name']}: **{inventory[key]['1']}**\n"
                               f"II · {GECKO_EVOLUTION_FORMS[key][0]}: **{inventory[key]['2']}**\n"
                               f"III · {GECKO_EVOLUTION_FORMS[key][1]}: **{inventory[key]['3']}**\n"
                               f"Награда за поимку: +{details['reward']} Catnip"), inline=True)
            else:
                embed.description += "\n\nКоллекция пока пуста. Отправляйся на охоту!"
        elif mode == "achievements":
            data = games_state.get("gecko_collection", {}).get(guild_id, {}).get(user_id, {})
            labels = cls.labels()
            unlocked = [label for key,label in labels.items() if key in set(data.get("achievements", []))]
            pages = [unlocked[i:i+10] for i in range(0,len(unlocked),10)] or [[]]
            page = min(page,len(pages)-1)
            embed.title = "🏆 Achievements"
            embed.description = f"**Получено достижений:** {len(unlocked)}"
            embed.add_field(name="Твои награды" if pages[page] else "Пока нет достижений",
                value="\n".join(pages[page]) if pages[page] else "Лови гекконов и развивай коллекцию, чтобы получать награды.", inline=False)
        embed.set_footer(text=f"catnip:{mode}|{page}|{category}")
        return embed

    async def show(self, interaction, mode, page=0, category=""):
        await interaction.response.edit_message(embed=self.embed_for(interaction, mode, page, category), view=self)

    @discord.ui.button(label="Магазин", emoji="🛍️", style=discord.ButtonStyle.success, custom_id="catnip:shop", row=0)
    async def shop(self, interaction, button):
        await self.show(interaction,"shop")

    @discord.ui.button(label="Коллекция", emoji="🦎", style=discord.ButtonStyle.primary, custom_id="catnip:collection", row=0)
    async def collection(self, interaction, button):
        await self.show(interaction,"collection")

    @discord.ui.button(label="Достижения", emoji="🏆", style=discord.ButtonStyle.primary, custom_id="catnip:achievements", row=0)
    async def achievements(self, interaction, button):
        await self.show(interaction,"achievements")

    @discord.ui.select(
        placeholder="Категория магазина",
        custom_id="catnip:shop_category",
        options=[
            discord.SelectOption(label="Аксессуары", value="accessories", emoji="🎀"),
            discord.SelectOption(label="Внешний вид", value="appearance", emoji="🎨"),
            discord.SelectOption(label="Домики и лежанки", value="home", emoji="🏠"),
            discord.SelectOption(label="Игрушки", value="toys", emoji="🧸"),
            discord.SelectOption(label="Особые предметы", value="special", emoji="✨"),
        ],
        row=1,
    )
    async def category(self, interaction, select):
        await self.show(interaction,"shop_category",category=select.values[0])

    @discord.ui.button(label="◀", style=discord.ButtonStyle.secondary, custom_id="catnip:previous", row=2)
    async def previous(self, interaction, button):
        mode,page,category = self.state(interaction)
        if mode not in ("collection","achievements"):
            mode,page,category = "collection",0,""
        await self.show(interaction,mode,max(0,page-1),category)

    @discord.ui.button(label="▶", style=discord.ButtonStyle.secondary, custom_id="catnip:next", row=2)
    async def next(self, interaction, button):
        mode,page,category = self.state(interaction)
        if mode not in ("collection","achievements"):
            mode,page,category = "collection",0,""
        await self.show(interaction,mode,page+1,category)

    @discord.ui.button(label="Главное меню", emoji="🏠", style=discord.ButtonStyle.danger, custom_id="catnip:home", row=2)
    async def home(self, interaction, button):
        await self.show(interaction,"menu")



class RockPaperScissorsView(discord.ui.View):
    """Private-choice Rock, Paper, Scissors match between two members."""

    CHOICES = {
        "rock": ("🪨", "Rock"),
        "paper": ("📄", "Paper"),
        "scissors": ("✂️", "Scissors"),
    }

    def __init__(self, challenger_id: int, opponent_id: int):
        super().__init__(timeout=180)
        self.player_ids = {challenger_id, opponent_id}
        self.choices = {}
        self.message = None
        self.challenger_id = challenger_id
        self.opponent_id = opponent_id

    async def submit_choice(self, interaction: discord.Interaction, choice: str):
        if interaction.user.id not in self.player_ids:
            await interaction.response.send_message(
                "This match is only for the two invited players.", ephemeral=True
            )
            return
        if interaction.user.id in self.choices:
            await interaction.response.send_message(
                "You have already made your choice.", ephemeral=True
            )
            return

        self.choices[interaction.user.id] = choice
        emoji, label = self.CHOICES[choice]
        if len(self.choices) < 2:
            await interaction.response.send_message(
                f"Your choice is locked in: {emoji} **{label}**. Waiting for the other player.",
                ephemeral=True,
            )
            return

        first = self.choices[self.challenger_id]
        second = self.choices[self.opponent_id]
        outcome = resolve_rock_paper_scissors(first, second)
        first_label = f"{self.CHOICES[first][0]} {self.CHOICES[first][1]}"
        second_label = f"{self.CHOICES[second][0]} {self.CHOICES[second][1]}"
        if outcome == "tie":
            result = "🤝 It's a tie!"
        elif outcome == "first":
            result = f"🏆 <@{self.challenger_id}> wins!"
        else:
            result = f"🏆 <@{self.opponent_id}> wins!"

        embed = discord.Embed(
            title="🪨 Rock, Paper, Scissors — Result",
            description=(
                f"<@{self.challenger_id}>: **{first_label}**\n"
                f"<@{self.opponent_id}>: **{second_label}**\n\n"
                f"{result}"
            ),
            color=0x5865F2,
        )
        for child in self.children:
            child.disabled = True
        await interaction.response.send_message(
            "Both choices are in — the result is posted in the game channel!",
            ephemeral=True,
        )
        if self.message is not None:
            await self.message.edit(embed=embed, view=None)
        self.stop()

    @discord.ui.button(label="Rock", emoji="🪨", style=discord.ButtonStyle.primary)
    async def choose_rock(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_choice(interaction, "rock")

    @discord.ui.button(label="Paper", emoji="📄", style=discord.ButtonStyle.primary)
    async def choose_paper(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_choice(interaction, "paper")

    @discord.ui.button(label="Scissors", emoji="✂️", style=discord.ButtonStyle.primary)
    async def choose_scissors(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_choice(interaction, "scissors")

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(
                    content="⏰ This Rock, Paper, Scissors match expired.", view=None
                )
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                log.warning("Could not close expired Rock, Paper, Scissors match")


class TicTacToeView(discord.ui.View):
    """Interactive 3x3 Tic-Tac-Toe match for two invited members."""

    def __init__(self, challenger_id: int, opponent_id: int):
        super().__init__(timeout=300)
        self.players = {"X": challenger_id, "O": opponent_id}
        self.board = [None] * 9
        self.turn = "X"
        self.finished = False
        self.message = None

        for index in range(9):
            button = discord.ui.Button(
                label="·",
                style=discord.ButtonStyle.secondary,
                row=index // 3,
                custom_id=f"polylizard:ttt:{id(self)}:{index}",
            )

            async def callback(interaction: discord.Interaction, cell=index):
                await self.play(interaction, cell)

            button.callback = callback
            self.add_item(button)

    def make_embed(self, status="playing"):
        if status == "win":
            description = f"🏆 <@{self.players['X' if self.turn == 'X' else 'O']}> wins!"
        elif status == "draw":
            description = "🤝 It's a draw!"
        elif status == "expired":
            description = "⏰ This match expired."
        else:
            description = (
                f"Current turn: <@{self.players[self.turn]}> "
                f"(**{self.turn}**)"
            )
        return discord.Embed(
            title="❎ Tic-Tac-Toe",
            description=(
                f"<@{self.players['X']}> is ❌ (X) · "
                f"<@{self.players['O']}> is ⭕ (O)\n\n{description}"
            ),
            color=0x5865F2,
        )

    async def play(self, interaction: discord.Interaction, index: int):
        if self.finished:
            await interaction.response.send_message("This match has ended.", ephemeral=True)
            return
        expected_player = self.players[self.turn]
        if interaction.user.id != expected_player:
            if interaction.user.id not in self.players.values():
                message = "This match is only for the two invited players."
            else:
                message = "It's not your turn."
            await interaction.response.send_message(message, ephemeral=True)
            return
        if self.board[index] is not None:
            await interaction.response.send_message("That square is already occupied.", ephemeral=True)
            return

        symbol = self.turn
        self.board, status = apply_tic_tac_toe_move(self.board, index, symbol)
        button = self.children[index]
        button.label = "X" if symbol == "X" else "O"
        button.emoji = "❌" if symbol == "X" else "⭕"
        button.style = (
            discord.ButtonStyle.danger if symbol == "X"
            else discord.ButtonStyle.primary
        )
        button.disabled = True

        if status == "win":
            self.finished = True
            for child in self.children:
                child.disabled = True
            await interaction.response.edit_message(embed=self.make_embed("win"), view=self)
            self.stop()
            return
        if status == "draw":
            self.finished = True
            for child in self.children:
                child.disabled = True
            await interaction.response.edit_message(embed=self.make_embed("draw"), view=self)
            self.stop()
            return

        self.turn = "O" if self.turn == "X" else "X"
        await interaction.response.edit_message(embed=self.make_embed(), view=self)

    async def on_timeout(self):
        if self.finished:
            return
        self.finished = True
        for child in self.children:
            child.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(embed=self.make_embed("expired"), view=self)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                log.warning("Could not close expired Tic-Tac-Toe match")


class GameInviteView(discord.ui.View):
    """Invitation controls; only the invited member can accept or decline."""

    def __init__(self, game_key: str, challenger_id: int, opponent_id: int):
        super().__init__(timeout=120)
        self.game_key = game_key
        self.challenger_id = challenger_id
        self.opponent_id = opponent_id
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.opponent_id:
            await interaction.response.send_message(
                "This invitation is for the selected player only.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success, emoji="✅")
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.game_key == "rock_paper_scissors":
            view = RockPaperScissorsView(self.challenger_id, self.opponent_id)
            embed = discord.Embed(
                title="🪨 Rock, Paper, Scissors!",
                description=(
                    f"<@{self.challenger_id}> vs <@{self.opponent_id}>\n\n"
                    "Both players: choose privately. Choices are revealed when both have selected. "
                    "The match expires after 3 minutes."
                ),
                color=0x5865F2,
            )
        else:
            view = TicTacToeView(self.challenger_id, self.opponent_id)
            embed = view.make_embed()
            embed.title = "❎ Tic-Tac-Toe — New match"
            embed.description += (
                "\n\nTake turns selecting a square. X goes first. "
                "The match expires after 5 minutes."
            )
        await interaction.response.edit_message(
            content="🎮 Invitation accepted — the game starts now!",
            embed=embed,
            view=view,
        )
        view.message = interaction.message
        self.stop()

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="The game invitation was declined.", embed=None, view=None
        )
        self.stop()

    async def on_timeout(self):
        if self.message is not None:
            try:
                await self.message.edit(
                    content="⌛ This game invitation expired.", embed=None, view=None
                )
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                log.warning("Could not close expired game invitation")


class GamePlayerSelectView(discord.ui.View):
    """Ephemeral member picker opened from a game-channel lobby button."""

    def __init__(self, game_key: str, challenger_id: int):
        super().__init__(timeout=60)
        self.game_key = game_key
        self.challenger_id = challenger_id
        picker = discord.ui.UserSelect(
            placeholder="Choose a member to invite",
            min_values=1,
            max_values=1,
        )
        picker.callback = self.select_player
        self.add_item(picker)

    async def select_player(self, interaction: discord.Interaction):
        picker = next(
            item for item in self.children if isinstance(item, discord.ui.UserSelect)
        )
        opponent = picker.values[0]
        if opponent.bot or opponent.id == self.challenger_id:
            await interaction.response.send_message(
                "Choose another human member.", ephemeral=True
            )
            return

        game_name = (
            "Rock, Paper, Scissors"
            if self.game_key == "rock_paper_scissors"
            else "Tic-Tac-Toe"
        )
        invitation = GameInviteView(
            self.game_key, self.challenger_id, opponent.id
        )
        embed = discord.Embed(
            title=f"🎮 {game_name} invitation",
            description=(
                f"<@{self.challenger_id}> invited you to play "
                f"**{game_name}**.\n\n"
                "Accept or decline the invitation below."
            ),
            color=0x5865F2,
        )
        await interaction.response.send_message(
            f"Invitation sent to {opponent.mention}.", ephemeral=True
        )
        if isinstance(interaction.channel, discord.TextChannel):
            invitation.message = await interaction.channel.send(
                content=f"<@{opponent.id}>",
                embed=embed,
                view=invitation,
                allowed_mentions=discord.AllowedMentions(users=True),
            )
        else:
            log.warning("Game invitation could not be posted outside a text channel")
        self.stop()


class GameLobbyView(discord.ui.View):
    """Persistent invite button pinned in each two-player game channel."""

    def __init__(self, game_key: str):
        super().__init__(timeout=None)
        self.game_key = game_key
        game_name = (
            "Rock, Paper, Scissors"
            if game_key == "rock_paper_scissors"
            else "Tic-Tac-Toe"
        )
        button = discord.ui.Button(
            label="Invite a player",
            style=discord.ButtonStyle.success,
            emoji="🎮",
            custom_id=f"polylizard:game_lobby:invite:{game_key}",
        )

        async def callback(interaction: discord.Interaction):
            await interaction.response.send_message(
                f"Choose who to invite to **{game_name}**:",
                view=GamePlayerSelectView(self.game_key, interaction.user.id),
                ephemeral=True,
            )

        button.callback = callback
        self.add_item(button)


class GeckoHuntView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Catch the Gecko!",
        style=discord.ButtonStyle.success,
        emoji="🦎",
        custom_id="polylizard:gecko_hunt:catch",
    )
    async def catch_gecko(self, interaction: discord.Interaction, button: discord.ui.Button):
        game = games_state.get("gecko_hunt", {})
        now = time.time()
        if not game.get("active") or now >= float(game.get("expires_at", 0)):
            await interaction.response.send_message(
                "This gecko hunt has ended. Wait for the next one!",
                ephemeral=True,
            )
            return

        round_id = str(game.get("round_id", ""))
        points_added = award_activity_points(
            activity_points_data,
            GAMES_GUILD_ID,
            interaction.user.id,
            f"gecko-hunt-{round_id}",
            points=int(game.get("reward", GECKO_HUNT_REWARD)),
            reason="gecko_hunt",
            source_channel_id=interaction.channel_id,
        )
        if not points_added:
            await interaction.response.send_message(
                "This gecko has already been caught!",
                ephemeral=True,
            )
            return

        game.update({
            "active": False,
            "winner_id": interaction.user.id,
            "caught_at": now,
        })
        gecko_type = game.get("gecko_type", "normal")
        if gecko_type not in GECKO_COLLECTION_TYPES:
            gecko_type = "normal"
        collection_data = record_gecko_collection_catch(
            GAMES_GUILD_ID, interaction.user.id, gecko_type, now,
            started_at=game.get("started_at"),
        )
        newly_unlocked = collection_data.pop("new_achievements", [])
        save_activity_points()
        save_games_state()
        balance = activity_points_data["points"][str(GAMES_GUILD_ID)][str(interaction.user.id)]
        reward = int(game.get("reward", GECKO_HUNT_REWARD))
        gecko_label = GECKO_COLLECTION_TYPES.get(
            gecko_type, GECKO_COLLECTION_TYPES["normal"]
        )["name"]
        await interaction.response.send_message(
            f"🎉 **{interaction.user.display_name}** caught the {gecko_label} and earned **+{reward} Catnip**! "
            f"Balance: **{balance} Catnip** {catnip_plant_emojis(balance)}"
            + (f"\n\n🏅 **{len(newly_unlocked)} achievement(s) unlocked!**" if newly_unlocked else ""),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        try:
            await interaction.message.edit(view=None)
        except (discord.HTTPException, discord.NotFound):
            log.warning("Could not disable the caught gecko button")
        await publish_gecko_hunt_result(
            f"🎉 **{interaction.user.display_name}** caught the {gecko_label} and earned **+{reward} Catnip**!",
        )


AI_SETTINGS_FILE = DATA_DIR / "ai_settings.json"
WELCOME_SETTINGS_FILE = DATA_DIR / "welcome_settings.json"
WELCOME_DEFAULT_TEXT = (
    "🎉 Добро пожаловать на сервер, {user}! "
    "Рады видеть тебя среди нас! 🦎\nТеперь нас {count}."
)


def load_welcome_settings():
    return read_json_dict(
        WELCOME_SETTINGS_FILE, log, "Could not read welcome message settings"
    )


welcome_settings = load_welcome_settings()


def save_welcome_settings():
    write_json_atomic(
        WELCOME_SETTINGS_FILE, welcome_settings, log,
        "Could not save welcome message settings", indent=2,
    )


def load_ai_disabled_guilds():
    try:
        with AI_SETTINGS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return {str(guild_id) for guild_id in data.get("disabled_guilds", [])}
    except (OSError, json.JSONDecodeError, AttributeError):
        return set()


ai_disabled_guilds = load_ai_disabled_guilds()


def save_ai_settings():
    write_json_atomic(
        AI_SETTINGS_FILE, {"disabled_guilds": sorted(ai_disabled_guilds)}, log,
        "Could not save AI assistant settings", indent=2,
    )

async def ai_enable(interaction: discord.Interaction):
    ai_disabled_guilds.discard(str(interaction.guild_id))
    save_ai_settings()
    await interaction.response.send_message(
        "ИИ-помощник PolyLizard включён на этом сервере.",
        ephemeral=True,
    )


@bot.tree.command(name="ai_disable", description="Disable the PolyLizard AI assistant (admins)")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def ai_disable(interaction: discord.Interaction):
    ai_disabled_guilds.add(str(interaction.guild_id))
    save_ai_settings()
    await interaction.response.send_message(
        "ИИ-помощник PolyLizard отключён на этом сервере.",
        ephemeral=True,
    )

@bot.tree.command(name="video", description="Создать видео через подключённый ComfyUI")
@app_commands.guild_only()
async def video_command(interaction: discord.Interaction, prompt: str):
    if str(interaction.guild_id) in ai_disabled_guilds:
        await interaction.response.send_message(
            "ИИ-функции отключены администраторами этого сервера.",
            ephemeral=True,
        )
        return
    if HTTP_SESSION is None or HTTP_SESSION.closed:
        await interaction.response.send_message(
            "Сервис ещё запускается. Попробуй немного позже.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(thinking=True)
    try:
        async with interaction.channel.typing():
            video_data, filename = await generate_video(HTTP_SESSION, prompt)
        await interaction.followup.send(
            content="🎬 Готово! Видео создано.",
            file=discord.File(io.BytesIO(video_data), filename=filename),
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except VideoGenerationError as error:
        await interaction.followup.send(str(error), ephemeral=True)
    except Exception:
        log.exception("Unexpected video generation error")
        await interaction.followup.send(
            "Не удалось создать видео из-за внутренней ошибки. Попробуй позже.",
            ephemeral=True,
        )


@bot.tree.command(
    name="translation_cache_clear",
    description="Clear saved translations only (administrators)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def translation_cache_clear(interaction: discord.Interaction):
    async with cache_lock:
        removed = len(translation_cache)
        translation_cache.clear()
        save_translation_cache()
    log.info("TRANSLATION CACHE CLEARED by administrator: %s entries", removed)
    await interaction.response.send_message(
        f"🧹 Translation cache cleared. Removed entries: {removed}. Server settings were not changed.",
        ephemeral=True,
    )

# Only the morning greeting remains as a scheduled community activity.
COMMUNITY_SCHEDULE = {"morning": (9, 0)}


def save_community_settings():
    write_json_atomic(
        COMMUNITY_FILE, community_settings, log,
        "Could not save community activity settings", indent=2,
    )


async def publish_morning_greeting(guild_key, settings):
    channel_id = settings.get("channel_id")
    try:
        channel = bot.get_channel(int(channel_id)) if channel_id else None
        if channel is None and channel_id:
            channel = await bot.fetch_channel(int(channel_id))
    except (TypeError, ValueError, discord.NotFound, discord.Forbidden, discord.HTTPException):
        log.warning("Morning greeting channel unavailable for guild %s", guild_key)
        return False

    if not isinstance(channel, discord.TextChannel):
        log.warning("Morning greeting target is not a text channel for guild %s", guild_key)
        return False

    enabled = [
        code for code in preferences.get(guild_key, [])
        if code in MORNING_GREETINGS
    ]
    language = random.choice(enabled or list(MORNING_GREETINGS))
    content = f"{LANGUAGE_FLAGS.get(language, '🌐')} {MORNING_GREETINGS[language]}"

    try:
        await channel.send(
            content,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        log.info(
            "MORNING GREETING SENT: guild=%s channel=%s language=%s",
            guild_key,
            channel.id,
            language,
        )
        return True
    except (discord.Forbidden, discord.HTTPException, OSError):
        log.exception("Could not publish morning greeting for guild %s", guild_key)
        return False


@tasks.loop(minutes=1)
async def community_activities_loop():
    now = datetime.now(MOSCOW_TZ)
    if (now.hour, now.minute) != COMMUNITY_SCHEDULE["morning"]:
        return

    today_key = now.date().isoformat()
    for guild_key, settings in list(community_settings.items()):
        if not isinstance(settings, dict) or not settings.get("enabled"):
            continue

        last_sent = settings.setdefault("last_sent_dates", {})
        if last_sent.get("morning") == today_key:
            continue

        if await publish_morning_greeting(guild_key, settings):
            last_sent["morning"] = today_key
            save_community_settings()


@community_activities_loop.before_loop
async def before_community_activities_loop():
    await bot.wait_until_ready()




@bot.tree.command(name="catnip", description="Open the Catnip shop, gecko collection and achievements")
@app_commands.guild_only()
async def catnip_center(interaction: discord.Interaction):
    view = CatnipCenterView()
    await interaction.response.send_message(
        embed=view.embed_for(interaction, "menu"),
        view=view,
        ephemeral=True,
    )

@bot.tree.command(
    name="daily_tasks",
    description="Check your daily Catnip tasks and progress",
)
@app_commands.guild_only()
async def daily_tasks(interaction: discord.Interaction):
    day_key = datetime.now(ZoneInfo("Europe/Moscow")).date().isoformat()
    day_data = activity_points_data.get("daily_tasks", {}).get(day_key, {})
    user_data = day_data.get(str(interaction.guild_id), {}).get(str(interaction.user.id), {})
    lines = []
    for key, task in DAILY_TASKS.items():
        completed = key in user_data
        mark = "✅" if completed else "⬜"
        lines.append(f"{mark} **{task['label']}** — +{task['reward']} Catnip" + (" · completed" if completed else " · not completed"))
    await interaction.response.send_message(
        "🎯 **Your daily Catnip tasks** (reset at 00:00 Moscow time)\n\n" + "\n".join(lines),
        ephemeral=True,
    )


@bot.tree.command(
    name="activity_points",
    description="Check your Catnip balance",
)
@app_commands.guild_only()
async def activity_points(interaction: discord.Interaction):
    guild_points = activity_points_data["points"].get(str(interaction.guild_id), {})
    total = int(guild_points.get(str(interaction.user.id), 0))
    await interaction.response.send_message(
        f"🐾 Your Catnip balance: **{total}**. Earn Catnip by sharing photos, videos, and YouTube/Facebook links in the community media channels.",
        ephemeral=True,
    )


@bot.tree.command(
    name="activity_history",
    description="Show your latest Catnip activity",
)
@app_commands.guild_only()
async def activity_history(interaction: discord.Interaction):
    entries = [
        item for item in activity_points_data.get("history", [])
        if str(item.get("guild_id")) == str(interaction.guild_id)
        and str(item.get("user_id")) == str(interaction.user.id)
    ]
    entries.sort(key=lambda item: float(item.get("timestamp", 0)), reverse=True)

    if not entries:
        await interaction.response.send_message(
            "📜 You don't have any recorded Catnip activity yet.",
            ephemeral=True,
        )
        return

    reason_labels = {
        "media_post": "Shared a photo, video, or YouTube/Facebook link",
        "gecko_hunt": "Caught the gecko",
    }
    lines = []
    for item in entries[:10]:
        try:
            amount = int(item.get("points", 0))
            timestamp = int(float(item.get("timestamp", 0)))
        except (TypeError, ValueError, OverflowError):
            continue
        reason = reason_labels.get(str(item.get("reason")), "Activity reward")
        channel_id = item.get("source_channel_id")
        where = f" in <#{channel_id}>" if channel_id else ""
        lines.append(f"**+{amount} Catnip** — {reason}{where} · <t:{timestamp}:R>")

    if not lines:
        await interaction.response.send_message(
            "📜 No valid Catnip history entries were found.",
            ephemeral=True,
        )
        return

    await interaction.response.send_message(
        "📜 **Your latest Catnip activity**\n\n" + "\n".join(lines),
        ephemeral=True,
    )


@bot.tree.command(
    name="gecko_collection",
    description="View your personal Gecko collection and achievements",
)
@app_commands.guild_only()
@app_commands.describe(member="View another member's collection")
async def gecko_collection(interaction: discord.Interaction, member: discord.Member = None):
    target = member or interaction.user
    guild_data = games_state.get("gecko_collection", {}).get(str(interaction.guild_id), {})
    data = guild_data.get(str(target.id), {})
    counts = data.get("geckos", {})
    inventory = ensure_gecko_evolution_inventory(data)
    save_games_state()
    total = int(data.get("total", 0))

    caught_geckos = [
        (gecko_type, details, int(counts.get(gecko_type, 0)))
        for gecko_type, details in GECKO_COLLECTION_TYPES.items()
        if (
            int(counts.get(gecko_type, 0)) > 0
            or any(int(inventory[gecko_type][stage]) > 0 for stage in ("1", "2", "3"))
        )
    ]
    if not caught_geckos:
        await interaction.response.send_message(
            f"🦎 {target.display_name} hasn't caught any geckos yet.",
            ephemeral=(member is None),
        )
        return

    embeds = [
        discord.Embed(
            title=f"🦎 {target.display_name}'s Gecko Collection",
            description=f"**Total geckos caught:** {total}",
            color=0x75B85A,
        )
    ]
    for index, (gecko_type, details, count) in enumerate(caught_geckos):
        page_index = index // 25
        while len(embeds) <= page_index:
            embeds.append(discord.Embed(color=0x75B85A))
        embeds[page_index].add_field(
            name=f"{details['emoji']} {details['name']} · {details['rarity']}",
            value=(
                f"**{count} caught in total**\n"
                f"I · {details['name']}: **{inventory[gecko_type]['1']}**\n"
                f"II · {GECKO_EVOLUTION_FORMS[gecko_type][0]}: **{inventory[gecko_type]['2']}**\n"
                f"III · {GECKO_EVOLUTION_FORMS[gecko_type][1]}: **{inventory[gecko_type]['3']}**\n"
                f"Catnip reward per catch: +{details['reward']}"
            ),
            inline=True,
        )

    achievement_labels = {
        "first_catch": "🥇 First Catch — first gecko",
        "collector_10": "📦 Collector — 10 catches",
        "hunter_50": "🏹 Gecko Hunter — 50 catches",
        "master_100": "👑 Gecko Master — 100 catches",
        "count_250": "🦎 Gecko Addict — 250 catches",
        "count_500": "👑 Legendary Hunter — 500 catches",
        "count_1000": "💯 Gecko Legend — 1,000 catches",
        "collection_5": "🧩 First Collection — 5 different species",
        "collection_10": "🌿 Nature Lover — 10 different species",
        "rare_collector": "💎 Rare Collector — 5 different rare species",
        "epic_collector": "🔥 Epic Collector — 5 different epic species",
        "legendary_collector": "🌟 Legendary Collector — 3 different legendary species",
        "full_set": f"🏆 Complete Collection — all {len(GECKO_COLLECTION_TYPES)} types",
        "perfect_collection": "🏅 Perfect Collection — every species caught 3 times",
        "santa_caught": "🎅 Christmas Miracle — caught Santa Gecko",
        "crazy_caught": "🤪 Unexpected Encounter — caught Crazy Gecko",
        "lucky_discovered": "🍀 Lucky Day — caught Lucky Gecko",
        "dragon_discovered": "🐉 Dragon Tamer — caught Dragon Gecko",
        "ghost_discovered": "👻 Ghostbuster — caught Ghost Gecko",
        "vampire_discovered": "🧛 Night Stalker — caught Vampire Gecko",
        "prehistoric_discovered": "🦖 Prehistoric Hunter — caught Prehistoric Gecko",
        "gentleman_discovered": "🎩 Distinguished Hunter — caught Gentleman Gecko",
        "rainbow_discovered": "🌈 Rainbow Catcher — caught Rainbow Gecko",
        "quick_catch": "⚡ Quick Catch — caught within the first minute",
        "night_hunter": "🌙 Night Hunter — caught between 22:00 and 05:00 Moscow time",
        "early_bird": "🌅 Early Bird — caught between 05:00 and 09:00 Moscow time",
        "dedicated_7_days": "📅 Dedicated Hunter — caught geckos 7 days in a row",
        "veteran_30_days": "🗓️ Veteran — caught geckos on 30 different days",
        "mystery_hunter": "🕵️ Mystery Hunter — caught 5 rare geckos in total",
        "super_lucky": "🍀 Super Lucky — caught Lucky Gecko 5 times",
        "dragon_master": "🐲 Dragon Master — caught Dragon Gecko 10 times",
        "first_evolution": "🧬 First Evolution — evolved your first gecko",
        "evolution_fan": "✨ Evolution Fan — performed 10 evolutions",
        "evolution_master": "👑 Evolution Master — obtained your first Stage III gecko",
        "perfect_evolution": "🏆 Perfect Evolution — obtained Stage III forms of 5 species",
        "evolution_legend": "🌟 Evolution Legend — obtained Stage III forms of 10 species",
    }
    unlocked_keys = set(data.get("achievements", []))
    unlocked_lines = [
        label for key, label in achievement_labels.items()
        if key in unlocked_keys
    ]
    if unlocked_lines:
        first_caught = data.get("first_caught_at")
        achievement_pages = [
            unlocked_lines[index:index + 12]
            for index in range(0, len(unlocked_lines), 12)
        ]
        for page_index, page_lines in enumerate(achievement_pages, start=1):
            achievement_embed = discord.Embed(color=0x75B85A)
            achievement_embed.add_field(
                name=f"🏅 Achievements — {len(unlocked_lines)} unlocked"
                + (f" · {page_index}/{len(achievement_pages)}" if len(achievement_pages) > 1 else ""),
                value="\n".join(page_lines),
                inline=False,
            )
            if page_index == 1 and first_caught:
                achievement_embed.set_footer(
                    text=f"First catch: {datetime.fromtimestamp(float(first_caught), ZoneInfo('UTC')).strftime('%Y-%m-%d %H:%M UTC')}"
                )
            embeds.append(achievement_embed)

    await interaction.response.send_message(embeds=embeds, ephemeral=(member is None))

@bot.tree.command(
    name="gecko_give",
    description="Give additional geckos to a member (bot owner only)",
)
@app_commands.guild_only()
@app_commands.describe(
    member="Member who will receive the geckos",
    species="Gecko species",
    stage="Gecko evolution stage",
    quantity="Number of geckos to create",
)
@app_commands.choices(
    stage=[
        app_commands.Choice(name="I — Original", value=1),
        app_commands.Choice(name="II — Improved", value=2),
        app_commands.Choice(name="III — Perfect", value=3),
    ],
)
async def gecko_give(
    interaction: discord.Interaction,
    member: discord.Member,
    species: str,
    stage: app_commands.Choice[int],
    quantity: app_commands.Range[int, 1, 100] = 1,
):
    try:
        application = await bot.application_info()
        owner = application.owner
        owner_id = getattr(owner, "id", None)
        if owner_id is None:
            owner_id = getattr(owner, "owner_id", None)
    except discord.HTTPException:
        log.exception("Could not verify bot owner for /gecko_give")
        await interaction.response.send_message(
            "⛔ Не удалось проверить владельца бота. Попробуй позже.",
            ephemeral=True,
        )
        return

    if interaction.user.id != owner_id:
        await interaction.response.send_message(
            "⛔ Эта команда доступна только владельцу PolyLizard.",
            ephemeral=True,
        )
        return

    query = species.strip().casefold()
    gecko_type = next(
        (key for key, details in GECKO_COLLECTION_TYPES.items()
         if query in {key.casefold(), details["name"].casefold()}),
        None,
    )
    if gecko_type is None:
        await interaction.response.send_message(
            "⛔ Неизвестный вид геккона. Выбери вариант из подсказок команды.",
            ephemeral=True,
        )
        return
    stage_key = str(stage.value)
    guild_data = games_state.setdefault("gecko_collection", {}).setdefault(
        str(interaction.guild_id), {}
    )
    recipient_data = guild_data.setdefault(
        str(member.id), {"total": 0, "geckos": {}, "achievements": []}
    )
    inventory = ensure_gecko_evolution_inventory(recipient_data)
    inventory[gecko_type][stage_key] += int(quantity)
    save_games_state()

    stage_names = {
        1: GECKO_COLLECTION_TYPES[gecko_type]["name"],
        2: GECKO_EVOLUTION_FORMS[gecko_type][0],
        3: GECKO_EVOLUTION_FORMS[gecko_type][1],
    }
    await interaction.response.send_message(
        f"🎁 Выдано участнику {member.mention}: **{quantity} × {stage_names[stage.value]}**.\\n"
        f"Теперь в его запасе этой формы: **{inventory[gecko_type][stage_key]}**.\\n"
        "Гекконы созданы дополнительно: запас владельца не меняется. "
        "Поимки, кошачья мята и достижения за поимку не начисляются.",
        ephemeral=True,
        allowed_mentions=discord.AllowedMentions.none(),
    )


@gecko_give.autocomplete("species")
async def gecko_give_species_autocomplete(
    interaction: discord.Interaction,
    current: str,
):
    query = current.casefold().strip()
    matches = [
        app_commands.Choice(name=details["name"], value=key)
        for key, details in GECKO_COLLECTION_TYPES.items()
        if query in key.casefold() or query in details["name"].casefold()
    ]
    return matches[:25]


@bot.tree.command(
    name="gecko_evolve",
    description="Evolve three identical geckos into the next stage",
)
@app_commands.guild_only()
@app_commands.describe(
    species="Gecko species (for example: crystal or Crystal Gecko)",
    target_stage="The stage you want to create",
)
@app_commands.choices(
    target_stage=[
        app_commands.Choice(name="II — Improved", value=2),
        app_commands.Choice(name="III — Perfect", value=3),
    ]
)
async def gecko_evolve(
    interaction: discord.Interaction,
    species: app_commands.Range[str, 1, 40],
    target_stage: app_commands.Choice[int],
):
    query = species.strip().casefold()
    gecko_type = next(
        (key for key, details in GECKO_COLLECTION_TYPES.items()
         if query in {key.casefold(), details["name"].casefold()}),
        None,
    )
    if gecko_type is None:
        await interaction.response.send_message(
            "⛔ Unknown species. Use the English species key or full name, "
            "for example `crystal` or `Crystal Gecko`. See /gecko_evolution.",
            ephemeral=True,
        )
        return

    stage = int(target_stage.value)
    source_stage = str(stage - 1)
    target_key = str(stage)
    user_data = (
        games_state.setdefault("gecko_collection", {})
        .setdefault(str(interaction.guild_id), {})
        .setdefault(str(interaction.user.id), {"total": 0, "geckos": {}, "achievements": []})
    )
    inventory = ensure_gecko_evolution_inventory(user_data)
    available = int(inventory[gecko_type][source_stage])
    if available < 3:
        source_label = "обычных" if stage == 2 else "улучшенных"
        await interaction.response.send_message(
            f"⛔ Для эволюции нужны 3 {source_label} экземпляра "
            f"**{GECKO_COLLECTION_TYPES[gecko_type]['name']}**. Доступно: **{available}/3**.",
            ephemeral=True,
        )
        return

    old_achievements = set(user_data.get("achievements", []))
    inventory[gecko_type][source_stage] = available - 3
    inventory[gecko_type][target_key] = int(inventory[gecko_type][target_key]) + 1
    user_data["evolution_count"] = int(user_data.get("evolution_count", 0)) + 1
    evolved_types = set(user_data.get("evolved_types", []))
    evolved_types.add(gecko_type)
    user_data["evolved_types"] = sorted(evolved_types)
    perfect_types = set(user_data.get("perfect_evolution_types", []))
    if stage == 3:
        perfect_types.add(gecko_type)
    user_data["perfect_evolution_types"] = sorted(perfect_types)

    achievements = set(old_achievements)
    achievements.add("first_evolution")
    if user_data["evolution_count"] >= 10:
        achievements.add("evolution_fan")
    if any(int(inventory[key]["3"]) > 0 for key in GECKO_COLLECTION_TYPES):
        achievements.add("evolution_master")
    if len(perfect_types) >= 5:
        achievements.add("perfect_evolution")
    if len(perfect_types) >= 10:
        achievements.add("evolution_legend")
    user_data["achievements"] = sorted(achievements)
    newly_unlocked = sorted(achievements - old_achievements)
    save_games_state()

    form_name = GECKO_EVOLUTION_FORMS[gecko_type][stage - 2]
    base_name = GECKO_COLLECTION_TYPES[gecko_type]["name"]
    response = (
        f"🧬 **Evolution successful!**\n"
        f"3 × {base_name} (Stage {stage - 1}) were consumed.\n"
        f"✨ You obtained **{form_name}** (Stage {stage})!\n"
        f"Remaining: Stage {stage - 1} — **{inventory[gecko_type][source_stage]}**, "
        f"Stage {stage} — **{inventory[gecko_type][target_key]}**."
    )
    if newly_unlocked:
        response += "\n\n🏅 New achievements: " + ", ".join(newly_unlocked)
    await interaction.response.send_message(response, ephemeral=True)


@bot.tree.command(
    name="gecko_evolution",
    description="View all gecko evolution paths",
)
@app_commands.guild_only()
async def gecko_evolution(interaction: discord.Interaction):
    pages = []
    items = list(GECKO_COLLECTION_TYPES.items())
    for offset in range(0, len(items), 15):
        embed = discord.Embed(
            title="🧬 Gecko Evolution Guide",
            description="3 identical geckos of one stage become 1 of the next stage. "
                        "Stage III is the maximum.",
            color=0x75B85A,
        )
        for gecko_type, details in items[offset:offset + 15]:
            stage_2, stage_3 = GECKO_EVOLUTION_FORMS[gecko_type]
            embed.add_field(
                name=f"{details['emoji']} {details['name']}",
                value=f"I → II: **{stage_2}**\nII → III: **{stage_3}**",
                inline=True,
            )
        pages.append(embed)
    await interaction.response.send_message(embeds=pages, ephemeral=True)


@bot.tree.command(
    name="gecko_top",
    description="Show the top 10 Gecko collectors on this server",
)
@app_commands.guild_only()
async def gecko_top(interaction: discord.Interaction):
    guild_data = games_state.get("gecko_collection", {}).get(str(interaction.guild_id), {})
    ranking = []
    for user_id, data in guild_data.items():
        try:
            total = max(0, int(data.get("total", 0)))
        except (TypeError, ValueError):
            continue
        if total:
            ranking.append((user_id, total))
    ranking.sort(key=lambda item: (-item[1], item[0]))
    if not ranking:
        await interaction.response.send_message(
            "🦎 The Gecko Collection is empty. Catch a gecko to become the first collector!",
            ephemeral=True,
        )
        return

    lines = []
    for rank, (user_id, total) in enumerate(ranking[:10], start=1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"**{rank}.**")
        lines.append(f"{medal} <@{user_id}> — **{total} geckos**")
    await interaction.response.send_message(
        "🏆 **Gecko Collectors — Top 10**\n\n" + "\n".join(lines),
        allowed_mentions=discord.AllowedMentions.none(),
    )


@bot.tree.command(
    name="activity_top",
    description="Show the top 10 Catnip earners on this server",
)
@app_commands.guild_only()
async def activity_top(interaction: discord.Interaction):
    guild_points = activity_points_data["points"].get(str(interaction.guild_id), {})
    leaderboard = []
    for user_id, raw_score in guild_points.items():
        try:
            score = max(0, int(raw_score))
        except (TypeError, ValueError):
            continue
        if score > 0:
            leaderboard.append((str(user_id), score))

    leaderboard.sort(key=lambda item: (-item[1], item[0]))
    if not leaderboard:
        await interaction.response.send_message(
            "🏆 The Catnip leaderboard is empty. Share photos, videos, or YouTube/Facebook links to earn Catnip!",
            ephemeral=True,
        )
        return

    lines = []
    for rank, (user_id, score) in enumerate(leaderboard[:10], start=1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"**{rank}.**")
        lines.append(
            f"{medal} <@{user_id}> — **{score} Catnip**"
        )

    await interaction.response.send_message(
        "🏆 **Catnip Leaderboard — Top 10**\n\n"
        + "\n".join(lines),
        ephemeral=False,
        allowed_mentions=discord.AllowedMentions.none(),
    )


@bot.tree.command(
    name="community_enable",
    description="Enable the daily morning greeting (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def community_enable(interaction: discord.Interaction, channel: discord.TextChannel):
    guild_key = str(interaction.guild_id)
    previous = community_settings.get(guild_key, {})
    community_settings[guild_key] = {
        "enabled": True,
        "channel_id": str(channel.id),
        "last_sent_dates": previous.get("last_sent_dates", {}),
    }
    save_community_settings()
    await interaction.response.send_message(
        f"🌅 Утреннее приветствие включено в {channel.mention}. Публикация ежедневно в 09:00 МСК.",
        ephemeral=True,
    )


@bot.tree.command(
    name="community_disable",
    description="Disable the daily morning greeting (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def community_disable(interaction: discord.Interaction):
    guild_key = str(interaction.guild_id)
    settings = community_settings.get(guild_key, {})
    settings["enabled"] = False
    community_settings[guild_key] = settings
    save_community_settings()
    await interaction.response.send_message(
        "⛔ Ежедневное утреннее приветствие отключено.",
        ephemeral=True,
    )


@bot.tree.command(
    name="community_status",
    description="Show morning greeting settings (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def community_status(interaction: discord.Interaction):
    settings = community_settings.get(str(interaction.guild_id), {})
    if settings.get("enabled"):
        channel_id = settings.get("channel_id")
        channel_text = f"<#{channel_id}>" if channel_id else "канал не выбран"
        answer = (
            "🌅 **Утреннее приветствие: включено**\n"
            f"Канал: {channel_text}\n"
            "Расписание: ежедневно в 09:00 МСК."
        )
    else:
        answer = "Утреннее приветствие отключено. Используйте /community_enable."
    await interaction.response.send_message(
        answer,
        ephemeral=True,
        allowed_mentions=discord.AllowedMentions.none(),
    )


@bot.tree.command(
    name="bot_publish",
    description="Publish a message as the bot (application owner only)",
)
@app_commands.guilds(discord.Object(id=ACTIVITY_GUILD_ID))
@app_commands.guild_only()
async def bot_publish(
    interaction: discord.Interaction,
    channel: discord.TextChannel,
    message: str,
):
    """Let only the Discord application owner publish bot-authored messages."""
    try:
        application = await bot.application_info()
        owner_id = getattr(application.owner, "id", None)
        if owner_id is None:
            owner_id = getattr(application.owner, "owner_id", None)
    except discord.HTTPException:
        log.exception("Could not verify bot application owner for /bot_publish")
        await interaction.response.send_message(
            "⛔ Could not verify the bot owner. Please try again later.",
            ephemeral=True,
        )
        return

    if interaction.user.id != owner_id:
        await interaction.response.send_message(
            "⛔ This command is available only to the bot owner.",
            ephemeral=True,
        )
        return

    if channel.guild.id != interaction.guild_id:
        await interaction.response.send_message(
            "⛔ Choose a text channel from this server.",
            ephemeral=True,
        )
        return

    message = message.strip()
    if not message or len(message) > 2000:
        await interaction.response.send_message(
            "⛔ Message must contain 1–2000 characters.",
            ephemeral=True,
        )
        return

    try:
        await channel.send(
            message,
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            "⛔ The bot does not have permission to publish in that channel.",
            ephemeral=True,
        )
        return
    except discord.HTTPException:
        log.exception("Could not publish owner message in channel %s", channel.id)
        await interaction.response.send_message(
            "⛔ Discord could not publish the message. Please try again.",
            ephemeral=True,
        )
        return

    await interaction.response.send_message(
        f"✅ Message published in {channel.mention}.",
        ephemeral=True,
    )


@bot.tree.command(
    name="bot_servers",
    description="Show all servers where PolyLizard is installed (bot owner only)",
)
@app_commands.guild_only()
async def bot_servers(interaction: discord.Interaction):
    try:
        application = await bot.application_info()
        app_owner = application.owner
        owner_id = getattr(app_owner, "id", None)
        if owner_id is None:
            owner_id = getattr(app_owner, "owner_id", None)
    except discord.HTTPException:
        log.exception("Could not retrieve Discord application owner")
        await interaction.response.send_message(
            "Не удалось проверить владельца приложения. Попробуй позже.",
            ephemeral=True,
        )
        return

    if interaction.user.id != owner_id:
        await interaction.response.send_message(
            "⛔ Эта команда доступна только владельцу PolyLizard.",
            ephemeral=True,
        )
        return

    guilds = sorted(bot.guilds, key=lambda guild: guild.name.casefold())
    if not guilds:
        await interaction.response.send_message(
            "PolyLizard пока не состоит ни на одном сервере.",
            ephemeral=True,
        )
        return

    lines = [
        f"**{index}. {discord.utils.escape_markdown(guild.name)}**"
        f"\nID: `{guild.id}`"
        f"\nУчастников: {guild.member_count if guild.member_count is not None else 'неизвестно'}"
        for index, guild in enumerate(guilds, start=1)
    ]
    header = f"🌐 **PolyLizard — список серверов**\nВсего серверов: **{len(guilds)}**\n\n"

    chunks = []
    current = header
    for line in lines:
        candidate = current + line + "\n\n"
        if len(candidate) > 1800 and current != header:
            chunks.append(current.rstrip())
            current = line + "\n\n"
        else:
            current = candidate
    if current.strip():
        chunks.append(current.rstrip())

    await interaction.response.send_message(chunks[0], ephemeral=True)
    for chunk in chunks[1:]:
        await interaction.followup.send(chunk, ephemeral=True)


async def ensure_game_channels():
    guild = bot.get_guild(GAMES_GUILD_ID)
    if guild is None:
        try:
            guild = await bot.fetch_guild(GAMES_GUILD_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            log.exception("Could not access the games server")
            return

    changed = False
    for key, (channel_name, topic) in GAME_CHANNEL_NAMES.items():
        channel_id = games_state["channels"].get(key)
        channel = guild.get_channel(int(channel_id)) if channel_id else None
        if channel is None:
            channel = discord.utils.get(guild.text_channels, name=channel_name)
        if channel is None:
            try:
                channel = await guild.create_text_channel(
                    channel_name,
                    topic=topic,
                    reason="Create PolyLizard Games channel",
                )
            except discord.Forbidden:
                log.error(
                    "Cannot create #%s: grant the bot Manage Channels permission",
                    channel_name,
                )
                continue
            except discord.HTTPException:
                log.exception("Could not create game channel #%s", channel_name)
                continue
        if games_state["channels"].get(key) != str(channel.id):
            games_state["channels"][key] = str(channel.id)
            changed = True

        if key in {"rock_paper_scissors", "tic_tac_toe"}:
            lobby_messages = games_state.setdefault("lobby_messages", {})
            lobby_id = lobby_messages.get(key)
            lobby_message = None
            if lobby_id:
                try:
                    lobby_message = await channel.fetch_message(int(lobby_id))
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    lobby_message = None
            if lobby_message is None:
                game_title = (
                    "🪨 Rock, Paper, Scissors"
                    if key == "rock_paper_scissors"
                    else "❎ Tic-Tac-Toe"
                )
                game_description = (
                    "Challenge another member to a quick match.\n"
                    "Press **Invite a player**, choose a member, and wait for them to accept."
                )
                lobby_embed = discord.Embed(
                    title=game_title,
                    description=game_description,
                    color=0x5865F2,
                )
                try:
                    lobby_message = await channel.send(
                        embed=lobby_embed, view=GameLobbyView(key)
                    )
                except (discord.Forbidden, discord.HTTPException):
                    log.exception("Could not create the %s game lobby message", key)
                else:
                    lobby_messages[key] = str(lobby_message.id)
                    changed = True

    if changed:
        save_games_state()


async def publish_gecko_hunt_result(content):
    channel = bot.get_channel(GAMES_ANNOUNCEMENT_CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(GAMES_ANNOUNCEMENT_CHANNEL_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            log.exception("Could not access the Gecko Hunt announcement channel")
            return
    if isinstance(channel, discord.TextChannel):
        try:
            await channel.send(content, allowed_mentions=discord.AllowedMentions.none())
        except (discord.Forbidden, discord.HTTPException):
            log.exception("Could not publish Gecko Hunt announcement")


async def start_gecko_hunt(gecko_type_override=None):
    current_game = games_state.get("gecko_hunt", {})
    if current_game.get("active") and time.time() < float(
        current_game.get("expires_at", 0)
    ):
        log.info("Gecko Hunt start skipped: a round is already active")
        return False

    guild = bot.get_guild(GAMES_GUILD_ID)
    channel_id = games_state["channels"].get("gecko_hunt")
    channel = guild.get_channel(int(channel_id)) if guild and channel_id else None
    if not isinstance(channel, discord.TextChannel):
        log.warning("Gecko Hunt channel is not configured; hunt was not started")
        return False

    round_id = str(int(time.time() * 1000))
    now = time.time()
    roll = random.random()
    # Unique geckos are exclusive gifts and never appear in Gecko Hunt.
    is_unique_gecko = False
    is_crazy_gecko = gecko_type_override == "crazy"
    is_santa_gecko = (
        not is_crazy_gecko and roll < GECKO_HUNT_SANTA_CHANCE
    )
    is_big_gecko = (
        not is_crazy_gecko
        and not is_santa_gecko
        and roll < GECKO_HUNT_SANTA_CHANCE + GECKO_HUNT_BIG_CHANCE
    )
    is_new_gecko = (
        not is_crazy_gecko
        and not is_santa_gecko
        and not is_big_gecko
        and roll < GECKO_HUNT_SANTA_CHANCE + GECKO_HUNT_BIG_CHANCE + 0.25
    )

    if is_crazy_gecko:
        gecko_type = "crazy"
    elif is_santa_gecko:
        gecko_type = "santa"
    elif is_big_gecko:
        gecko_type = "big"
    elif is_new_gecko:
        gecko_type = random.choice(GECKO_NEW_TYPE_KEYS)
    else:
        gecko_type = "normal"

    reward = GECKO_COLLECTION_TYPES[gecko_type]["reward"]
    round_duration = GECKO_HUNT_CRAZY_DURATION if is_crazy_gecko else GECKO_HUNT_DURATION
    game = {
        "active": True,
        "gecko_type": gecko_type,
        "reward": reward,
        "round_id": round_id,
        "channel_id": str(channel.id),
        "started_at": now,
        "expires_at": now + round_duration,
        "scheduled_at": now + random_gecko_hunt_interval(),
        "schedule_version": 3,
        "winner_id": None,
        "message_id": None,
    }
    games_state["gecko_hunt"] = game
    save_games_state()

    if is_unique_gecko:
        gecko_details = GECKO_COLLECTION_TYPES[gecko_type]
        title = f"✨ UNIQUE {gecko_details['name'].upper()} HAS APPEARED!"
        description = (
            f"A one-of-a-kind **{gecko_details['name']}** has appeared! "
            "Only one exists in the entire server.\n\n"
            f"Be the first to catch it and earn **{reward} Catnip**!\n"
            "You have **5 minutes**!"
        )
    elif is_crazy_gecko:
        title = "🤪 A CRAZY GECKO HAS APPEARED!"
        description = (
            "A crazy gecko is running wild!\n\n"
            f"Be the first to catch it and earn **{reward} Catnip**!\n"
            "You have only **15 seconds**!"
        )
    elif is_santa_gecko:
        title = "🎅 SANTA GECKO HAS APPEARED!"
        description = (
            "A festive Santa Gecko has arrived in the server!\n\n"
            f"Be the first to catch Santa and earn **{reward} Catnip**!\n"
            "You have **5 minutes**!"
        )
    elif is_big_gecko:
        title = "🦎 A BIG GECKO HAS APPEARED!"
        description = (
            "A HUGE wild gecko has appeared in the server!\n\n"
            f"Be the first to catch it and earn **{reward} Catnip**!\n"
            "You have **5 minutes**!"
        )
    elif is_new_gecko:
        gecko_details = GECKO_COLLECTION_TYPES[gecko_type]
        title = f"{gecko_details['emoji']} {gecko_details['name'].upper()} HAS APPEARED!"
        description = (
            f"A {gecko_details['name']} has appeared in the server!\n\n"
            f"Be the first to catch it and earn **{reward} Catnip**!\n"
            "You have **5 minutes**!"
        )
    else:
        title = "🦎 A GECKO HAS APPEARED!"
        description = (
            "A wild gecko has appeared in the server!\n\n"
            f"Be the first to catch it and earn **{reward} Catnip**!\n"
            "You have **5 minutes**!"
        )

    embed = discord.Embed(
        title=title,
        description=description,
        color=0xE8C547,
    )
    message = await channel.send(embed=embed, view=GeckoHuntView())
    game["message_id"] = str(message.id)
    save_games_state()

    if is_unique_gecko:
        gecko_details = GECKO_COLLECTION_TYPES[gecko_type]
        announcement = (
            f"✨ **UNIQUE {gecko_details['name'].upper()} HAS APPEARED!** "
            f"Catch it in {channel.mention} and claim the only one on the server!"
        )
    elif is_crazy_gecko:
        announcement = (
            f"🤪 **A CRAZY GECKO HAS APPEARED!** Catch it in {channel.mention} "
            f"within **15 seconds** to earn **{reward} Catnip**!"
        )
    elif is_santa_gecko:
        announcement = (
            f"🎅 **SANTA GECKO HAS APPEARED!** Catch it in {channel.mention} "
            f"and earn **{reward} Catnip**!"
        )
    elif is_big_gecko:
        announcement = (
            f"🦎 **A BIG GECKO HAS APPEARED!** Catch it in {channel.mention} "
            f"and earn **{reward} Catnip**!"
        )
    elif is_new_gecko:
        gecko_details = GECKO_COLLECTION_TYPES[gecko_type]
        announcement = (
            f"{gecko_details['emoji']} **{gecko_details['name'].upper()} HAS APPEARED!** "
            f"Catch it in {channel.mention} and earn **{reward} Catnip**!"
        )
    else:
        announcement = (
            f"🦎 **A GECKO HAS APPEARED!** Catch it in {channel.mention} "
            f"and earn **{reward} Catnip**!"
        )
    await publish_gecko_hunt_result(announcement)
    log.info("GECKO HUNT STARTED: round=%s channel=%s", round_id, channel.id)
    return True


@bot.tree.command(
    name="tic_tac_toe",
    description="Challenge a member to Tic-Tac-Toe",
)
@app_commands.guild_only()
@app_commands.describe(opponent="The member you want to challenge")
async def tic_tac_toe(interaction: discord.Interaction, opponent: discord.Member):
    channel_id = games_state.get("channels", {}).get("tic_tac_toe")
    if not channel_id or interaction.channel_id != int(channel_id):
        await interaction.response.send_message(
            "Please play Tic-Tac-Toe in #tic-tac-toe.", ephemeral=True
        )
        return
    if opponent.bot or opponent.id == interaction.user.id:
        await interaction.response.send_message(
            "Choose another human member as your opponent.", ephemeral=True
        )
        return

    view = TicTacToeView(interaction.user.id, opponent.id)
    embed = view.make_embed()
    embed.title = "❎ Tic-Tac-Toe — New match"
    embed.description += "\n\nTake turns selecting a square. X goes first. The match expires after 5 minutes."
    await interaction.response.send_message(embed=embed, view=view)
    view.message = await interaction.original_response()


@bot.tree.command(
    name="rps",
    description="Challenge another member to Rock, Paper, Scissors",
)
@app_commands.guild_only()
@app_commands.describe(opponent="The member you want to challenge")
async def rock_paper_scissors(interaction: discord.Interaction, opponent: discord.Member):
    channel_id = games_state.get("channels", {}).get("rock_paper_scissors")
    if not channel_id or interaction.channel_id != int(channel_id):
        await interaction.response.send_message(
            "Please play Rock, Paper, Scissors in #rock-paper-scissors.",
            ephemeral=True,
        )
        return
    if opponent.bot or opponent.id == interaction.user.id:
        await interaction.response.send_message(
            "Choose another human member as your opponent.", ephemeral=True
        )
        return

    view = RockPaperScissorsView(interaction.user.id, opponent.id)
    embed = discord.Embed(
        title="🪨 Rock, Paper, Scissors!",
        description=(
            f"{interaction.user.mention} challenged {opponent.mention}!\n\n"
            "Only the two invited players can use the buttons. "
            "Choose privately — choices are revealed when both players have selected.\n"
            "The match expires after 3 minutes."
        ),
        color=0x5865F2,
    )
    await interaction.response.send_message(embed=embed, view=view)
    view.message = await interaction.original_response()


@bot.tree.command(
    name="gecko_hunt_start",
    description="Start a Gecko Hunt immediately (bot owner only)",
)
@app_commands.guild_only()
async def gecko_hunt_start(interaction: discord.Interaction):
    try:
        application = await bot.application_info()
        app_owner = application.owner
        owner_id = getattr(app_owner, "id", None)
        if owner_id is None:
            owner_id = getattr(app_owner, "owner_id", None)
    except discord.HTTPException:
        log.exception("Could not verify bot owner for /gecko_hunt_start")
        await interaction.response.send_message(
            "⛔ Could not verify the bot owner. Please try again later.",
            ephemeral=True,
        )
        return

    if interaction.user.id != owner_id:
        await interaction.response.send_message(
            "⛔ This command is available only to the bot owner.",
            ephemeral=True,
        )
        return

    current_game = games_state.get("gecko_hunt", {})
    if current_game.get("active") and time.time() < float(
        current_game.get("expires_at", 0)
    ):
        await interaction.response.send_message(
            "🦎 A Gecko Hunt is already active. Let this round finish first.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        started = await start_gecko_hunt()
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Administrator could not start Gecko Hunt")
        await interaction.followup.send(
            "Could not start Gecko Hunt. Check the bot's permissions in #gecko-hunt.",
            ephemeral=True,
        )
        return

    if started:
        await interaction.followup.send(
            "✅ Gecko Hunt started! The announcement has been sent.",
            ephemeral=True,
        )
    else:
        await interaction.followup.send(
            "Could not start Gecko Hunt. The game channel may not be configured.",
            ephemeral=True,
        )


@tasks.loop(seconds=30)
async def gecko_hunt_scheduler():
    game = games_state.setdefault("gecko_hunt", {})
    now = time.time()

    if game.get("active"):
        if now >= float(game.get("expires_at", 0)):
            game["active"] = False
            game["expired_at"] = now
            save_games_state()
            channel_id = game.get("channel_id")
            channel = bot.get_channel(int(channel_id)) if channel_id else None
            if isinstance(channel, discord.TextChannel):
                try:
                    message_id = game.get("message_id")
                    if message_id:
                        old_message = await channel.fetch_message(int(message_id))
                        await old_message.edit(view=None)
                    await channel.send("⏰ The gecko escaped! Better luck next time.")
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    log.exception("Could not close the expired Gecko Hunt")
            return
        return

    crazy_scheduled_at = game.get("crazy_scheduled_at")
    if not crazy_scheduled_at:
        game["crazy_scheduled_at"] = now + GECKO_HUNT_CRAZY_INTERVAL
        save_games_state()
        crazy_scheduled_at = game["crazy_scheduled_at"]

    if now >= float(crazy_scheduled_at):
        started = await start_gecko_hunt(gecko_type_override="crazy")
        if started:
            games_state["gecko_hunt"]["crazy_scheduled_at"] = now + GECKO_HUNT_CRAZY_INTERVAL
            save_games_state()
        return

    if game.get("schedule_version") != 3:
        game["scheduled_at"] = now + random_gecko_hunt_interval()
        game["schedule_version"] = 3
        save_games_state()
        return

    scheduled_at = game.get("scheduled_at")
    if not scheduled_at:
        game["scheduled_at"] = now + random_gecko_hunt_interval()
        save_games_state()
        return

    if now >= float(scheduled_at):
        started = await start_gecko_hunt()
        if not started:
            game["scheduled_at"] = now + random_gecko_hunt_interval()
            save_games_state()


@gecko_hunt_scheduler.before_loop
async def before_gecko_hunt_scheduler():
    await bot.wait_until_ready()


@bot.event
async def on_ready():
    global commands_synced

    if not commands_synced:
        # Sync global commands, then copy them into this guild so owner tools
        # are available there immediately instead of waiting for propagation.
        await bot.tree.sync()
        guild = discord.Object(id=ACTIVITY_GUILD_ID)
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
        commands_synced = True

    await ensure_game_channels()

    if not gecko_hunt_scheduler.is_running():
        gecko_hunt_scheduler.start()

    if not community_activities_loop.is_running():
        community_activities_loop.start()

    log.info("PolyLizard is online as %s", bot.user)


@bot.tree.command(
    name="glossary_add",
    description="Add a server-specific translation term (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.choices(
    source_language=[
        app_commands.Choice(name=name, value=code)
        for name, code in LANGUAGES.items()
    ],
    target_language=[
        app_commands.Choice(name=name, value=code)
        for name, code in LANGUAGES.items()
    ],
)
async def glossary_add(
    interaction: discord.Interaction,
    term: str,
    source_language: app_commands.Choice[str],
    target_language: app_commands.Choice[str],
    translation: str,
):
    term = term.strip()
    translation = translation.strip()
    if not term or not translation or len(term) > 80 or len(translation) > 150:
        await interaction.response.send_message(
            "⛔ Term must be 1–80 characters and its translation 1–150 characters.",
            ephemeral=True,
        )
        return
    if source_language.value == target_language.value:
        await interaction.response.send_message(
            "⛔ Source and target languages must be different.",
            ephemeral=True,
        )
        return

    guild_key = str(interaction.guild_id)
    entries = glossary.setdefault(guild_key, [])
    existing = next(
        (
            item for item in entries
            if item["source_language"] == source_language.value
            and item["target_language"] == target_language.value
            and item["term"].casefold() == term.casefold()
        ),
        None,
    )
    new_entry = {
        "source_language": source_language.value,
        "target_language": target_language.value,
        "term": term,
        "translation": translation,
    }
    if existing:
        existing.update(new_entry)
        answer = f"✏️ Updated glossary: **{term}** → **{translation}**."
    else:
        entries.append(new_entry)
        answer = f"✅ Added to glossary: **{term}** → **{translation}**."
    save_glossary()
    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="glossary_remove",
    description="Remove a server-specific translation term (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.choices(
    source_language=[
        app_commands.Choice(name=name, value=code)
        for name, code in LANGUAGES.items()
    ],
    target_language=[
        app_commands.Choice(name=name, value=code)
        for name, code in LANGUAGES.items()
    ],
)
async def glossary_remove(
    interaction: discord.Interaction,
    term: str,
    source_language: app_commands.Choice[str],
    target_language: app_commands.Choice[str],
):
    guild_key = str(interaction.guild_id)
    entries = glossary.get(guild_key, [])
    before = len(entries)
    glossary[guild_key] = [
        item for item in entries
        if not (
            item["source_language"] == source_language.value
            and item["target_language"] == target_language.value
            and item["term"].casefold() == term.strip().casefold()
        )
    ]
    removed = before - len(glossary[guild_key])
    if removed:
        save_glossary()
        answer = f"🗑️ Removed **{term.strip()}** from the glossary."
    else:
        answer = f"Term **{term.strip()}** was not found for that language pair."
    await interaction.response.send_message(answer, ephemeral=True)


@bot.tree.command(
    name="glossary_list",
    description="Show this server's special translation terms (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def glossary_list(interaction: discord.Interaction):
    entries = glossary.get(str(interaction.guild_id), [])
    if not entries:
        await interaction.response.send_message(
            "The glossary is empty. Use /glossary_add to add a term.",
            ephemeral=True,
        )
        return

    lines = []
    for item in sorted(
        entries,
        key=lambda value: (
            value["source_language"],
            value["target_language"],
            value["term"].casefold(),
        ),
    ):
        source_name = LANGUAGE_NAMES[item["source_language"]]
        target_name = LANGUAGE_NAMES[item["target_language"]]
        lines.append(
            f"• **{discord.utils.escape_markdown(item['term'])}** "
            f"({source_name} → {target_name}) — "
            f"{discord.utils.escape_markdown(item['translation'])}"
        )

    chunks = []
    current = "📚 **PolyLizard — server glossary**\n"
    for line in lines:
        candidate = current + line + "\n"
        if len(candidate) > 1800 and current != "📚 **PolyLizard — server glossary**\n":
            chunks.append(current.rstrip())
            current = ""
        current += line + "\n"
    if current.strip():
        chunks.append(current.rstrip())

    await interaction.response.send_message(chunks[0], ephemeral=True)
    for chunk in chunks[1:]:
        await interaction.followup.send(chunk, ephemeral=True)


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
    channel: discord.TextChannel | discord.ForumChannel,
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
    channel: discord.TextChannel | discord.ForumChannel,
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


async def get_ai_prompt(message: discord.Message):
    """Return prompt when a member mentions PolyLizard or replies to its message."""
    if bot.user is None:
        return None

    mentioned = bot.user in message.mentions
    replied_to_bot = False
    reference = message.reference
    if reference and reference.message_id:
        resolved = reference.resolved
        if isinstance(resolved, discord.Message):
            replied_to_bot = resolved.author.id == bot.user.id
        elif resolved is None:
            try:
                referenced_message = await message.channel.fetch_message(reference.message_id)
                replied_to_bot = referenced_message.author.id == bot.user.id
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                replied_to_bot = False

    if not mentioned and not replied_to_bot:
        return None

    prompt = re.sub(rf"<@!?{bot.user.id}>", "", message.content).strip()
    return prompt


async def handle_ai_request(message: discord.Message, prompt: str):
    video_match = re.match(
        r"^(?:создай|сгенерируй|сделай)\s+видео\s*[:—-]\s*(.+)$",
        prompt,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if video_match:
        if HTTP_SESSION is None or HTTP_SESSION.closed:
            await message.reply(
                "Видеогенератор сейчас запускается. Попробуй немного позже.",
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        try:
            async with message.channel.typing():
                video_data, filename = await generate_video(
                    HTTP_SESSION, video_match.group(1).strip()
                )
            await message.reply(
                "🎬 Готово! Видео создано.",
                file=discord.File(io.BytesIO(video_data), filename=filename),
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except VideoGenerationError as error:
            await message.reply(
                str(error),
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except Exception:
            log.exception("Unexpected video generation error from Lizzard AI")
            await message.reply(
                "Не удалось создать видео из-за внутренней ошибки. Попробуй позже.",
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        return

    if HTTP_SESSION is None or HTTP_SESSION.closed:
        await message.reply(
            "ИИ-помощник сейчас запускается. Попробуй ещё раз через минуту.",
            mention_author=False,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        return

    async with message.channel.typing():
        answer = await ai_assistant.answer(
            session=HTTP_SESSION,
            guild_id=message.guild.id,
            channel_id=message.channel.id,
            user_id=message.author.id,
            prompt=prompt,
        )

    # Discord limits a message to 2,000 characters. Split long answers safely.
    remaining = answer.strip()
    first = True
    while remaining:
        if len(remaining) <= 1900:
            chunk, remaining = remaining, ""
        else:
            split_at = remaining.rfind("\n", 0, 1900)
            if split_at < 900:
                split_at = remaining.rfind(" ", 0, 1900)
            if split_at < 900:
                split_at = 1900
            chunk, remaining = remaining[:split_at].rstrip(), remaining[split_at:].lstrip()

        if first:
            await message.reply(
                chunk,
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            first = False
        else:
            await message.channel.send(
                chunk,
                allowed_mentions=discord.AllowedMentions.none(),
            )


async def process_message(message: discord.Message, is_edit=False):
    if message.author.bot or message.guild is None:
        return

    text = message.content.strip()

    # AI requests are handled before translation filters so the assistant works
    # even in channels where automatic translation is not enabled.
    if not is_edit:
        ai_prompt = await get_ai_prompt(message)
        if ai_prompt is not None:
            if str(message.guild.id) in ai_disabled_guilds:
                await message.reply(
                    "ИИ-помощник отключён администраторами этого сервера.",
                    mention_author=False,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                return
            await handle_ai_request(message, ai_prompt)
            return

    if text and HEART_KEYWORD_PATTERN.search(text):
        try:
            await message.add_reaction("❤️")
        except (discord.Forbidden, discord.HTTPException):
            log.exception("Could not add heart reaction to message %s", message.id)
    if not text:
        if is_edit:
            await remove_translation_messages(message.id, message.channel)
        return
    if is_single_link(text):
        log.info("TRANSLATION SKIP: single link in channel %s", message.channel.id)
        if is_edit:
            await remove_translation_messages(message.id, message.channel)
        return
    if is_emoji_only(text):
        log.info("TRANSLATION SKIP: emoji-only message in channel %s", message.channel.id)
        if is_edit:
            await remove_translation_messages(message.id, message.channel)
        return

    target_languages = {
        code for code in preferences.get(str(message.guild.id), [])
        if code in SUPPORTED_CODES
    }
    if not target_languages:
        log.info("TRANSLATION SKIP: no enabled languages for guild %s", message.guild.id)
        if is_edit:
            await remove_translation_messages(message.id, message.channel)
        return

    allowed_channel_ids = enabled_channels.get(str(message.guild.id), [])
    # Forum posts are Discord threads; match their parent forum channel too.
    message_channel_ids = {str(message.channel.id)}
    parent_channel_id = getattr(message.channel, "parent_id", None)
    if parent_channel_id is not None:
        message_channel_ids.add(str(parent_channel_id))
    if not message_channel_ids.intersection(allowed_channel_ids):
        log.info("TRANSLATION SKIP: channel %s (parent %s) is not enabled (guild %s)", message.channel.id, parent_channel_id, message.guild.id)
        if is_edit:
            await remove_translation_messages(message.id, message.channel)
        return

    if not is_edit:
        now = time.monotonic()
        user_id = message.author.id
        elapsed = now - last_translation_at.get(user_id, 0)
        if elapsed < 2:
            log.info("TRANSLATION SKIP: user cooldown (user %s, %.2fs remaining)", user_id, 2 - elapsed)
            return
        last_translation_at[user_id] = now

    log.info(
        "TRANSLATION RECEIVED: guild=%s channel=%s chars=%s enabled=%s",
        message.guild.id, message.channel.id, len(text), ",".join(sorted(target_languages))
    )

    try:
        source, detected_candidates = detect_source_language(
            text, SUPPORTED_CODES, log
        )
        if source not in SUPPORTED_CODES:
            log.info(
                "TRANSLATION SKIP: no supported source language detected "
                "(chars=%s, candidates=%s)",
                len(text),
                ",".join(
                    f"{candidate.lang}:{candidate.prob:.2f}"
                    for candidate in detected_candidates
                ) or "none",
            )
            if is_edit:
                await remove_translation_messages(message.id, message.channel)
            return

        if len(target_languages - {source}) == 0:
            log.info("TRANSLATION SKIP: source language %s is the only enabled target", source)
            if is_edit:
                await remove_translation_messages(message.id, message.channel)
            return

        # Translate into different languages concurrently.
        async def translate_target(target):
            try:
                translated, _ = await translate_message(
                    text, target, source, _translate_plain_text, guild_id=message.guild.id
                )
                return target, translated
            except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError) as error:
                log.warning("Translation to %s failed: %s", target, error)
                return target, None
            except Exception:
                log.exception("Unexpected translation error for %s", target)
                return target, None

        # Keep translation output in a stable order, with English always last.
        language_output_order = ("de", "fr", "it", "nl", "ru", "es", "pt", "en")
        targets = [
            code for code in language_output_order
            if code in target_languages and code != source
        ]
        results = await asyncio.gather(
            *(translate_target(target) for target in targets)
        )

        # Enforce the display order after translation completes as well.
        # asyncio.gather normally preserves input order, but this explicit sort
        # makes the final message order independent of completion timing.
        language_order_index = {
            code: index for index, code in enumerate(language_output_order)
        }
        results.sort(
            key=lambda item: language_order_index.get(item[0], len(language_order_index))
        )
        log.info(
            "TRANSLATION OUTPUT ORDER: %s",
            ",".join(target for target, translated in results if translated),
        )

        # Create color-coded language embeds and group them within Discord limits.
        embed_pages = build_translation_embed_pages(
            results, LANGUAGE_NAMES, LANGUAGE_FLAGS, LANGUAGE_EMBED_COLORS
        )
        if not embed_pages:
            if is_edit:
                await remove_translation_messages(message.id, message.channel)
            return

        existing_ids = translation_messages.get(str(message.id), []) if is_edit else []
        updated_ids = []

        for index, embed_page in enumerate(embed_pages):
            embeds = [
                discord.Embed(
                    title=item.get("title"),
                    description=item["description"],
                    color=item["color"],
                )
                for item in embed_page
            ]
            translated_message = None
            if index < len(existing_ids):
                try:
                    translated_message = await message.channel.fetch_message(existing_ids[index])
                    await translated_message.edit(
                        content=None,
                        embeds=embeds,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                except discord.NotFound:
                    translated_message = None
                except (discord.Forbidden, discord.HTTPException):
                    log.exception(
                        "Could not edit translated message %s for original %s",
                        existing_ids[index],
                        message.id,
                    )
                    translated_message = None

            if translated_message is None:
                if index == 0 and not updated_ids:
                    try:
                        translated_message = await message.reply(
                            embeds=embeds,
                            mention_author=False,
                            allowed_mentions=discord.AllowedMentions.none(),
                        )
                    except discord.HTTPException as error:
                        # The source message can disappear between processing
                        # and sending (for example, when a user deletes it).
                        # Discord rejects a reply reference to a missing message.
                        if error.code != 50035:
                            raise
                        log.warning(
                            "Source message %s is unavailable for reply; "
                            "sending translation without a reply reference",
                            message.id,
                        )
                        translated_message = await message.channel.send(
                            embeds=embeds,
                            allowed_mentions=discord.AllowedMentions.none(),
                        )
                else:
                    translated_message = await message.channel.send(
                        embeds=embeds,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
            updated_ids.append(translated_message.id)

        # Remove obsolete continuation messages after an edit.
        for old_id in existing_ids[len(embed_pages):]:
            try:
                old_message = await message.channel.fetch_message(old_id)
                await old_message.delete()
            except discord.NotFound:
                continue
            except (discord.Forbidden, discord.HTTPException):
                log.exception(
                    "Could not delete obsolete translation message %s for original %s",
                    old_id,
                    message.id,
                )

        translation_messages[str(message.id)] = updated_ids
        save_translation_messages()
        log.info(
            "TRANSLATIONS %s: original=%s updated_messages=%s",
            "UPDATED" if is_edit else "SAVED",
            message.id,
            len(updated_ids),
        )
    except Exception:
        log.exception("Unexpected error while processing message %s", message.id)


@bot.tree.command(
    name="welcome_set",
    description="Set the multilingual welcome message (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.choices(
    source_language=[
        app_commands.Choice(name=name, value=code)
        for name, code in LANGUAGES.items()
    ]
)
@app_commands.describe(
    message="Welcome text (up to 6000 characters); placeholders: {user}, {count}",
    source_language="Language of the original text; leave empty for auto-detection",
)
async def welcome_set(
    interaction: discord.Interaction,
    message: app_commands.Range[str, 1, 6000],
    source_language: app_commands.Choice[str] | None = None,
):
    message = message.strip()
    if not message or len(message) > 6000:
        await interaction.response.send_message(
            "⛔ Текст должен содержать от 1 до 6000 символов.",
            ephemeral=True,
        )
        return

    source = source_language.value if source_language else None
    if source is None:
        source, _ = detect_source_language(message, SUPPORTED_CODES, log)
    if source not in SUPPORTED_CODES:
        await interaction.response.send_message(
            "Не удалось определить язык. Повтори /welcome_set и выбери исходный язык.",
            ephemeral=True,
        )
        return

    guild_key = str(interaction.guild_id)
    welcome_settings[guild_key] = {
        "text": message,
        "source_language": source,
    }
    save_welcome_settings()
    await interaction.response.send_message(
        f"✅ Текст приветствия сохранён. Исходный язык: **{LANGUAGE_NAMES[source]}**. "
        "При входе участника бот подготовит версии на всех 8 языках.",
        ephemeral=True,
    )


@bot.tree.command(
    name="welcome_reset",
    description="Restore the default multilingual welcome message (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def welcome_reset(interaction: discord.Interaction):
    welcome_settings.pop(str(interaction.guild_id), None)
    save_welcome_settings()
    await interaction.response.send_message(
        "✅ Стандартное приветствие восстановлено.",
        ephemeral=True,
    )


@bot.tree.command(
    name="welcome_status",
    description="Show the current welcome message settings (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def welcome_status(interaction: discord.Interaction):
    settings = welcome_settings.get(str(interaction.guild_id), {})
    message = settings.get("text", WELCOME_DEFAULT_TEXT)
    source = settings.get("source_language", "ru")
    await interaction.response.send_message(
        f"**Текущий текст приветствия:**\n{message}\n"
        f"**Исходный язык:** {LANGUAGE_NAMES.get(source, 'Русский')}\n"
        "Плейсхолдеры: {user} — имя участника; {count} — количество участников.",
        ephemeral=True,
    )


@bot.event
async def on_member_join(member: discord.Member):
    """Send a customized welcome translated into all supported languages."""
    configured_name = os.getenv("WELCOME_CHANNEL_NAME", "🗨️main-chat").strip().casefold()
    fallback_name = "main-chat"
    channel = discord.utils.find(
        lambda item: item.name.casefold() == configured_name,
        member.guild.text_channels,
    )
    if channel is None and configured_name == "🗨️main-chat":
        channel = discord.utils.find(
            lambda item: item.name.casefold().endswith(fallback_name),
            member.guild.text_channels,
        )
    if channel is None:
        log.warning(
            "Welcome channel '%s' was not found in guild %s",
            configured_name,
            member.guild.id,
        )
        return

    settings = welcome_settings.get(str(member.guild.id), {})
    source = settings.get("source_language", "ru")
    if source not in SUPPORTED_CODES:
        source = "ru"
    template = settings.get("text", WELCOME_DEFAULT_TEXT)
    template = template.replace("{user}", member.mention)
    template = template.replace(
        "{count}", str(member.guild.member_count or "—")
    )

    async def translate_target(text, target, source_code, guild_id):
        return await translate_message(
            text, target, source_code, _translate_plain_text, guild_id=guild_id
        )

    try:
        results = await build_welcome_translations(
            template, source, translate_target, guild_id=member.guild.id
        )
        display_name = discord.utils.escape_markdown(member.display_name)
        successful = []
        for language, translated in results:
            if translated:
                translated = translated.replace(member.mention, display_name)
                successful.append((language, translated))
            else:
                log.warning(
                    "Welcome translation failed: guild=%s language=%s",
                    member.guild.id,
                    language,
                )

        embed_pages = build_translation_embed_pages(
            successful, LANGUAGE_NAMES, LANGUAGE_FLAGS, LANGUAGE_EMBED_COLORS
        )
        welcome_content = f"🎉 Добро пожаловать, {member.mention}!"

        if not embed_pages:
            await channel.send(
                content=welcome_content,
                allowed_mentions=discord.AllowedMentions(users=[member]),
            )
        else:
            for index, embed_page in enumerate(embed_pages):
                embeds = [
                    discord.Embed(
                        title=item.get("title"),
                        description=item["description"],
                        color=item["color"],
                    )
                    for item in embed_page
                ]
                await channel.send(
                    content=welcome_content if index == 0 else None,
                    embeds=embeds,
                    allowed_mentions=(
                        discord.AllowedMentions(users=[member])
                        if index == 0
                        else discord.AllowedMentions.none()
                    ),
                )
        log.info(
            "MULTILINGUAL WELCOME SENT: member=%s guild=%s channel=%s languages=%s",
            member.id,
            member.guild.id,
            channel.id,
            len(successful),
        )
    except (discord.Forbidden, discord.HTTPException):
        log.exception(
            "Could not send welcome message for member %s in guild %s",
            member.id,
            member.guild.id,
        )
    except Exception:
        log.exception(
            "Unexpected error while preparing welcome message for member %s",
            member.id,
        )


@bot.event
async def on_message(message: discord.Message):
    try:
        await process_activity_points(message)
    except Exception:
        log.exception("Could not process activity points for message %s", message.id)
    await process_message(message, is_edit=False)


@bot.event
async def on_raw_message_edit(payload: discord.RawMessageUpdateEvent):
    # Fetch the current message; cached_message may still contain the old content.
    channel = bot.get_channel(payload.channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(payload.channel_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            return
    if not isinstance(channel, (discord.TextChannel, discord.Thread)):
        return
    try:
        message = await channel.fetch_message(payload.message_id)
    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
        return

    if message.guild is None or message.author.bot:
        return

    log.info("MESSAGE EDIT RECEIVED: message=%s", message.id)
    await process_message(message, is_edit=True)


@bot.event
async def on_raw_message_delete(payload: discord.RawMessageDeleteEvent):
    # Forget the mapping when the original is deleted; translated posts are left intact.
    if translation_messages.pop(str(payload.message_id), None) is not None:
        save_translation_messages()


if __name__ == "__main__":
    bot.run(TOKEN)
