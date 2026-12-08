import asyncio
import hashlib
import html
import io
import json
import logging
import os
import random
import re
import time
from urllib.parse import quote
import unicodedata
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp
import geonamescache
import pycountry
from animal_dictionary import (
    animal_dictionary_stats,
    expand_gbif_animal_dictionary,
    find_animal,
    resolve_gbif_animal,
)
import discord
from discord import app_commands
from discord.ext import commands, tasks
from language_detection import detect_source_language
from image_search_utils import extract_image_urls_from_html
from image_hash_utils import get_perceptual_image_hash, is_duplicate_perceptual_hash
from image_query_filters import (
    contains_non_target_object,
    is_denied_image_query,
    normalize_place_name,
)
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
GECKO_HUNT_MIN_DELAY = 2 * 60 * 60
GECKO_HUNT_MAX_DELAY = 6 * 60 * 60
GECKO_HUNT_DURATION = 5 * 60
GECKO_HUNT_REWARD = 5
TRANSLATION_CACHE_TTL = 30 * 24 * 60 * 60  # 30 days
TRANSLATION_CACHE_MAX_ENTRIES = 5000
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
        log_channel = bot.get_channel(ACTIVITY_LOG_CHANNEL_ID)
        if log_channel is None:
            log_channel = await bot.fetch_channel(ACTIVITY_LOG_CHANNEL_ID)
        if not isinstance(log_channel, discord.TextChannel):
            log.warning("Activity log channel %s is not a text channel", ACTIVITY_LOG_CHANNEL_ID)
            return

        bonus_text = ""
        if task_bonuses:
            labels = {"photo": "photo task", "video": "video task", "social_link": "social link task"}
            bonus_text = "\n" + "\n".join(
                f"🎯 Daily {labels[key]} completed: **+{amount} bonus Catnip**"
                for key, amount in task_bonuses
            )
        await log_channel.send(
            f"🐾 {message.author.mention} shared a post in {message.channel.mention}.\n"
            f"**+{points_added} Catnip** · Balance: **{total} Catnip** {catnip_plant_emojis(total)}"
            f"{bonus_text}",
            allowed_mentions=discord.AllowedMentions.none(),
        )
        log.info(
            "ACTIVITY POINTS AWARDED: guild=%s user=%s message=%s total=%s",
            message.guild.id,
            message.author.id,
            message.id,
            total,
        )
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Could not post activity notice for message %s", message.id)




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

ENTITY_IMAGE_COOLDOWN_SECONDS = 15
last_entity_image_at = {}
entity_image_tasks = set()

# Remember posted image content across restarts to avoid repeated photos.
ENTITY_IMAGE_HISTORY_FILE = DATA_DIR / "entity_image_history.json"
ENTITY_IMAGE_HISTORY_LIMIT = 1000
posted_entity_image_hashes = set()
posted_entity_image_phashes = []
try:
    if ENTITY_IMAGE_HISTORY_FILE.exists():
        with ENTITY_IMAGE_HISTORY_FILE.open("r", encoding="utf-8") as history_file:
            history_data = json.load(history_file)
        # Read the previous SHA-only list format for backward compatibility.
        if isinstance(history_data, list):
            posted_entity_image_hashes = {
                item for item in history_data if isinstance(item, str)
            }
        elif isinstance(history_data, dict):
            posted_entity_image_hashes = set(history_data.get("sha256", []))
            posted_entity_image_phashes = [
                item for item in history_data.get("phash", [])
                if isinstance(item, str)
            ]
except (OSError, json.JSONDecodeError, TypeError):
    log.warning("Could not load entity image history; starting with an empty history")






def remember_entity_image(image_hash, perceptual_hash):
    """Persist bounded exact and perceptual image histories."""
    posted_entity_image_hashes.add(image_hash)
    if perceptual_hash:
        posted_entity_image_phashes.append(perceptual_hash)

    if len(posted_entity_image_hashes) > ENTITY_IMAGE_HISTORY_LIMIT:
        posted_entity_image_hashes.pop()
    posted_entity_image_phashes[:] = posted_entity_image_phashes[-ENTITY_IMAGE_HISTORY_LIMIT:]

    write_json_atomic(
        ENTITY_IMAGE_HISTORY_FILE,
        {
            "sha256": sorted(posted_entity_image_hashes),
            "phash": posted_entity_image_phashes,
        },
        log,
        "Could not save entity image history",
    )


FOOD_IMAGE_PATTERNS = (
    # Russian food names, including common inflected forms.
    (r"\bпицц\w*", "пицца"),
    (r"\bсуши\b", "суши"),
    (r"\bролл\w*", "роллы"),
    (r"\bбургер\w*|\bгамбургер\w*", "бургер"),
    (r"\bхот[\s-]?дог\w*", "хот-дог"),
    (r"\bпельмен\w*", "пельмени"),
    (r"\bвареник\w*", "вареники"),
    (r"\bблин\w*", "блины"),
    (r"\bоладь\w*", "оладьи"),
    (r"\bборщ\w*", "борщ"),
    (r"\bсуп\w*", "суп"),
    (r"\bсалат\w*", "салат"),
    (r"\bмакарон\w*", "макароны"),
    (r"\bпаст\w*", "паста"),
    (r"\bкартошк\w*|\bкартофел\w*", "картофель"),
    (r"\bрис\w*", "рис"),
    (r"\bлапш\w*", "лапша"),
    (r"\bкаша\w*", "каша"),
    (r"\bомлет\w*", "омлет"),
    (r"\bяичниц\w*", "яичница"),
    (r"\bторт\w*", "торт"),
    (r"\bпирог\w*", "пирог"),
    (r"\bпечень\w*", "печенье"),
    (r"\bморожен\w*", "мороженое"),
    (r"\bшоколад\w*", "шоколад"),
    (r"\bконфет\w*", "конфеты"),
    (r"\bпахлав\w*", "пахлава"),
    (r"\bяблок\w*", "яблоко"),
    (r"\bбанан\w*", "банан"),
    (r"\bапельсин\w*", "апельсин"),
    (r"\bклубник\w*", "клубника"),
    (r"\bарбуз\w*", "арбуз"),
    (r"\bсыр\w*", "сыр"),
    (r"\bхлеб\w*", "хлеб"),
    (r"\bбутерброд\w*", "бутерброд"),
    (r"\bсэндвич\w*", "сэндвич"),
    (r"\bкуриц\w*", "курица"),
    (r"\bрыб\w*", "рыба"),
    (r"\bмяс\w*", "мясо"),
    (r"\bстейк\w*", "стейк"),
    (r"\bшашлык\w*|\bшашлыч\w*", "шашлык"),
    (r"\bколбас\w*", "колбаса"),
    (r"\bсосиск\w*", "сосиски"),
    # Common English food names.
    (r"\bpizza\b", "pizza"),
    (r"\bsushi\b", "sushi"),
    (r"\bburger\b|\bhamburger\b", "burger"),
    (r"\bhot[\s-]?dog\b", "hot dog"),
    (r"\bpasta\b", "pasta"),
    (r"\bnoodles?\b", "noodles"),
    (r"\bpancakes?\b", "pancakes"),
    (r"\bsoup\b", "soup"),
    (r"\bsalad\b", "salad"),
    (r"\bcake\b|\bcakes\b", "cake"),
    (r"\bice[\s-]?cream\b", "ice cream"),
    (r"\bchocolate\b", "chocolate"),
    (r"\bbaklava\b", "baklava"),
    (r"\bapple\b|\bapples\b", "apple"),
    (r"\bbanana\b|\bbananas\b", "banana"),
    (r"\bstrawberr(?:y|ies)\b", "strawberry"),
    (r"\bcheese\b", "cheese"),
    (r"\bbread\b", "bread"),
    (r"\bchicken\b", "chicken"),
    (r"\bfish\b", "fish"),
    (r"\bsteak\b", "steak"),
    (r"\bshashlik\b|\bkebab(s)?\b", "shashlik"),
    # German, French, Italian, Dutch, Spanish and Portuguese basics.
    (r"\bpizza\b", "pizza"),
    (r"\bkuchen\b", "Kuchen"),
    (r"\bkäse\b", "Käse"),
    (r"\bbrot\b", "Brot"),
    (r"\bapfel\b", "Apfel"),
    (r"\bkartoffel\w*", "Kartoffeln"),
    (r"\bfromage\b", "fromage"),
    (r"\bpain\b", "pain"),
    (r"\bgâteau\w*", "gâteau"),
    (r"\bformaggio\b", "formaggio"),
    (r"\bpane\b", "pane"),
    (r"\bgelato\b", "gelato"),
    (r"\bkaas\b", "kaas"),
    (r"\bbrood\b", "brood"),
    (r"\btaart\b", "taart"),
    (r"\bqueso\b", "queso"),
    (r"\bpan\b", "pan"),
    (r"\bpollo\b", "pollo"),
    (r"\bqueijo\b", "queijo"),
    (r"\bpão\b", "pão"),
    (r"\bfrango\b", "frango"),
    # Dutch cuisine: main dishes and savoury snacks.
    (r"\bstamppot\w*", "stamppot"),
    (r"\bhutspot\w*", "hutspot"),
    (r"\berwtensoep\w*|\bsnert\b", "erwtensoep (Dutch pea soup)"),
    (r"\bboerenkool\w*", "boerenkool stamppot"),
    (r"\bandijvie(stamppot)?\b", "andijvie stamppot"),
    (r"\bzuurkool(stamppot)?\b", "zuurkool stamppot"),
    (r"\bhachee\b", "hachee Dutch beef stew"),
    (r"\bhete\s+bliksem\b", "hete bliksem Dutch potato dish"),
    (r"\brookworst\w*", "rookworst Dutch smoked sausage"),
    (r"\bharing\w*|\bmaatjesharing\w*", "Dutch herring"),
    (r"\bkibbeling\w*", "kibbeling Dutch fried fish"),
    (r"\bmosselen\b", "Dutch mussels"),
    (r"\bpaling\w*", "Dutch smoked eel"),
    (r"\bbitterballen?\b", "bitterballen Dutch snack"),
    (r"\bkroketten?\b", "Dutch kroket"),
    (r"\bfrikandellen?\b", "frikandel Dutch snack"),
    (r"\bkaassouffl[eé]\w*", "kaassouffle Dutch snack"),
    (r"\bpatat\b|\bfriet\b", "Dutch patat fries"),
    # Dutch pancakes, pastries, sweets and bakery.
    (r"\bpannenkoeken?\b", "Dutch pannenkoeken"),
    (r"\bpoffertjes\b", "poffertjes Dutch mini pancakes"),
    (r"\bstroopwafels?\b", "stroopwafel"),
    (r"\boliebollen\b|\boliebollen\w*", "oliebollen Dutch doughnuts"),
    (r"\bappelflappen?\b", "appelflap Dutch apple pastry"),
    (r"\bappelbeignets?\b", "appelbeignet Dutch apple fritter"),
    (r"\bappeltaart\w*", "Dutch appeltaart"),
    (r"\btompoucen?\b", "tompouce Dutch pastry"),
    (r"\bvlaai\w*", "Limburgse vlaai"),
    (r"\bvla\b", "Dutch vla custard"),
    (r"\bspeculaas\w*", "speculaas Dutch spiced biscuit"),
    (r"\bkruidnoten\b", "kruidnoten Dutch spiced cookies"),
    (r"\bpepernoten\b", "pepernoten Dutch sweets"),
    (r"\bontbijtkoek\w*", "ontbijtkoek Dutch breakfast cake"),
    (r"\bboterkoek\w*", "boterkoek Dutch butter cake"),
    (r"\bgevulde\s+koek\b", "gevulde koek Dutch almond pastry"),
    (r"\bbanketstaaf\w*", "banketstaaf Dutch almond pastry"),
    (r"\bkrentenbollen?\b", "krentenbol Dutch currant bun"),
    (r"\bsuikerbrood\w*", "Fries suikerbrood"),
    (r"\bzeeuwse\s+bolus\b|\bbolussen\b", "Zeeuwse bolus"),
    (r"\barnhemse\s+meisjes\b", "Arnhemse meisjes cookies"),
    (r"\bhaagse\s+bluf\b", "Haagse bluf Dutch dessert"),
    (r"\bwentelteefjes\b", "wentelteefjes Dutch French toast"),
    (r"\bbeschuit\s+met\s+muisjes\b", "beschuit met muisjes"),
)


def extract_food_image_query(text):
    """Return a canonical food name when a known food is mentioned in a sentence."""
    for pattern, query in FOOD_IMAGE_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE | re.UNICODE):
            return query
    return None



FOOD_ONTOLOGY_API = "https://www.ebi.ac.uk/ols4/api/search"
FOOD_TAXON_CACHE_SECONDS = 60 * 60
food_taxon_cache = {}
food_taxon_semaphore = asyncio.Semaphore(2)


def get_unknown_food_candidate(text):
    """Accept only short standalone food names not found in the built-in dictionary."""
    candidate = unicodedata.normalize("NFKC", text).strip()
    candidate = candidate.strip(" \t\r\n.,!?;:()[]{}«»'“”")
    words = candidate.split()
    if not 1 <= len(words) <= 4 or any(len(word) < 2 for word in words):
        return None

    # Common objects and household terms must never be treated as dishes.
    blocked_non_food = {
        "кран", "сифон", "стекло", "стакан", "тарелка", "ложка",
        "вилка", "нож", "раковина", "труба", "болт", "гайка",
        "кирпич", "бумага", "телефон", "компьютер",
        "tap", "faucet", "siphon", "glass", "plate", "spoon",
        "fork", "knife", "sink", "pipe", "bolt", "nut",
    }
    if any(word.casefold() in blocked_non_food for word in words):
        return None

    non_name_words = {
        "я", "ты", "он", "она", "мы", "вы", "они", "мне", "меня",
        "мой", "моя", "мои", "и", "а", "но", "в", "во", "на", "к",
        "из", "за", "по", "для", "с", "со", "у", "о", "от", "до",
        "это", "вот", "там", "тут", "здесь", "как", "что", "где",
        "когда", "почему", "зачем", "кто", "привет", "спасибо",
        "пожалуйста", "доброе", "утро", "день", "вечер", "ночь",
        "hello", "hi", "hey", "the", "a", "an", "and", "but",
        "i", "you", "we", "they", "my", "your", "what", "where",
        "when", "why", "how", "please", "thanks",
    }
    if any(word.casefold() in non_name_words for word in words):
        return None
    if not re.fullmatch(r"[\wÀ-ÿА-Яа-яЁё'’ -]+", candidate, flags=re.UNICODE):
        return None
    return candidate


async def is_food_taxon(candidate):
    """Confirm unfamiliar dish or food names against the public FoodOn ontology."""
    cache_key = unicodedata.normalize("NFKC", candidate).casefold()
    cached = food_taxon_cache.get(cache_key)
    now = time.monotonic()
    if cached and now - cached[0] < FOOD_TAXON_CACHE_SECONDS:
        return cached[1]

    if HTTP_SESSION is None or HTTP_SESSION.closed:
        return False

    try:
        async with food_taxon_semaphore:
            async with HTTP_SESSION.get(
                FOOD_ONTOLOGY_API,
                params={
                    "ontology": "foodon",
                    "q": candidate,
                    "rows": 20,
                },
                headers={
                    "Accept": "application/json",
                    "User-Agent": "PolyLizard Discord bot (food name validation)",
                },
                timeout=aiohttp.ClientTimeout(total=7),
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)

        docs = payload.get("response", {}).get("docs", [])
        normalized_candidate = re.sub(
            r"\s+", " ", unicodedata.normalize("NFKC", candidate).casefold()
        ).strip()
        is_food = False
        for doc in docs:
            labels = [doc.get("label", "")]
            synonyms = doc.get("synonyms") or []
            if isinstance(synonyms, list):
                labels.extend(synonyms)
            for label in labels:
                normalized_label = re.sub(
                    r"\s+", " ", unicodedata.normalize("NFKC", str(label)).casefold()
                ).strip()
                if normalized_label == normalized_candidate:
                    is_food = True
                    break
            if is_food:
                break

        food_taxon_cache[cache_key] = (time.monotonic(), is_food)
        log.info(
            "FOOD TAXON CHECK: candidate=%r food=%s results=%d",
            candidate, is_food, len(docs)
        )
        return is_food
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, TypeError) as error:
        log.warning("FOOD TAXON CHECK FAILED for %r: %s", candidate, error)
        return False


async def extract_dynamic_food_image_query(text):
    """Recognize unfamiliar foods using the FoodOn ontology only."""
    candidate = get_unknown_food_candidate(text)
    if not candidate:
        return None
    if await is_food_taxon(candidate):
        return candidate


ANIMAL_IMAGE_PATTERNS = (
    # Russian animal breeds: dogs.
    (r"\bлабрадор(?:-ретривер)?\w*", "лабрадор ретривер собака"),
    (r"\bголден[- ]?ретривер\w*|\bзолотист(?:ый|ого|ому|ым|ом)\s+ретривер\w*", "золотистый ретривер собака"),
    (r"\bнемецк(?:ая|ой|ую|ую|им|ом)?\s+овчарк\w*|\bовчарк\w*", "немецкая овчарка собака"),
    (r"\bкорги\w*", "корги собака"),
    (r"\bхаски\w*", "сибирский хаски собака"),
    (r"\bсамоед\w*", "самоедская собака"),
    (r"\bтакс\w*", "такса собака"),
    (r"\bшпиц\w*", "померанский шпиц собака"),
    (r"\bчихуахуа\w*", "чихуахуа собака"),
    (r"\bдалматин\w*", "далматинец собака"),
    (r"\bдоберман\w*", "доберман собака"),
    (r"\bротвейлер\w*", "ротвейлер собака"),
    (r"\bбульдог\w*", "бульдог собака"),
    (r"\bфранцузск(?:ий|ого|ому|им|ом)?\s+бульдог\w*", "французский бульдог собака"),
    (r"\bмопс\w*", "мопс собака"),
    (r"\bпудел\w*", "пудель собака"),
    (r"\bбигл\w*", "бигль собака"),
    (r"\bбоксер\w*", "боксер собака"),
    (r"\bсенбернар\w*", "сенбернар собака"),
    (r"\bньюфаундленд\w*", "ньюфаундленд собака"),
    (r"\bджек[- ]?рассел(?:-терьер)?\w*", "джек-рассел-терьер собака"),
    (r"\bйоркширск(?:ий|ого|ому|им|ом)?\s+терьер\w*|\bйорк\w*", "йоркширский терьер собака"),
    (r"\bшиба[- ]?ину\w*", "шиба-ину собака"),
    (r"\bакита[- ]?ину\w*", "акита-ину собака"),
    (r"\bбордер[- ]?колли\w*", "бордер-колли собака"),
    (r"\bколли\w*", "колли собака"),
    (r"\bвеймаран\w*", "веймаранер собака"),
    (r"\bмальтипу\w*", "мальтипу собака"),
    # Russian animal breeds: cats.
    (r"\bмейн[- ]?кун\w*", "мейн-кун кошка"),
    (r"\bбританск(?:ая|ой|ую|ими|их)?\s+короткош[её]рстн\w*", "британская короткошёрстная кошка"),
    (r"\bшотландск(?:ая|ой|ую|ими|их)?\s+вислоух\w*", "шотландская вислоухая кошка"),
    (r"\bсфинкс\w*", "сфинкс кошка"),
    (r"\bбенгальск(?:ая|ой|ую|ими|их)?\s+кошк\w*", "бенгальская кошка"),
    (r"\bсиамск(?:ая|ой|ую|ими|их)?\s+кошк\w*", "сиамская кошка"),
    (r"\bперсидск(?:ая|ой|ую|ими|их)?\s+кошк\w*", "персидская кошка"),
    (r"\bрэгдолл\w*", "рэгдолл кошка"),
    (r"\bабиссинск(?:ая|ой|ую|ими|их)?\s+кошк\w*", "абиссинская кошка"),
    (r"\bрусск(?:ая|ой|ую|ими|их)?\s+голуб(?:ая|ой|ую)\s+кошк\w*", "русская голубая кошка"),
    (r"\bбирманск(?:ая|ой|ую|ими|их)?\s+кошк\w*", "бирманская кошка"),
    (r"\bсибирск(?:ая|ой|ую|ими|их)?\s+кошк\w*", "сибирская кошка"),
    # Russian horse, rabbit and livestock breeds.
    (r"\bарабск(?:ая|ой|ую|ими|их)?\s+лошад\w*", "арабская лошадь"),
    (r"\bорловск(?:ий|ого|ому|им|ом)?\s+рысак\w*", "орловский рысак лошадь"),
    (r"\bфриз(?:ская|ской|скую)?\s+лошад\w*", "фризская лошадь"),
    (r"\bангол(?:ьск)?ск(?:ий|ая|ого|ой)?\s+кролик\w*", "ангорский кролик"),
    (r"\bрекс\w*", "кролик рекс"),
    (r"\bголштинск(?:ая|ой|ую)?\s+коров\w*", "голштинская корова"),
    # English animal breeds: dogs.
    (r"\bgolden\s+retriever(s)?\b", "golden retriever dog"),
    (r"\blabrador\s+retriever(s)?\b|\blabrador(s)?\b", "labrador retriever dog"),
    (r"\bgerman\s+shepherd(s)?\b", "German shepherd dog"),
    (r"\bborder\s+collie(s)?\b", "border collie dog"),
    (r"\baustralian\s+shepherd(s)?\b", "Australian shepherd dog"),
    (r"\bsiberian\s+husky(ies)?\b|\bhusk(?:y|ies)\b", "Siberian husky dog"),
    (r"\bcorgi(s)?\b", "corgi dog"),
    (r"\bdachshund(s)?\b", "dachshund dog"),
    (r"\bbeagle(s)?\b", "beagle dog"),
    (r"\bpoodle(s)?\b", "poodle dog"),
    (r"\bpomeranian(s)?\b", "Pomeranian dog"),
    (r"\bchihuahua(s)?\b", "Chihuahua dog"),
    (r"\bdalmatian(s)?\b", "Dalmatian dog"),
    (r"\bdoberman(s)?\b", "Doberman dog"),
    (r"\brot(t)?weiler(s)?\b", "Rottweiler dog"),
    (r"\bboxer(s)?\b", "boxer dog"),
    (r"\bpug(s)?\b", "pug dog"),
    (r"\bbulldog(s)?\b|\bfrench\s+bulldog(s)?\b", "bulldog dog"),
    (r"\bshiba\s+inu(s)?\b", "Shiba Inu dog"),
    (r"\bakita\s+inu(s)?\b", "Akita Inu dog"),
    (r"\bjack\s+russell\s+terrier(s)?\b", "Jack Russell terrier dog"),
    (r"\byorkshire\s+terrier(s)?\b", "Yorkshire terrier dog"),
    (r"\bsamoyed(s)?\b", "Samoyed dog"),
    (r"\bsaint\s+bernard(s)?\b", "Saint Bernard dog"),
    (r"\bnewfoundland(s)?\b", "Newfoundland dog"),
    # English animal breeds: cats.
    (r"\bmaine\s+coon(s)?\b", "Maine Coon cat"),
    (r"\bbritish\s+shorthair(s)?\b", "British Shorthair cat"),
    (r"\bscottish\s+fold(s)?\b", "Scottish Fold cat"),
    (r"\bsphynx(es)?\b", "Sphynx cat"),
    (r"\bbengal\s+cat(s)?\b|\bbengal(s)?\b", "Bengal cat"),
    (r"\bsiamese\s+cat(s)?\b|\bsiamese\b", "Siamese cat"),
    (r"\bpersian\s+cat(s)?\b|\bpersian\b", "Persian cat"),
    (r"\bragdoll(s)?\b", "Ragdoll cat"),
    (r"\babys(s)?inian\s+cat(s)?\b|\babys(s)?inian\b", "Abyssinian cat"),
    (r"\brussian\s+blue(s)?\b", "Russian Blue cat"),
    (r"\bbirman(s)?\b", "Birman cat"),
    (r"\bsiberian\s+cat(s)?\b", "Siberian cat"),
    # English horse and rabbit breeds.
    (r"\barabian\s+horse(s)?\b", "Arabian horse"),
    (r"\bfriesian\s+horse(s)?\b|\bfriesian(s)?\b", "Friesian horse"),
    (r"\bshire\s+horse(s)?\b|\bshire(s)?\b", "Shire horse"),
    (r"\bdutch\s+warmblood(s)?\b", "Dutch Warmblood horse"),
    (r"\bangora\s+rabbit(s)?\b", "Angora rabbit"),
    (r"\brex\s+rabbit(s)?\b", "Rex rabbit"),
    # Existing general animal names.
    # Russian
    (r"\bкошк\w*", "кошка"), (r"\bкот(?:а|у|ом|е|ы|ов|ам|ами|ах)?\b", "кот"),
    (r"\bсобак\w*", "собака"), (r"\bщен\w*", "щенок"),
    (r"\bмедвед\w*", "медведь"), (r"\bлиса\b|\bлис[аыуеой]\b", "лиса"),
    (r"\bволк\w*", "волк"), (r"\bзайц\w*|\bкролик\w*", "кролик"),
    (r"\bёж\w*|\bеж\w*", "ёж"), (r"\bёжик\w*|\bежик\w*", "ёжик"),
    (r"\bтигр\w*", "тигр"), (r"\bльв\w*", "лев"),
    (r"\bслон\w*", "слон"), (r"\bжираф\w*", "жираф"),
    (r"\bобезьян\w*", "обезьяна"), (r"\bшимпанзе\b", "шимпанзе"),
    (r"\bгорилл\w*", "горилла"), (r"\bпанд\w*", "панда"),
    (r"\bкоал\w*", "коала"), (r"\bкенгуру\b", "кенгуру"),
    (r"\bкапибар\w*", "капибара"), (r"\bвыдр\w*", "выдра"),
    (r"\bбобр\w*", "бобр"), (r"\bбелк\w*", "белка"),
    (r"\bмыш\w*", "мышь"), (r"\bкры[сс]\w*", "крыса"),
    (r"\bхомяк\w*", "хомяк"), (r"\bлетуч\w+\s+мыш\w*", "летучая мышь"),
    (r"\bпингвин\w*", "пингвин"), (r"\bфламинг\w*", "фламинго"),
    (r"\bпопуга\w*", "попугай"), (r"\bсова\b|\bсовы\b", "сова"),
    (r"\bор[её]л\w*", "орёл"), (r"\bворон\w*", "ворон"),
    (r"\bутк\w*", "утка"), (r"\bгус\w*", "гусь"),
    (r"\bкуриц\w*", "курица"), (r"\bпетух\w*", "петух"),
    (r"\bлошад\w*", "лошадь"), (r"\bкоров\w*", "корова"),
    (r"\bовц\w*", "овца"), (r"\bкоз[аы]\w*", "коза"),
    (r"\bсвин\w*", "свинья"), (r"\bдельфин\w*", "дельфин"),
    (r"\bкит\w*", "кит"), (r"\bакул\w*", "акула"),
    (r"\bосьминог\w*", "осьминог"), (r"\bчерепах\w*", "черепаха"),
    (r"\bкрокодил\w*", "крокодил"), (r"\bваран\w*", "варан"), (r"\bзме[яи]\w*", "змея"),
    (r"\bящериц\w*", "ящерица"), (r"\bлягуш\w*", "лягушка"),
    (r"\bрыб\w*", "рыба"),
    # English
    (r"\bcat(s)?\b", "cat"), (r"\bdog(s)?\b", "dog"),
    (r"\bfox(es)?\b", "fox"), (r"\bbear(s)?\b", "bear"),
    (r"\bwolf\b", "wolf"), (r"\brabbit(s)?\b", "rabbit"),
    (r"\bhedgehog(s)?\b", "hedgehog"), (r"\btiger(s)?\b", "tiger"),
    (r"\blion(s)?\b", "lion"), (r"\belephant(s)?\b", "elephant"),
    (r"\bgiraffe(s)?\b", "giraffe"), (r"\bmonkey(s)?\b", "monkey"),
    (r"\bpanda(s)?\b", "panda"), (r"\bkoala(s)?\b", "koala"),
    (r"\bkangaroo(s)?\b", "kangaroo"), (r"\bcapybara(s)?\b", "capybara"),
    (r"\botter(s)?\b", "otter"), (r"\bbeaver(s)?\b", "beaver"),
    (r"\bsquirrel(s)?\b", "squirrel"), (r"\bmouse\b|\bmice\b", "mouse"),
    (r"\brat(s)?\b", "rat"), (r"\bhamster(s)?\b", "hamster"),
    (r"\bpenguin(s)?\b", "penguin"), (r"\bowl(s)?\b", "owl"),
    (r"\bparrot(s)?\b", "parrot"), (r"\bduck(s)?\b", "duck"),
    (r"\bhorse(s)?\b", "horse"), (r"\bcow(s)?\b", "cow"),
    (r"\bpig(s)?\b", "pig"), (r"\bdolphin(s)?\b", "dolphin"),
    (r"\bwhale(s)?\b", "whale"), (r"\bshark(s)?\b", "shark"),
    (r"\bturtle(s)?\b", "turtle"), (r"\bcrocodile(s)?\b", "crocodile"),
    (r"\bmonitor\s+lizard(s)?\b", "monitor lizard"),
    (r"\bsnake(s)?\b", "snake"), (r"\bfrog(s)?\b", "frog"),
    (r"\bfish\b", "fish"),
)

# Global offline gazetteer: GeoNames cities + ISO country names.
# Keep the hand-written aliases for common Russian names and local spellings.
PLACE_IMAGE_ALIASES = {
    "россия", "russia", "нидерланды", "netherlands", "holland",
    "германия", "germany", "франция", "france", "италия", "italy",
    "испания", "spain", "португалия", "portugal", "бельгия", "belgium",
    "австрия", "austria", "швейцария", "switzerland", "польша", "poland",
    "украина", "ukraine", "беларусь", "belarus", "чехия", "czechia",
    "czech republic", "сша", "usa", "united states", "америка",
    "canada", "канада", "мексика", "mexico", "бразилия", "brazil",
    "аргентина", "argentina", "япония", "japan", "китай", "china",
    "индия", "india", "австралия", "australia", "новая зеландия",
    "new zealand", "египет", "egypt", "турция", "turkey", "türkiye",
    "греция", "greece", "швеция", "sweden", "норвегия", "norway",
    "финляндия", "finland", "дания", "denmark", "ирландия", "ireland",
    "великобритания", "united kingdom", "uk", "англия", "england",
    "шотландия", "scotland", "южная корея", "south korea",
    "северная корея", "north korea", "таиланд", "thailand",
    "вьетнам", "vietnam", "индонезия", "indonesia", "юар",
    "south africa", "марокко", "morocco", "израиль", "israel",
    # Russian names and common aliases for cities.
    # Varese is not always included in the GeoNames city cache; include its
    # Italian spelling and common Russian forms (including the locative case).
    "varese", "варезе", "варесе",
    "детройт", "амстердам", "роттердам", "гаага", "утрехт",
    "эйдховен", "берлин", "мюнхен", "гамбург", "париж", "рим",
    "милан", "мадрид", "барселона", "лиссабон", "лондон",
    "манчестер", "дублин", "брюссель", "варшава", "краков",
    "прага", "вена", "цюрих", "женева", "стокгольм", "осло",
    "копенгаген", "хельсинки", "афины", "стамбул", "анкара",
    "нью-йорк", "лос-анджелес", "чикаго", "сан-франциско",
    "вашингтон", "бостон", "майами", "торонто", "ванкувер",
    "мехико", "токио", "осака", "пекин", "шанхай", "сеул",
    "сингапур", "дубай", "каир", "москва", "санкт-петербург",
    "ереван",
}

PLACE_NAMES_CACHE_FILE = DATA_DIR / "place_names_cache.json"
GEONAMES_CITIES_URL = "https://download.geonames.org/export/dump/cities500.zip"
GEONAMES_COUNTRIES_URL = "https://download.geonames.org/export/dump/countryInfo.txt"
PLACE_DATA_REFRESH_SECONDS = 7 * 24 * 60 * 60
PLACE_DATA_MAX_BYTES = 35 * 1024 * 1024
PLACE_DATA_REFRESH_TASK = None


def load_global_place_names():
    """Load local country and city names plus the last downloaded GeoNames cache."""
    names = set(PLACE_IMAGE_ALIASES)
    try:
        for country in pycountry.countries:
            names.add(normalize_place_name(country.name))
            for attr in ("official_name", "common_name"):
                value = getattr(country, attr, None)
                if value:
                    names.add(normalize_place_name(value))
    except Exception:
        log.exception("Could not load country names from pycountry")

    try:
        city_cache = geonamescache.GeonamesCache()
        for city in city_cache.get_cities().values():
            name = city.get("name")
            if name:
                names.add(normalize_place_name(name))
    except Exception:
        log.exception("Could not load city names from GeoNames cache")

    # Keep the previously downloaded dataset available immediately after restart.
    try:
        with PLACE_NAMES_CACHE_FILE.open("r", encoding="utf-8") as cache_file:
            cached = json.load(cache_file)
        cached_names = cached.get("names", []) if isinstance(cached, dict) else []
        if isinstance(cached_names, list):
            names.update(
                normalized for item in cached_names
                if isinstance(item, str)
                and (normalized := normalize_place_name(item))
            )
    except FileNotFoundError:
        pass
    except (OSError, json.JSONDecodeError, TypeError):
        log.exception("Could not load cached GeoNames place names")

    log.info("PLACE DATABASE LOADED: %s names", len(names))
    return names


def parse_geonames_cities_archive(archive_bytes):
    """Extract city names and a bounded set of multilingual alternate names."""
    names = set()
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        data_file = next(
            (name for name in archive.namelist() if name.lower().endswith(".txt")),
            None,
        )
        if not data_file:
            raise ValueError("GeoNames cities archive contains no text dataset")
        with archive.open(data_file) as source:
            for raw_line in source:
                fields = raw_line.decode("utf-8", errors="replace").rstrip("\r\n").split("\t")
                if len(fields) < 4:
                    continue
                # cities500 contains populated places. Keep canonical names,
                # ASCII spellings, and up to eight alternate-language forms.
                candidates = [fields[1], fields[2], *fields[3].split(",")[:8]]
                for candidate in candidates:
                    normalized = normalize_place_name(candidate)
                    if normalized and len(normalized) <= 80:
                        names.add(normalized)
    return names


async def download_place_source(url, max_bytes=PLACE_DATA_MAX_BYTES):
    if HTTP_SESSION is None or HTTP_SESSION.closed:
        raise RuntimeError("HTTP session is not ready")
    timeout = aiohttp.ClientTimeout(total=120, connect=15, sock_read=45)
    async with HTTP_SESSION.get(
        url,
        timeout=timeout,
        headers={"User-Agent": "PolyLizard/1.0 (city and country name index)"},
    ) as response:
        response.raise_for_status()
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > max_bytes:
            raise ValueError(f"Place dataset is too large: {content_length} bytes")
        data = await response.read()
        if len(data) > max_bytes:
            raise ValueError(f"Place dataset exceeded {max_bytes} bytes")
        return data


async def refresh_global_place_names(force=False):
    """Refresh city aliases from GeoNames weekly; local indexes remain the fallback."""
    try:
        if not force and PLACE_NAMES_CACHE_FILE.exists():
            age = time.time() - PLACE_NAMES_CACHE_FILE.stat().st_mtime
            if age < PLACE_DATA_REFRESH_SECONDS:
                log.info("GEONAMES PLACE DATA: cached dataset is fresh (age=%ss)", int(age))
                return

        log.info("GEONAMES PLACE DATA: downloading cities500 and countryInfo")
        archive_bytes = await download_place_source(GEONAMES_CITIES_URL)
        refreshed_names = parse_geonames_cities_archive(archive_bytes)

        # countryInfo is a compact independent country-name source. pycountry
        # remains the primary offline ISO country catalogue.
        try:
            country_data = await download_place_source(
                GEONAMES_COUNTRIES_URL, max_bytes=2 * 1024 * 1024
            )
            for line in country_data.decode("utf-8", errors="replace").splitlines():
                if not line or line.startswith("#"):
                    continue
                fields = line.split("\t")
                if len(fields) > 5:
                    for value in (fields[4], fields[5]):
                        normalized = normalize_place_name(value)
                        if normalized:
                            refreshed_names.add(normalized)
        except Exception:
            log.exception("Could not refresh GeoNames countryInfo; keeping existing country catalogue")

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temporary = PLACE_NAMES_CACHE_FILE.with_suffix(".json.tmp")
        with temporary.open("w", encoding="utf-8") as cache_file:
            json.dump(
                {"source": "GeoNames cities500 + countryInfo", "updated_at": int(time.time()),
                 "names": sorted(refreshed_names)},
                cache_file,
                ensure_ascii=False,
                separators=(",", ":"),
            )
        temporary.replace(PLACE_NAMES_CACHE_FILE)
        PLACE_IMAGE_NAMES.update(refreshed_names)
        log.info(
            "GEONAMES PLACE DATA: refreshed %s names; total place index=%s",
            len(refreshed_names), len(PLACE_IMAGE_NAMES),
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        log.exception("GEONAMES PLACE DATA: refresh failed; local and cached indexes remain active")


PLACE_IMAGE_NAMES = load_global_place_names()

def extract_place_image_query(text):
    """Recognize known cities/countries as standalone names or in sentences."""
    cleaned = text.strip()
    blocked_non_places = {
        "кран", "сифон", "стекло", "стакан", "тарелка", "ложка",
        "вилка", "нож", "раковина", "труба", "болт", "гайка",
        "кирпич", "бумага", "телефон", "компьютер",
        "tap", "faucet", "siphon", "glass", "plate", "spoon",
        "fork", "knife", "sink", "pipe", "bolt", "nut",
    }
    normalized = normalize_place_name(cleaned)
    if normalized in blocked_non_places:
        return None
    if normalized in PLACE_IMAGE_NAMES:
        return cleaned.strip(" \t\r\n.,!?;:()[]{}«»'“”")

    # Scan up to four adjacent words, matching the offline global gazetteer.
    tokens = list(re.finditer(r"[A-Za-zÀ-ÖØ-öø-ÿА-Яа-яЁё0-9'’.-]+", cleaned))
    location_prepositions = {
        "в", "во", "из", "около", "рядом", "к", "на", "до", "через",
        "to", "in", "into", "from", "near", "at", "nach", "aus", "à",
        "au", "en", "vers", "naar", "van",
    }
    candidates = []
    for i in range(len(tokens)):
        for width in range(1, min(4, len(tokens) - i) + 1):
            candidate = " ".join(match.group(0) for match in tokens[i:i + width])
            key = normalize_place_name(candidate)
            if key in blocked_non_places:
                continue
            if key not in PLACE_IMAGE_NAMES:
                continue
            previous = tokens[i - 1].group(0).casefold() if i else ""
            starts_upper = tokens[i].group(0)[:1].isupper()
            # In running text accept a place only when it is grammatically
            # introduced as a location. Capitalization alone is not enough:
            # artists, brands and people can also be capitalized.
            if previous in location_prepositions:
                candidates.append((i, width, candidate))
    if not candidates:
        return None
    # Prefer the longest matching place name, then the last occurrence.
    _, _, result = max(candidates, key=lambda item: (item[1], item[0]))
    return result

ANIMAL_DESCRIPTOR_PATTERNS = (
    # Russian descriptions and common inflections.
    (r"\bзл(?:ой|ая|ое|ые|ого|ую|ым|ыми|ых)\b|\bсердит\w*", "злой"),
    (r"\bагрессивн\w*", "агрессивный"),
    (r"\bмил(?:ый|ая|ое|ые|ого|ую|ым|ыми|ых)\b|\bсимпатичн\w*", "милый"),
    (r"\bдобр\w*", "добрый"),
    (r"\bспящ\w*|\bсонн\w*", "спящий"),
    (r"\bпушист\w*", "пушистый"),
    (r"\bрыж\w*", "рыжий"),
    (r"\bж[её]лт\w*", "жёлтая"),
    (r"\bч[её]рн\w*", "чёрный"),
    (r"\bбел\w*", "белый"),
    (r"\bполосат\w*", "полосатый"),
    (r"\bиспуганн\w*|\bнапуганн\w*", "испуганный"),
    (r"\bгрустн\w*", "грустный"),
    (r"\bвес[её]л\w*", "весёлый"),
    (r"\bголодн\w*", "голодный"),
    (r"\bмаленьк\w*|\bкрошечн\w*", "маленький"),
    (r"\bбольш\w*|\bогромн\w*", "большой"),
    (r"\bмокр\w*", "мокрый"),
    (r"\bмокр\w*", "мокрый"),
    # English descriptions.
    (r"\bangry\b|\bgrumpy\b|\bmad\b", "angry"),
    (r"\baggressive\b", "aggressive"),
    (r"\bcute\b|\bad(or)?able\b", "cute"),
    (r"\bfriendly\b|\bgentle\b", "friendly"),
    (r"\bsleeping\b|\bsleepy\b", "sleeping"),
    (r"\bfluffy\b|\bfurry\b", "fluffy"),
    (r"\bginger\b|\bred\b", "ginger"),
    (r"\byellow\b", "yellow"),
    (r"\bblack\b", "black"),
    (r"\bwhite\b", "white"),
    (r"\bstriped\b", "striped"),
    (r"\bscared\b|\bfrightened\b", "scared"),
    (r"\bsad\b", "sad"),
    (r"\bhappy\b|\bcheerful\b", "happy"),
    (r"\bhungry\b", "hungry"),
    (r"\btiny\b|\bsmall\b", "small"),
    (r"\bbig\b|\blarge\b|\bhuge\b", "big"),
    (r"\bwet\b", "wet"),
)

def extract_animal_image_query(text):
    """Recognize local multilingual animal names and preserve known descriptors."""
    descriptors = []
    for pattern, canonical in ANIMAL_DESCRIPTOR_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE | re.UNICODE):
            if canonical not in descriptors:
                descriptors.append(canonical)

    # Check the local dictionary using the complete message after removing
    # known descriptors. Exact matching prevents accidental sentence matches.
    dictionary_candidate = unicodedata.normalize("NFKC", text).strip()
    for pattern, _canonical in ANIMAL_DESCRIPTOR_PATTERNS:
        dictionary_candidate = re.sub(
            pattern, " ", dictionary_candidate,
            flags=re.IGNORECASE | re.UNICODE
        )
    dictionary_candidate = re.sub(r"\s+", " ", dictionary_candidate).strip()
    dictionary_match = find_animal(dictionary_candidate)
    if dictionary_match:
        return " ".join(descriptors + [dictionary_match["image_query"]])

    # Keep existing breed and animal patterns as a compatibility layer.
    animal = None
    for pattern, query in ANIMAL_IMAGE_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE | re.UNICODE):
            animal = query
            break
    if not animal:
        return None

    return " ".join(descriptors + [animal])


def extract_entity_image_query(text):
    """Allow image searches only for food, recognized animals, cities and countries."""
    cleaned = text.strip()
    if is_denied_image_query(cleaned) or contains_non_target_object(cleaned):
        return None

    food_query = extract_food_image_query(cleaned)
    if food_query:
        return food_query

    animal_query = extract_animal_image_query(cleaned)
    if animal_query:
        return animal_query

    return extract_place_image_query(cleaned)



ANIMAL_TAXON_API = "https://api.inaturalist.org/v1/taxa/autocomplete"
ANIMAL_TAXON_CACHE_SECONDS = 60 * 60
animal_taxon_cache = {}
animal_taxon_semaphore = asyncio.Semaphore(2)
ANIMAL_ICONIC_TAXA = {
    "Animalia", "Mammalia", "Aves", "Reptilia", "Amphibia",
    "Actinopterygii", "Arachnida", "Insecta", "Mollusca",
}

# Curated animal names that should not depend on fuzzy external taxonomy results.
KNOWN_ANIMAL_IMAGE_ALIASES = {
    "тарантул", "тарантулы", "tarantula", "tarantulas",
    "tarantola", "tarantole", "vogelspin", "vogelspinnen",
}


def get_unknown_animal_candidate(text):
    """Extract a short animal-name candidate, optionally preceded by a known descriptor."""
    candidate = unicodedata.normalize("NFKC", text).strip()
    candidate = re.sub(r"^[^\wÀ-ÿА-Яа-яЁё]+|[^\wÀ-ÿА-Яа-яЁё]+$", "", candidate)
    for pattern, _canonical in ANIMAL_DESCRIPTOR_PATTERNS:
        candidate = re.sub(pattern, " ", candidate, flags=re.IGNORECASE | re.UNICODE)
    candidate = re.sub(r"\s+", " ", candidate).strip()
    words = candidate.split()
    if not 1 <= len(words) <= 3:
        return None
    if any(len(word) < 2 for word in words):
        return None
    if not re.fullmatch(r"[\wÀ-ÿА-Яа-яЁё'’ -]+", candidate, flags=re.UNICODE):
        return None
    return candidate


async def is_animal_taxon(candidate):
    """Confirm unfamiliar animal names against iNaturalist's public taxonomy."""
    cache_key = unicodedata.normalize("NFKC", candidate).casefold()
    cached = animal_taxon_cache.get(cache_key)
    now = time.monotonic()
    if cached and now - cached[0] < ANIMAL_TAXON_CACHE_SECONDS:
        return cached[1]

    if HTTP_SESSION is None or HTTP_SESSION.closed:
        return False

    try:
        async with animal_taxon_semaphore:
            async with HTTP_SESSION.get(
                ANIMAL_TAXON_API,
                params={
                    "q": candidate,
                    "locale": "ru",
                    "is_active": "true",
                    "per_page": 10,
                },
                headers={
                    "Accept": "application/json",
                    "User-Agent": "PolyLizard Discord bot (animal name validation)",
                },
                timeout=aiohttp.ClientTimeout(total=6),
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)

        taxa = payload if isinstance(payload, list) else payload.get("results", [])
        normalized_candidate = re.sub(
            r"\s+", " ", unicodedata.normalize("NFKC", candidate).casefold()
        ).strip()
        is_animal = False
        exact_matches = 0

        # iNaturalist autocomplete is fuzzy: never accept an unrelated animal
        # merely because it appears somewhere in the search results.
        for taxon in taxa[:10]:
            iconic = taxon.get("iconic_taxon") or {}
            iconic_name = (
                iconic.get("name") if isinstance(iconic, dict) else None
            ) or taxon.get("iconic_taxon_name")
            if iconic_name not in ANIMAL_ICONIC_TAXA:
                continue

            accepted_names = (
                taxon.get("preferred_common_name"),
                taxon.get("name"),
            )
            exact_match = any(
                name
                and re.sub(
                    r"\s+", " ",
                    unicodedata.normalize("NFKC", str(name)).casefold()
                ).strip() == normalized_candidate
                for name in accepted_names
            )
            if exact_match:
                exact_matches += 1
                is_animal = True
                break

        animal_taxon_cache[cache_key] = (time.monotonic(), is_animal)
        log.info(
            "ANIMAL TAXON CHECK: candidate=%r animal=%s exact_matches=%d results=%d",
            candidate, is_animal, exact_matches, len(taxa)
        )
        return is_animal
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, TypeError) as error:
        log.warning("ANIMAL TAXON CHECK FAILED for %r: %s", candidate, error)
        return False


async def extract_dynamic_animal_image_query(text):
    """Recognize only short, standalone unfamiliar animal names."""
    candidate = get_unknown_animal_candidate(text)
    if not candidate:
        return None

    # Do not let an animal-like word embedded in an ordinary sentence
    # trigger an image. Known conversational words are never candidates.
    blocked_words = {
        "я", "ты", "он", "она", "оно", "мы", "вы", "они", "мне", "меня",
        "мой", "моя", "мои", "и", "а", "но", "да", "нет", "не", "в", "во",
        "на", "к", "из", "за", "по", "для", "с", "со", "у", "о", "от", "до",
        "как", "что", "где", "когда", "почему", "зачем", "кто", "это", "вот",
        "там", "тут", "здесь", "привет", "спасибо", "пожалуйста", "доброе",
        "утро", "день", "вечер", "ночь", "hello", "hi", "hey", "the", "a",
        "an", "and", "but", "or", "i", "you", "we", "they", "my", "your",
        "what", "where", "when", "why", "how", "please", "thanks",
    }
    if any(word.casefold() in blocked_words for word in candidate.split()):
        return None

    normalized_text = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip()
    normalized_text = normalized_text.strip(".,!?;:()[]{}«»'“”").casefold()
    if candidate.casefold() in KNOWN_ANIMAL_IMAGE_ALIASES and normalized_text == candidate.casefold():
        log.info("CURATED ANIMAL IMAGE MATCH: candidate=%r", candidate)
        return candidate

    # First check whether a known animal name is embedded in a short
    # descriptive phrase, e.g. "Лондонский лось". This accepts only a
    # verified dictionary alias, not an arbitrary fuzzy taxonomy result.
    candidate_words = candidate.split()
    for span_size in range(min(3, len(candidate_words)), 0, -1):
        for start in range(len(candidate_words) - span_size + 1):
            animal_name = " ".join(candidate_words[start:start + span_size])
            dictionary_record = find_animal(animal_name)
            if dictionary_record:
                query = " ".join(text.strip().split())
                query = query.strip(".,!?;:()[]{}«»'“”")
                if 1 <= len(query.split()) <= 4:
                    log.info(
                        "ANIMAL PHRASE MATCH: candidate=%r animal_name=%r image_query=%r",
                        candidate, animal_name, query,
                    )
                    return query

    gbif_record = await resolve_gbif_animal(candidate, HTTP_SESSION)
    if gbif_record:
        descriptors = []
        for pattern, canonical in ANIMAL_DESCRIPTOR_PATTERNS:
            if re.search(pattern, text, flags=re.IGNORECASE | re.UNICODE):
                if canonical not in descriptors:
                    descriptors.append(canonical)
        return " ".join(descriptors + [gbif_record.get("image_query") or candidate])

    if not await is_animal_taxon(candidate):
        return None

    # Dynamic lookup is reserved for a concise entity query, not a sentence.
    query = re.sub(r"\s+", " ", text.strip())
    query = query.strip(" \\t\\r\n.,!?;:()[]{}«»'“”")
    return query if 1 <= len(query.split()) <= 4 else None


async def maybe_post_entity_image(message, text):
    """Post one uncaptioned image using Yandex, Bing, then Google Images."""
    # Bare numbers, dates and numeric labels are not image-search entities.
    if re.fullmatch(r"[\d\s.,:/\-–—№#]+", unicodedata.normalize("NFKC", str(text or "")).strip()):
        log.info("ENTITY IMAGE SKIP: numeric-only message %r", text)
        return
    if is_denied_image_query(text):
        log.info("ENTITY IMAGE SKIP: denylisted topic %r", text)
        return
    if HTTP_SESSION is None or HTTP_SESSION.closed:
        log.warning("ENTITY IMAGE SKIP: HTTP session is not ready")
        return

    query = extract_entity_image_query(text)
    if not query:
        query = await extract_dynamic_food_image_query(text)
    if not query:
        query = await extract_dynamic_animal_image_query(text)
    if not query or not re.fullmatch(
        r"[\wÀ-ÿА-Яа-яЁё'’ -]+", query, flags=re.UNICODE
    ):
        return
    if not 1 <= len(query.split()) <= 4:
        return

    channel_id = message.channel.id
    normalized_query = unicodedata.normalize("NFKC", query).casefold()
    cooldown_key = (channel_id, normalized_query)
    log.info("ENTITY IMAGE QUERY: channel=%s query=%r", channel_id, query)
    if time.monotonic() - last_entity_image_at.get(cooldown_key, 0) < ENTITY_IMAGE_COOLDOWN_SECONDS:
        log.info("ENTITY IMAGE SKIP: query cooldown for %r in channel %s", query, channel_id)
        return

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ru,en;q=0.9",
    }
    search_providers = (
        ("Yandex", "https://yandex.com/images/search", {"text": query}),
        ("Bing", "https://www.bing.com/images/search", {"q": query}),
        ("Google", "https://www.google.com/search", {"tbm": "isch", "q": query}),
    )

    seen_urls = set()
    for provider, search_url, params in search_providers:
        try:
            async with HTTP_SESSION.get(
                search_url,
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=18),
            ) as response:
                response.raise_for_status()
                page_html = await response.text(errors="replace")

            lowered_html = page_html[:500_000].lower()
            if any(marker in lowered_html for marker in (
                "smartcaptcha", "showcaptcha", "captcha__image",
                "checkboxcaptcha", "unusual traffic", "automated queries",
            )):
                log.warning("ENTITY IMAGE PROVIDER BLOCKED: %s returned a challenge for %r",
                            provider, query)
                continue

            image_urls = extract_image_urls_from_html(page_html, provider)
            image_urls = [url for url in image_urls if url not in seen_urls]
            seen_urls.update(image_urls)

            if not image_urls:
                log.info("ENTITY IMAGE PROVIDER EMPTY: %s returned no image URLs for %r",
                         provider, query)
                continue

            log.info("ENTITY IMAGE RESULTS FOUND: provider=%s query=%r candidates=%d",
                     provider, query, len(image_urls))

            for image_url in image_urls:
                try:
                    async with HTTP_SESSION.get(
                        image_url,
                        headers={"User-Agent": headers["User-Agent"]},
                        timeout=aiohttp.ClientTimeout(total=12),
                    ) as response:
                        response.raise_for_status()
                        content_type = response.headers.get(
                            "Content-Type", ""
                        ).split(";", 1)[0].lower()
                        if content_type not in {
                            "image/jpeg", "image/png", "image/webp", "image/gif"
                        }:
                            continue
                        if response.content_length and response.content_length > 8_000_000:
                            continue

                        image_chunks = []
                        image_size = 0
                        async for chunk in response.content.iter_chunked(64 * 1024):
                            image_size += len(chunk)
                            if image_size > 8_000_000:
                                image_chunks = []
                                break
                            image_chunks.append(chunk)

                        image_bytes = b"".join(image_chunks)
                        if not image_bytes:
                            continue

                    # Hash the downloaded bytes, not just the URL: different
                    # search engines often expose the same photo under different URLs.
                    image_hash = hashlib.sha256(image_bytes).hexdigest()
                    perceptual_hash = get_perceptual_image_hash(image_bytes, log)
                    if (
                        image_hash in posted_entity_image_hashes
                        or is_duplicate_perceptual_hash(perceptual_hash, posted_entity_image_phashes)
                    ):
                        log.info(
                            "ENTITY IMAGE DUPLICATE SKIP: provider=%s query=%r sha=%s phash=%s",
                            provider, query, image_hash[:12], perceptual_hash,
                        )
                        continue

                    extension = {
                        "image/jpeg": "jpg",
                        "image/png": "png",
                        "image/webp": "webp",
                        "image/gif": "gif",
                    }[content_type]
                    await message.channel.send(
                        file=discord.File(
                            io.BytesIO(image_bytes),
                            filename=f"polylizard-image.{extension}",
                        ),
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                    remember_entity_image(image_hash, perceptual_hash)
                    last_entity_image_at[cooldown_key] = time.monotonic()
                    log.info("ENTITY IMAGE POSTED: query=%r source=%s Images hash=%s",
                             query, provider, image_hash[:12])
                    return
                except (aiohttp.ClientError, asyncio.TimeoutError, discord.HTTPException, ValueError) as error:
                    log.debug("%s image candidate failed for %r: %s", provider, query, error)

        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
            log.warning("ENTITY IMAGE SEARCH FAILED: provider=%s query=%r error=%s",
                        provider, query, error)
        except Exception:
            log.exception("Unexpected %s Images error for %r", provider, query)

    log.info("ENTITY IMAGE NOT FOUND: all image search providers failed for %r", query)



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
        f"discord-markup-and-emoji-safe-v8:yandex-primary:guild-{guild_id}:"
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

    # Primary provider: Yandex.
    if not translated:
        try:
            log.info("YANDEX PRIMARY: %s -> %s", source, target)
            candidate = await translate_with_yandex(translation_text, target)
            if not candidate:
                raise RuntimeError("Yandex returned an empty translation")
            if is_suspicious_translation(text, candidate, source, target):
                raise RuntimeError("Yandex returned a known incorrect translation")
            translated = candidate
            log.info("YANDEX PRIMARY OK: %s -> %s", source, target)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            log.warning(
                "Yandex primary failed (%s -> %s): %s",
                source,
                target,
                error,
            )


    # Second provider: Googletrans, used if Yandex fails.
    if not translated and GOOGLE_TRANSLATOR is not None:
        try:
            log.info("GOOGLETRANS FALLBACK: %s -> %s", source, target)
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
            log.info("GOOGLETRANS FALLBACK OK: %s -> %s", source, target)
        except asyncio.CancelledError:
            raise
        except GoogleRateLimitError as error:
            log.warning("Googletrans rate limit reached: %s", error)
        except Exception as error:
            log.warning(
                "Googletrans fallback failed (%s -> %s): %s",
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
        raise RuntimeError("Yandex, Googletrans and MyMemory all failed")

    translated = restore_glossary(translated, glossary_replacements)

    async with cache_lock:
        set_cached_translation(cache_key, translated)

    return translated, source






class PolyLizardBot(commands.Bot):
    async def setup_hook(self):
        global HTTP_SESSION, GOOGLE_TRANSLATOR
        self.add_view(GeckoHuntView())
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
        global PLACE_DATA_REFRESH_TASK
        PLACE_DATA_REFRESH_TASK = asyncio.create_task(
            refresh_global_place_names(),
            name="geonames-place-index-refresh",
        )

    async def close(self):
        global HTTP_SESSION, GOOGLE_TRANSLATOR, PLACE_DATA_REFRESH_TASK
        if PLACE_DATA_REFRESH_TASK is not None and not PLACE_DATA_REFRESH_TASK.done():
            PLACE_DATA_REFRESH_TASK.cancel()
            try:
                await PLACE_DATA_REFRESH_TASK
            except asyncio.CancelledError:
                pass
        PLACE_DATA_REFRESH_TASK = None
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
            points=GECKO_HUNT_REWARD,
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
        save_activity_points()
        save_games_state()
        balance = activity_points_data["points"][str(GAMES_GUILD_ID)][str(interaction.user.id)]
        await interaction.response.send_message(
            f"🎉 <@{interaction.user.id}> caught the gecko and earned **+{GECKO_HUNT_REWARD} Catnip**! "
            f"Balance: **{balance} Catnip** {catnip_plant_emojis(balance)}",
            allowed_mentions=discord.AllowedMentions.none(),
        )
        try:
            await interaction.message.edit(view=None)
        except (discord.HTTPException, discord.NotFound):
            log.warning("Could not disable the caught gecko button")
        await publish_gecko_hunt_result(
            f"🎉 <@{interaction.user.id}> caught the gecko and earned **+{GECKO_HUNT_REWARD} Catnip**!",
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


# Automatic GBIF import: 10 taxa per batch, with a pause between batches.
ANIMAL_AUTO_IMPORT_FILE = DATA_DIR / "animal_dictionary_auto_import.json"
animal_auto_import_task = None
animal_auto_import_stop_requested = False
animal_auto_import_status = {
    "running": False, "batches": 0, "added": 0, "imported": 0,
    "skipped": 0, "last_error": None,
}


def save_animal_auto_import_state(enabled):
    write_json_atomic(
        ANIMAL_AUTO_IMPORT_FILE, {"enabled": bool(enabled)}, log,
        "Could not save automatic animal import setting",
    )



def animal_auto_import_was_enabled():
    try:
        with ANIMAL_AUTO_IMPORT_FILE.open("r", encoding="utf-8") as file:
            return bool(json.load(file).get("enabled"))
    except (OSError, json.JSONDecodeError, AttributeError):
        return False


async def run_animal_auto_import():
    global animal_auto_import_task
    animal_auto_import_status.update({
        "running": True, "batches": 0, "added": 0, "imported": 0,
        "skipped": 0, "last_error": None,
    })
    log.info("Automatic GBIF animal import started: batch_size=10")
    try:
        while not animal_auto_import_stop_requested:
            result = await expand_gbif_animal_dictionary(HTTP_SESSION, 10)
            animal_auto_import_status["batches"] += 1
            animal_auto_import_status["added"] += result.get("added", 0)
            animal_auto_import_status["imported"] += result.get("imported", 0)
            animal_auto_import_status["skipped"] += result.get("skipped_without_names", 0)
            log.info(
                "GBIF AUTO IMPORT batch=%s added=%s imported=%s skipped=%s offset=%s/%s",
                animal_auto_import_status["batches"], result.get("added", 0),
                result.get("imported", 0), result.get("skipped_without_names", 0),
                result.get("offset", 0), result.get("total", 0),
            )
            if result.get("complete"):
                log.info("Automatic GBIF animal import completed")
                save_animal_auto_import_state(False)
                break
            if animal_auto_import_stop_requested:
                break
            await asyncio.sleep(10)
    except asyncio.CancelledError:
        log.info("Automatic GBIF animal import cancelled")
        raise
    except Exception as error:
        animal_auto_import_status["last_error"] = f"{type(error).__name__}: {error}"
        log.exception("Automatic GBIF animal import paused after an error")
        save_animal_auto_import_state(False)
    finally:
        animal_auto_import_status["running"] = False
        animal_auto_import_task = None
        if animal_auto_import_stop_requested:
            save_animal_auto_import_state(False)
        log.info(
            "Automatic GBIF import stopped: batches=%s added=%s imported=%s skipped=%s",
            animal_auto_import_status["batches"], animal_auto_import_status["added"],
            animal_auto_import_status["imported"], animal_auto_import_status["skipped"],
        )


def start_animal_auto_import():
    global animal_auto_import_task, animal_auto_import_stop_requested
    if animal_auto_import_task and not animal_auto_import_task.done():
        return False
    animal_auto_import_stop_requested = False
    save_animal_auto_import_state(True)
    animal_auto_import_task = asyncio.create_task(run_animal_auto_import())
    return True




@bot.tree.command(
    name="animal_dictionary_expand",
    description="Import the next batch of up to 10,000 animal species from GBIF (admins)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(batch_size="Number of species to import (1–10,000)")
async def animal_dictionary_expand(
    interaction: discord.Interaction,
    batch_size: app_commands.Range[int, 1, 10000] = 10000,
):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        result = await expand_gbif_animal_dictionary(HTTP_SESSION, batch_size)
    except Exception as error:
        log.exception("GBIF ANIMAL IMPORT COMMAND FAILED")
        await interaction.followup.send(
            f"Не удалось расширить словарь: {type(error).__name__}. Подробности записаны в лог.",
            ephemeral=True,
        )
        return

    stats = animal_dictionary_stats()
    status = "Импорт завершён." if result["complete"] else "Можно импортировать следующую порцию."
    await interaction.followup.send(
        f"🦎 **Импорт GBIF завершён.**\n"
        f"Добавлено новых записей: {result['added']}\n"
        f"Обработано в этой порции: {result.get('imported', result['updated'] + result['added'])}\n"
        f"Пропущено без названий на поддерживаемых языках: {result.get('skipped_without_names', 0)}\n"
        f"Всего записей в словаре: {stats['animals']}\n"
        f"Позиция каталога: {result['offset']} / {result['total']}\n"
        f"{status}",
        ephemeral=True,
    )


@bot.tree.command(
    name="animal_dictionary_auto_start",
    description="Start automatic GBIF import in batches of 100 (admins)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def animal_dictionary_auto_start(interaction: discord.Interaction):
    if not start_animal_auto_import():
        await interaction.response.send_message(
            "🦎 Автоматический импорт уже выполняется. Используй /animal_dictionary_auto_status.",
            ephemeral=True,
        )
        return
    await interaction.response.send_message(
        "🦎 Автоматический импорт запущен. Буду загружать по 100 видов, "
        "делать паузу 10 секунд между пакетами и сохранять прогресс.",
        ephemeral=True,
    )


@bot.tree.command(
    name="animal_dictionary_auto_stop",
    description="Stop automatic GBIF import after the current batch (admins)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def animal_dictionary_auto_stop(interaction: discord.Interaction):
    global animal_auto_import_stop_requested
    if not animal_auto_import_task or animal_auto_import_task.done():
        save_animal_auto_import_state(False)
        await interaction.response.send_message(
            "Автоматический импорт сейчас не запущен.",
            ephemeral=True,
        )
        return
    animal_auto_import_stop_requested = True
    save_animal_auto_import_state(False)
    await interaction.response.send_message(
        "⏸️ Остановка запрошена. Бот завершит текущий пакет из 100 видов и остановится.",
        ephemeral=True,
    )


@bot.tree.command(
    name="animal_dictionary_auto_status",
    description="Show automatic GBIF import status (admins)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def animal_dictionary_auto_status(interaction: discord.Interaction):
    status = animal_auto_import_status
    state = "выполняется" if status["running"] else "не запущен"
    stats = animal_dictionary_stats()
    message = (
        f"🦎 Автоимпорт: **{state}**\n"
        f"Пакетов обработано: {status['batches']}\n"
        f"Новых записей: {status['added']}\n"
        f"Обработано видов: {status['imported']}\n"
        f"Пропущено без названий: {status['skipped']}\n"
        f"Всего в словаре: {stats['animals']}"
    )
    if status["last_error"]:
        message += f"\nПоследняя ошибка: {status['last_error'][:500]}"
    await interaction.response.send_message(message, ephemeral=True)


@bot.tree.command(
    name="animal_dictionary_stats",
    description="Show the local animal dictionary size (admins)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def animal_dictionary_stats_command(interaction: discord.Interaction):
    stats = animal_dictionary_stats()
    groups = ", ".join(stats["groups"]) if stats["groups"] else "пока нет"
    await interaction.response.send_message(
        f"🦎 Записей в словаре: **{stats['animals']}**\nГруппы: {groups}",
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


async def start_gecko_hunt():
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
    game = {
        "active": True,
        "round_id": round_id,
        "channel_id": str(channel.id),
        "started_at": now,
        "expires_at": now + GECKO_HUNT_DURATION,
        "scheduled_at": now + GECKO_HUNT_DURATION + random.randint(
            GECKO_HUNT_MIN_DELAY, GECKO_HUNT_MAX_DELAY
        ),
        "winner_id": None,
        "message_id": None,
    }
    games_state["gecko_hunt"] = game
    save_games_state()

    embed = discord.Embed(
        title="🦎 A GECKO HAS APPEARED!",
        description=(
            "A wild gecko has appeared in the server!\n\n"
            f"Be the first to catch it and earn **{GECKO_HUNT_REWARD} Catnip**!\n"
            "You have **5 minutes**!"
        ),
        color=0xE8C547,
    )
    message = await channel.send(embed=embed, view=GeckoHuntView())
    game["message_id"] = str(message.id)
    save_games_state()

    await publish_gecko_hunt_result(
        f"🦎 **A GECKO HAS APPEARED!** Catch it in {channel.mention} "
        f"and earn **{GECKO_HUNT_REWARD} Catnip**!"
    )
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
    description="Start a Gecko Hunt immediately (admins only)",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def gecko_hunt_start(interaction: discord.Interaction):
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

    scheduled_at = game.get("scheduled_at")
    if not scheduled_at:
        game["scheduled_at"] = now + random.randint(
            GECKO_HUNT_MIN_DELAY, GECKO_HUNT_MAX_DELAY
        )
        save_games_state()
        return

    if now >= float(scheduled_at):
        started = await start_gecko_hunt()
        if not started:
            game["scheduled_at"] = now + random.randint(
                GECKO_HUNT_MIN_DELAY, GECKO_HUNT_MAX_DELAY
            )
            save_games_state()


@gecko_hunt_scheduler.before_loop
async def before_gecko_hunt_scheduler():
    await bot.wait_until_ready()


@bot.event
async def on_ready():
    global commands_synced

    if not commands_synced:
        await bot.tree.sync()
        # Guild-scoped owner command appears immediately, without waiting for
        # global slash-command propagation.
        await bot.tree.sync(guild=discord.Object(id=ACTIVITY_GUILD_ID))
        commands_synced = True

    await ensure_game_channels()

    if not gecko_hunt_scheduler.is_running():
        gecko_hunt_scheduler.start()

    if animal_auto_import_was_enabled() and not animal_auto_import_task:
        start_animal_auto_import()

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
    if str(message.channel.id) not in allowed_channel_ids:
        log.info("TRANSLATION SKIP: channel %s is not enabled (guild %s)", message.channel.id, message.guild.id)
        if is_edit:
            await remove_translation_messages(message.id, message.channel)
        return

    if not is_edit:
        # Keep a strong reference while the lookup runs in the background.
        # Slow external APIs must not delay the original message translation.
        image_task = asyncio.create_task(maybe_post_entity_image(message, text))
        entity_image_tasks.add(image_task)
        image_task.add_done_callback(entity_image_tasks.discard)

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
