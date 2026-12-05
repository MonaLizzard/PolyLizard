import asyncio
import hashlib
import io
import html
from html.parser import HTMLParser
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
from PIL import Image
import discord
from discord import app_commands
from discord.ext import commands, tasks
from langdetect import DetectorFactory, LangDetectException, detect, detect_langs
from googletrans import Translator as GoogleTranslator
from googletrans import RateLimitError as GoogleRateLimitError
from ai_assistant import ai_assistant

# Make language detection results more consistent.
DetectorFactory.seed = 0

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


def load_community_settings():
    try:
        with COMMUNITY_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        log.exception("Could not read community activity settings")
        return {}


community_settings = load_community_settings()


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
    try:
        GLOSSARY_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = GLOSSARY_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(glossary, file, ensure_ascii=False, indent=2)
        temporary_file.replace(GLOSSARY_FILE)
    except OSError:
        log.exception("Could not save glossary")


def save_translation_messages():
    try:
        TRANSLATION_MESSAGES_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = TRANSLATION_MESSAGES_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(translation_messages, file, ensure_ascii=False)
        temporary_file.replace(TRANSLATION_MESSAGES_FILE)
    except OSError:
        log.exception("Could not save translation message map")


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


def get_perceptual_image_hash(image_bytes):
    """Build a 64-bit visual fingerprint that survives resizing/re-encoding."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.seek(0)
            pixels = list(image.convert("L").resize((8, 8)).getdata())
        average = sum(pixels) / len(pixels)
        value = 0
        for pixel in pixels:
            value = (value << 1) | int(pixel >= average)
        return f"{value:016x}"
    except Exception as error:
        log.debug("Could not calculate perceptual image hash: %s", error)
        return None


def is_duplicate_perceptual_hash(image_hash):
    """Treat visually near-identical images as duplicates."""
    if not image_hash:
        return False
    current = int(image_hash, 16)
    for previous_hash in posted_entity_image_phashes:
        try:
            if bin(current ^ int(previous_hash, 16)).count("1") <= 5:
                return True
        except ValueError:
            continue
    return False


def remember_entity_image(image_hash, perceptual_hash):
    """Persist bounded exact and perceptual image histories."""
    posted_entity_image_hashes.add(image_hash)
    if perceptual_hash:
        posted_entity_image_phashes.append(perceptual_hash)

    if len(posted_entity_image_hashes) > ENTITY_IMAGE_HISTORY_LIMIT:
        posted_entity_image_hashes.pop()
    posted_entity_image_phashes[:] = posted_entity_image_phashes[-ENTITY_IMAGE_HISTORY_LIMIT:]

    try:
        ENTITY_IMAGE_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = ENTITY_IMAGE_HISTORY_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as history_file:
            json.dump({
                "sha256": sorted(posted_entity_image_hashes),
                "phash": posted_entity_image_phashes,
            }, history_file)
        temporary_file.replace(ENTITY_IMAGE_HISTORY_FILE)
    except OSError:
        log.exception("Could not save entity image history")


class YandexImagesStateParser(HTMLParser):
    """Extract the embedded image-search state from Yandex's public HTML page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.data_state = None

    def handle_starttag(self, tag, attrs):
        if tag != "div" or self.data_state:
            return
        attributes = dict(attrs)
        if attributes.get("id", "").startswith("ImagesApp-"):
            self.data_state = attributes.get("data-state")


def extract_image_urls_from_html(page_html, provider):
    """Extract direct image URLs from a search engine's public HTML results."""
    urls = []

    if provider == "Yandex":
        parser = YandexImagesStateParser()
        parser.feed(page_html)
        if not parser.data_state:
            return urls
        try:
            state = json.loads(parser.data_state)
            items = state["initialState"]["serpList"]["items"]
            keys = items["keys"]
            entities = items["entities"]
        except (json.JSONDecodeError, KeyError, TypeError):
            return urls

        for image_id in keys:
            item = entities.get(image_id)
            if not isinstance(item, dict):
                continue
            viewer_data = item.get("viewerData")
            if not isinstance(viewer_data, dict):
                viewer_data = {}
            candidates = (
                item.get("origUrl"),
                viewer_data.get("img_href"),
                item.get("image"),
            )
            for candidate in candidates:
                if isinstance(candidate, str):
                    candidate = candidate.strip()
                    if candidate.startswith("//"):
                        candidate = "https:" + candidate
                    if candidate.startswith("https://") and candidate not in urls:
                        urls.append(candidate)
            if len(urls) >= 8:
                break

    elif provider == "Bing":
        # Bing's public image results commonly embed the original URL as murl.
        patterns = (
            r'"murl"\s*:\s*"(https?://[^"]+)"',
            r'&quot;murl&quot;\s*:\s*&quot;(https?://[^&]+?)&quot;',
        )
        for pattern in patterns:
            for match in re.findall(pattern, page_html, flags=re.IGNORECASE):
                candidate = html.unescape(match).replace("\\/", "/")
                if candidate.startswith("https://") and candidate not in urls:
                    urls.append(candidate)
                if len(urls) >= 8:
                    break
            if urls:
                break

    elif provider == "Google":
        # Google Images pages may expose original image URLs in "ou" fields.
        patterns = (
            r'"ou"\s*:\s*"(https?://[^"]+)"',
            r'"imgurl"\s*:\s*"(https?://[^"]+)"',
        )
        for pattern in patterns:
            for match in re.findall(pattern, page_html, flags=re.IGNORECASE):
                candidate = html.unescape(match).replace("\\/", "/")
                if candidate.startswith("https://") and candidate not in urls:
                    urls.append(candidate)
                if len(urls) >= 8:
                    break
            if urls:
                break

    return urls[:8]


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

def normalize_place_name(value):
    value = unicodedata.normalize("NFKC", value).casefold()
    value = value.replace("’", "'")
    return re.sub(r"\s+", " ", value).strip(" \t\r\n.,!?;:()[]{}«»'“”")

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


IMAGE_QUERY_DENYLIST = {
    # People, music groups and generic non-image topics that can collide
    # with place, food or taxonomy search results.
    "тарантино",
    "квентин тарантино",
    "quentin tarantino",
    "баста",
    "basta",
    "miyagi",
    "мияги",
    "kidd",
    "киш",
    "король и шут",
    "king and the jester",
    "банк",
    "банки",
    "bank",
    # Fairy-tale characters are not animals or image-search entities.
    "гном",
    "gnome",
    "белоснежка",
    "snow white",
}


def is_denied_image_query(text):
    normalized = unicodedata.normalize("NFKC", str(text or "")).casefold()
    normalized = re.sub(r"[^\w]+", " ", normalized, flags=re.UNICODE)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized in IMAGE_QUERY_DENYLIST


NON_TARGET_OBJECT_PATTERNS = (
    r"\bсифон\w*",
    r"\bsiphon\w*",
    r"\bкран\w*",
    r"\btap\b",
    r"\bfaucet\w*",
    r"\bраковин\w*",
    r"\bsink\b",
    r"\bтруб\w*",
    r"\bpipe\w*",
)


def contains_non_target_object(text):
    """Reject messages mentioning household objects, even if another word looks like food."""
    return any(
        re.search(pattern, str(text or ""), flags=re.IGNORECASE | re.UNICODE)
        for pattern in NON_TARGET_OBJECT_PATTERNS
    )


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
    query = query.strip(" \\t\\r\\n.,!?;:()[]{}«»'“”")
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
                    perceptual_hash = get_perceptual_image_hash(image_bytes)
                    if (
                        image_hash in posted_entity_image_hashes
                        or is_duplicate_perceptual_hash(perceptual_hash)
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


def make_translation_cache_key(text, source, target):
    """Hash the input so original Discord messages are not stored in the cache key."""
    value = json.dumps(
        [source, target, text],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def get_cached_translation(key):
    item = translation_cache.get(key)
    if not item:
        return None

    age = time.time() - item["created_at"]
    if age < 0 or age >= TRANSLATION_CACHE_TTL:
        translation_cache.pop(key, None)
        return None

    return item["translation"]


def save_translation_cache():
    """Persist cache atomically so a restart does not erase it."""
    try:
        TRANSLATION_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = TRANSLATION_CACHE_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(translation_cache, file, ensure_ascii=False, separators=(",", ":"))
        temporary_file.replace(TRANSLATION_CACHE_FILE)
    except OSError:
        log.exception("Could not save translation cache")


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


def split_for_yandex(text, max_units=5000):
    """Split text into chunks of at most 5000 UTF-16 code units."""
    chunks = []
    current = ""
    units = 0
    for character in text:
        character_units = len(character.encode("utf-16-le")) // 2
        if current and units + character_units > max_units:
            chunks.append(current)
            current = ""
            units = 0
        current += character
        units += character_units
    if current:
        chunks.append(current)
    return chunks


async def translate_yandex_piece(text, target):
    """Use Yandex's unofficial browser endpoint. No API key is required."""
    global YANDEX_LAST_REQUEST_AT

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

    # Serialize requests to this unofficial endpoint and keep a conservative pause.
    async with YANDEX_LOCK:
        wait_for = 0.75 - (time.monotonic() - YANDEX_LAST_REQUEST_AT)
        if wait_for > 0:
            await asyncio.sleep(wait_for)
        YANDEX_LAST_REQUEST_AT = time.monotonic()

        async with HTTP_SESSION.post(
            YANDEX_URL,
            data=form,
            headers=headers,
            allow_redirects=False,
        ) as response:
            if response.status in (403, 429):
                raise RuntimeError(f"Yandex access limited (HTTP {response.status})")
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


def is_suspicious_translation(original, translated, source, target):
    """Reject a known incorrect provider result without blocking normal translations."""
    if source == "en" and target == "de":
        source_text = re.sub(r"[.!?\s]+$", "", original).strip().casefold()
        translated_text = re.sub(r"[.!?\s]+$", "", translated).strip().casefold()
        return source_text == "pretty" and translated_text == "achtung"
    return False


def apply_glossary(text, guild_id, source, target):
    """Replace known terms with stable placeholders before machine translation."""
    replacements = {}
    entries = glossary.get(str(guild_id), [])
    matching_entries = [
        item for item in entries
        if item["source_language"] == source
        and item["target_language"] == target
    ]
    matching_entries.sort(key=lambda item: len(item["term"]), reverse=True)

    for entry in matching_entries:
        pattern = re.compile(
            rf"(?<!\w){re.escape(entry['term'])}(?!\w)",
            re.IGNORECASE,
        )
        if not pattern.search(text):
            continue
        token = f"ZXQPLGLOSSARY{len(replacements):04d}QXZ"
        text, count = pattern.subn(lambda _match: token, text)
        if count:
            replacements[token] = entry["translation"]
    return text, replacements


def restore_glossary(text, replacements):
    for token, translated_term in replacements.items():
        text = re.sub(
            re.escape(token),
            lambda _match: translated_term,
            text,
            flags=re.IGNORECASE,
        )
    return text


async def _translate_plain_text(text, target, source, guild_id=None):
    """Translate a plain-text segment that contains no Discord markup."""
    translation_text = text
    translation_text, glossary_replacements = apply_glossary(
        translation_text, guild_id, source, target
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
        cached = get_cached_translation(cache_key)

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


def emoji_token_end(text, start):
    """Return the end of one Unicode emoji cluster, or None if no emoji starts here."""
    char = text[start]
    code = ord(char)

    # Keycap sequences: 1️⃣, #️⃣, and *️⃣.
    if char in "0123456789#*":
        pos = start + 1
        if pos < len(text) and text[pos] == "\ufe0f":
            pos += 1
        if pos < len(text) and text[pos] == "\u20e3":
            return pos + 1
        return None

    # Regional-indicator flags are made from pairs of code points.
    if 0x1F1E6 <= code <= 0x1F1FF:
        if start + 1 < len(text) and 0x1F1E6 <= ord(text[start + 1]) <= 0x1F1FF:
            return start + 2
        return start + 1

    if unicodedata.category(char) != "So":
        return None

    pos = start + 1

    def consume_extensions(index):
        while index < len(text):
            value = ord(text[index])
            category = unicodedata.category(text[index])
            if value in (0xFE0E, 0xFE0F, 0x20E3) or category in {"Mn", "Me"}:
                index += 1
            elif 0x1F3FB <= value <= 0x1F3FF:
                index += 1
            elif 0xE0020 <= value <= 0xE007F:
                index += 1
            else:
                break
        return index

    pos = consume_extensions(pos)

    # Keep compound emoji (family, professions, rainbow flag, etc.) as one token.
    while pos < len(text) and ord(text[pos]) == 0x200D:
        if pos + 1 >= len(text):
            break
        next_char = text[pos + 1]
        if unicodedata.category(next_char) != "So":
            break
        pos = consume_extensions(pos + 2)

    return pos


async def translate_message(text, target, source, guild_id=None):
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

        translated_core, _ = await _translate_plain_text(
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


class PolyLizardBot(commands.Bot):
    async def setup_hook(self):
        global HTTP_SESSION, GOOGLE_TRANSLATOR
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

bot = PolyLizardBot(command_prefix="!", intents=intents)
commands_synced = False

AI_SETTINGS_FILE = DATA_DIR / "ai_settings.json"


def load_ai_disabled_guilds():
    try:
        with AI_SETTINGS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return {str(guild_id) for guild_id in data.get("disabled_guilds", [])}
    except (OSError, json.JSONDecodeError, AttributeError):
        return set()


ai_disabled_guilds = load_ai_disabled_guilds()


def save_ai_settings():
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temporary = AI_SETTINGS_FILE.with_suffix(".json.tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(
                {"disabled_guilds": sorted(ai_disabled_guilds)},
                file,
                ensure_ascii=False,
                indent=2,
            )
        temporary.replace(AI_SETTINGS_FILE)
    except OSError:
        log.exception("Could not save AI assistant settings")


@bot.tree.command(name="ai_enable", description="Enable the PolyLizard AI assistant (admins)")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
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

# Automatic GBIF import: 10 taxa per batch, with a pause between batches.
ANIMAL_AUTO_IMPORT_FILE = DATA_DIR / "animal_dictionary_auto_import.json"
animal_auto_import_task = None
animal_auto_import_stop_requested = False
animal_auto_import_status = {
    "running": False, "batches": 0, "added": 0, "imported": 0,
    "skipped": 0, "last_error": None,
}


def save_animal_auto_import_state(enabled):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temporary = ANIMAL_AUTO_IMPORT_FILE.with_suffix(".json.tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump({"enabled": bool(enabled)}, file, ensure_ascii=False)
        temporary.replace(ANIMAL_AUTO_IMPORT_FILE)
    except OSError:
        log.exception("Could not save automatic animal import setting")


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

# Временная глобальная пауза ежедневных активностей.
COMMUNITY_ACTIVITIES_PAUSED = False

COMMUNITY_SCHEDULE = {    "morning": (9, 0),
    "word": (12, 0),
    "question": (15, 0),
    "animal": (20, 45),
    "country": (21, 0),
}

WIKIMEDIA_COMMONS_API = "https://commons.wikimedia.org/w/api.php"

COMMUNITY_WORDS = [
    ("уют", "Чувство тепла, спокойствия и защищённости."),
    ("любознательность", "Желание узнавать новое и задавать вопросы."),
    ("вдохновение", "Состояние, когда появляется желание создавать что-то новое."),
    ("путешествие", "Поездка в новые места и знакомство с ними."),
    ("дружелюбие", "Доброе и открытое отношение к окружающим."),
    ("мелодия", "Последовательность звуков, которая воспринимается как музыкальная тема."),
    ("необычный", "Такой, который отличается от привычного или ожидаемого."),
    ("бережно", "Аккуратно, заботливо, стараясь не повредить."),
    ("сокровище", "Что-то очень ценное, важное или дорогое."),
    ("впечатление", "Чувство или мысль, которые остаются после события или встречи."),
]

COMMUNITY_QUESTIONS = [
    "Какую страну вы мечтаете посетить и почему?",
    "Какое блюдо из вашей страны стоит попробовать каждому?",
    "Какой язык вам хотелось бы выучить следующим?",
    "Какую музыку вы обычно слушаете во время отдыха?",
    "Как выглядит ваш идеальный выходной?",
    "Какую книгу, игру или фильм вы могли бы посоветовать другим?",
    "Какой интересный факт о вашем городе знают не все?",
    "Если бы можно было на день освоить любой навык, что бы вы выбрали?",
    "Какой праздник или традицию вашей культуры вы особенно любите?",
    "Что помогает вам быстро поднять настроение?",
]

COMMUNITY_COUNTRIES = [
    ("Япония", "В Японии есть традиция ханами — любование цветущей сакурой весной."),
    ("Италия", "Италия известна региональным разнообразием кухни: рецепты заметно отличаются от региона к региону."),
    ("Нидерланды", "В Нидерландах велосипеды — привычная часть повседневных поездок во многих городах."),
    ("Бразилия", "Бразилия — крупнейшая по площади страна Южной Америки; на её территории находится большая часть Амазонии."),
    ("Египет", "Египет соединяет Африку и Азию через Синайский полуостров, а Нил исторически играл важную роль в жизни страны."),
    ("Индия", "Индия отличается большим языковым и культурным разнообразием."),
    ("Финляндия", "В Финляндии культура сауны считается важной частью отдыха и повседневной жизни."),
    ("Мексика", "В Мексике находится древний город Теотиуакан, известный монументальными пирамидами."),
    ("Греция", "Греция состоит из тысяч островов и островков, хотя населены далеко не все из них."),
    ("Новая Зеландия", "Новая Зеландия известна уникальной природой и птицей киви, ставшей одним из символов страны."),
]

REST_COUNTRIES_URL = "https://restcountries.com/v3.1/all"
WIKIDATA_QUERY_URL = "https://query.wikidata.org/sparql"
COUNTRY_CACHE_FILE = Path(
    os.getenv("COUNTRY_CACHE_FILE", str(DATA_DIR / "country_data_cache.json"))
)
COUNTRY_CACHE_TTL = 7 * 24 * 60 * 60
WIKIDATA_CACHE_TTL = 30 * 24 * 60 * 60


def load_country_cache():
    try:
        with COUNTRY_CACHE_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        log.exception("Could not read country data cache")
        return {}


country_data_cache = load_country_cache()


def save_country_cache():
    try:
        COUNTRY_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = COUNTRY_CACHE_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(country_data_cache, file, ensure_ascii=False)
        temporary_file.replace(COUNTRY_CACHE_FILE)
    except OSError:
        log.exception("Could not save country data cache")


def country_flag(cca2):
    if not isinstance(cca2, str) or len(cca2) != 2 or not cca2.isalpha():
        return "🌍"
    return "".join(chr(0x1F1E6 + ord(char.upper()) - ord("A")) for char in cca2)


async def fetch_rest_countries():
    cached = country_data_cache.get("countries", {})
    fetched_at = cached.get("fetched_at", 0) if isinstance(cached, dict) else 0
    countries = cached.get("items") if isinstance(cached, dict) else None
    if (
        isinstance(countries, list)
        and countries
        and time.time() - fetched_at < COUNTRY_CACHE_TTL
    ):
        return countries

    if HTTP_SESSION is None or HTTP_SESSION.closed:
        raise RuntimeError("HTTP session is not ready")

    params = {
        "fields": (
            "name,cca2,capital,region,subregion,languages,"
            "currencies,population,translations"
        )
    }
    async with HTTP_SESSION.get(REST_COUNTRIES_URL, params=params) as response:
        response.raise_for_status()
        data = await response.json(content_type=None)

    if not isinstance(data, list) or not data:
        raise RuntimeError("REST Countries returned an empty country list")

    countries = [
        item for item in data
        if isinstance(item, dict)
        and isinstance(item.get("cca2"), str)
        and isinstance(item.get("name"), dict)
    ]
    countries.sort(
        key=lambda item: item.get("name", {}).get("common", "").casefold()
    )
    if not countries:
        raise RuntimeError("REST Countries returned no usable countries")

    country_data_cache["countries"] = {
        "fetched_at": time.time(),
        "items": countries,
    }
    save_country_cache()
    log.info("REST Countries cache refreshed: %s countries", len(countries))
    return countries


async def fetch_wikidata_country_details(country_code):
    cached = country_data_cache.setdefault("wikidata", {}).get(country_code, {})
    fetched_at = cached.get("fetched_at", 0) if isinstance(cached, dict) else 0
    sites = cached.get("unesco_sites", []) if isinstance(cached, dict) else []
    if (
        isinstance(sites, list)
        and time.time() - fetched_at < WIKIDATA_CACHE_TTL
    ):
        return sites

    if HTTP_SESSION is None or HTTP_SESSION.closed:
        raise RuntimeError("HTTP session is not ready")

    sparql = f"""
    SELECT ?siteLabel ?siteDescription WHERE {{
      ?country wdt:P297 "{country_code}".
      OPTIONAL {{
        ?site wdt:P17 ?country;
              wdt:P1435 wd:Q9259.
        OPTIONAL {{
          ?site schema:description ?siteDescription.
          FILTER(LANG(?siteDescription) = "ru" || LANG(?siteDescription) = "en")
        }}
      }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "ru,en". }}
    }}
    LIMIT 3
    """
    headers = {
        "Accept": "application/sparql-results+json",
        "User-Agent": "PolyLizard/1.0 (Discord community bot)",
    }
    async with HTTP_SESSION.get(
        WIKIDATA_QUERY_URL,
        params={"query": sparql, "format": "json"},
        headers=headers,
        timeout=aiohttp.ClientTimeout(total=15),
    ) as response:
        response.raise_for_status()
        data = await response.json(content_type=None)

    bindings = data.get("results", {}).get("bindings", [])
    sites = []
    seen = set()
    for item in bindings:
        label = item.get("siteLabel", {}).get("value", "").strip()
        description = item.get("siteDescription", {}).get("value", "").strip()
        if label and label not in seen:
            seen.add(label)
            sites.append({"name": label, "description": description})

    country_data_cache.setdefault("wikidata", {})[country_code] = {
        "fetched_at": time.time(),
        "unesco_sites": sites,
    }
    save_country_cache()
    log.info("Wikidata details loaded for %s: %s UNESCO sites", country_code, len(sites))
    return sites


async def community_country_text(today):
    try:
        countries = await fetch_rest_countries()
        country = countries[today.toordinal() % len(countries)]
        name_data = country.get("name", {})
        translations = country.get("translations", {})
        russian_name = translations.get("rus", {}).get("common")
        name = russian_name or name_data.get("common") or "Неизвестная страна"
        code = country.get("cca2", "")
        capital = ", ".join(country.get("capital") or []) or "не указана"
        region = country.get("region") or "не указан"
        subregion = country.get("subregion")
        languages = country.get("languages") or {}
        language_text = ", ".join(languages.values()) or "не указаны"
        currencies = country.get("currencies") or {}
        currency_names = [
            value.get("name")
            for value in currencies.values()
            if isinstance(value, dict) and value.get("name")
        ]
        currency_text = ", ".join(currency_names) or "не указана"
        population = country.get("population")
        population_text = (
            f"{population:,}".replace(",", " ")
            if isinstance(population, int)
            else "нет данных"
        )

        lines = [
            f"{country_flag(code)} **Страна дня: {name}**",
            f"🏙️ Столица: {capital}",
            f"🧭 Регион: {region}" + (f" · {subregion}" if subregion else ""),
            f"🗣️ Языки: {language_text}",
            f"💱 Валюта: {currency_text}",
            f"👥 Население: {population_text}",
        ]

        try:
            sites = await fetch_wikidata_country_details(code)
            if sites:
                lines.append("🏛️ **Объекты Всемирного наследия ЮНЕСКО:**")
                for site in sites[:2]:
                    detail = f" — {site['description']}" if site.get("description") else ""
                    lines.append(f"• {site['name']}{detail}")
        except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError, ValueError) as error:
            log.warning("Wikidata lookup failed for %s: %s", code, error)

        lines.append("Источники: REST Countries · Wikidata")
        return "\n".join(lines)

    except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError, ValueError) as error:
        log.warning("REST Countries lookup failed: %s; using built-in country facts", error)
        country, fact = COMMUNITY_COUNTRIES[today.toordinal() % len(COMMUNITY_COUNTRIES)]
        return f"🌍 **Страна дня: {country}**\n{fact}\nИсточник: резервная подборка PolyLizard"


DICTIONARY_API_URL = "https://api.dictionaryapi.dev/api/v2/entries/ru"
DICTIONARY_CACHE_TTL = 30 * 24 * 60 * 60

WIKIDATA_QUESTION_CLASSES = [
    ("Q571", "книге"),
    ("Q11424", "фильме"),
    ("Q7366", "песне"),
    ("Q515", "городе"),
    ("Q6256", "стране"),
    ("Q8502", "горе"),
    ("Q4022", "реке"),
    ("Q41176", "здании"),
    ("Q1004", "картине"),
]


async def community_word_text(today):
    word, fallback_definition = COMMUNITY_WORDS[today.toordinal() % len(COMMUNITY_WORDS)]
    dictionary_cache = country_data_cache.setdefault("dictionary", {})
    cached = dictionary_cache.get(word, {})
    fetched_at = cached.get("fetched_at", 0) if isinstance(cached, dict) else 0
    definition = cached.get("definition") if isinstance(cached, dict) else None
    external_definition = bool(definition)

    if not definition or time.time() - fetched_at >= DICTIONARY_CACHE_TTL:
        if HTTP_SESSION is not None and not HTTP_SESSION.closed:
            try:
                url = f"{DICTIONARY_API_URL}/{quote(word, safe='')}"
                async with HTTP_SESSION.get(
                    url,
                    headers={"User-Agent": "PolyLizard/1.0 (Discord community bot)"},
                    timeout=aiohttp.ClientTimeout(total=12),
                ) as response:
                    response.raise_for_status()
                    data = await response.json(content_type=None)

                definitions = []
                if isinstance(data, list):
                    for entry in data:
                        for meaning in entry.get("meanings", []):
                            for item in meaning.get("definitions", []):
                                value = item.get("definition", "").strip()
                                if value and value not in definitions:
                                    definitions.append(value)
                if definitions:
                    definition = definitions[0][:450]
                    external_definition = True
                    dictionary_cache[word] = {
                        "fetched_at": time.time(),
                        "definition": definition,
                    }
                    save_country_cache()
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
                log.warning("Dictionary lookup failed for '%s': %s", word, error)

    definition = definition or fallback_definition
    source = (
        "Источник: Wiktionary через Free Dictionary API"
        if external_definition
        else "Источник: резервная подборка PolyLizard"
    )
    return f"🗣️ **Слово дня: {word}**\n{definition}\n{source}"


async def community_question_text(today):
    questions_cache = country_data_cache.setdefault("community_questions", {})
    day_key = today.isoformat()
    cached = questions_cache.get(day_key)
    if isinstance(cached, dict) and cached.get("question"):
        return cached["question"]

    class_id, _ = random.choice(WIKIDATA_QUESTION_CLASSES)
    sparql = f"""
    SELECT ?label ?description WHERE {{
      ?item wdt:P31 wd:{class_id};
            rdfs:label ?label.
      FILTER(LANG(?label) = "ru")
      OPTIONAL {{
        ?item schema:description ?description.
        FILTER(LANG(?description) = "ru")
      }}
      FILTER(STRLEN(STR(?label)) > 2 && STRLEN(STR(?label)) < 65)
    }}
    ORDER BY RAND()
    LIMIT 1
    """
    try:
        if HTTP_SESSION is None or HTTP_SESSION.closed:
            raise RuntimeError("HTTP session is not ready")

        headers = {
            "Accept": "application/sparql-results+json",
            "User-Agent": "PolyLizard/1.0 (Discord community bot)",
        }
        async with HTTP_SESSION.get(
            WIKIDATA_QUERY_URL,
            params={"query": sparql, "format": "json"},
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=18),
        ) as response:
            response.raise_for_status()
            data = await response.json(content_type=None)

        bindings = data.get("results", {}).get("bindings", [])
        if bindings:
            item = bindings[0]
            label = item.get("label", {}).get("value", "").strip()
            description = item.get("description", {}).get("value", "").strip()
            if label:
                topic = f"**{label}**"
                if description:
                    topic += f" — {description[:220]}"
                question = (
                    f"💬 **Вопрос дня**\n"
                    f"Тема сегодня — {topic}\n"
                    f"Что вам известно об этом? Что было бы интересно узнать?"
                    f"\nИсточник темы: Wikidata"
                )
                questions_cache[day_key] = {"question": question}
                save_country_cache()
                return question

        raise ValueError("Wikidata returned no Russian topic")
    except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError, ValueError) as error:
        log.warning("Wikidata question lookup failed: %s; using built-in question", error)
        question = COMMUNITY_QUESTIONS[today.toordinal() % len(COMMUNITY_QUESTIONS)]
        return f"💬 **Вопрос дня**\n{question}\nИсточник: резервная подборка PolyLizard"


def save_community_settings():
    try:
        COMMUNITY_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = COMMUNITY_FILE.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(community_settings, file, ensure_ascii=False, indent=2)
        temporary_file.replace(COMMUNITY_FILE)
    except OSError:
        log.exception("Could not save community activity settings")


def community_daily_text(activity, today):
    index = today.toordinal()
    if activity == "word":
        word, definition = COMMUNITY_WORDS[index % len(COMMUNITY_WORDS)]
        return f"🗣️ **Слово дня: {word}**\n{definition}"
    if activity == "question":
        question = COMMUNITY_QUESTIONS[index % len(COMMUNITY_QUESTIONS)]
        return f"💬 **Вопрос дня**\n{question}"
    if activity == "country":
        country, fact = COMMUNITY_COUNTRIES[index % len(COMMUNITY_COUNTRIES)]
        return f"🌍 **Страна дня: {country}**\n{fact}"
    raise ValueError(f"Unknown community activity: {activity}")


async def build_community_translations(text, guild_key):
    enabled = [
        code for code in preferences.get(guild_key, [])
        if code in SUPPORTED_CODES
    ]
    if not enabled:
        return text

    async def translate_target(target):
        if target == "ru":
            return target, text
        try:
            translated, _ = await translate_message(
                text, target, "ru", guild_id=int(guild_key)
            )
            return target, translated
        except Exception as error:
            log.warning("Community post translation failed (ru -> %s): %s", target, error)
            return target, None

    results = await asyncio.gather(*(translate_target(code) for code in sorted(enabled)))
    lines = []
    for language, translated in results:
        if translated:
            lines.append(f"{LANGUAGE_FLAGS.get(language, '🌐')} {translated}")
    return "\n".join(lines) if lines else text


async def send_community_post(channel, content):
    chunks = []
    remaining = content.strip()
    while remaining:
        if len(remaining) <= 1900:
            chunks.append(remaining)
            break
        split_at = remaining.rfind("\n", 0, 1900)
        if split_at < 500:
            split_at = remaining.rfind(" ", 0, 1900)
        if split_at < 1:
            split_at = 1900
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()
    for chunk in chunks:
        await channel.send(
            chunk,
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def fetch_funny_animal_post(settings):
    """Find a funny animal photo on Wikimedia Commons using its public API."""
    if HTTP_SESSION is None or HTTP_SESSION.closed:
        raise RuntimeError("HTTP session is unavailable")

    # Search specifically for humorous animal photos, not generic animal images.
    search_queries = ["funny animal", "funny cats", "funny dogs", "silly animals"]
    random.shuffle(search_queries)
    headers = {
        "User-Agent": "PolyLizardDiscordBot/1.0 (daily funny animal picture)"
    }
    candidates = []
    used_query = None
    for search_query in search_queries:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": search_query,
            "gsrnamespace": 6,
            "gsrlimit": 50,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": 1200,
            "format": "json",
            "formatversion": 2,
        }
        try:
            async with HTTP_SESSION.get(
                WIKIMEDIA_COMMONS_API,
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError):
            log.exception("Wikimedia Commons search failed for %r", search_query)
            continue

        pages = payload.get("query", {}).get("pages", [])
        if isinstance(pages, dict):
            pages = list(pages.values())
        for page in pages:
            title = page.get("title", "")
            image_info = (page.get("imageinfo") or [{}])[0]
            mime = image_info.get("mime", "")
            image_url = image_info.get("thumburl") or image_info.get("url", "")
            if (
                mime.startswith("image/")
                and mime != "image/svg+xml"
                and image_url.startswith("https://")
                and title.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif"))
            ):
                candidates.append({
                    "title": title.removeprefix("File:"),
                    "image_url": image_url,
                    "page_url": "https://commons.wikimedia.org/wiki/" + quote(title.replace(" ", "_")),
                })
        if candidates:
            used_query = search_query
            break

    if not candidates:
        raise RuntimeError("Wikimedia Commons returned no suitable funny animal photos")

    previous_ids = set(settings.get("recent_animal_post_ids", []))
    fresh = [item for item in candidates if item["page_url"] not in previous_ids]
    selected = random.choice(fresh or candidates)
    recent_ids = list(previous_ids)
    recent_ids.append(selected["page_url"])
    settings["recent_animal_post_ids"] = recent_ids[-30:]
    log.info("ANIMAL IMAGE FOUND: source=Wikimedia Commons query=%r title=%r", used_query, selected["title"])
    return {
        "title": selected["title"][:250],
        "image_url": selected["image_url"],
        "permalink": selected["page_url"],
        "author": "PolyLizard",
        "subreddit": "Wikimedia Commons",
    }

async def publish_community_activity(guild_key, settings, activity, today):
    channel_id = settings.get("channel_id")
    try:
        channel = bot.get_channel(int(channel_id)) if channel_id else None
        if channel is None and channel_id:
            channel = await bot.fetch_channel(int(channel_id))
    except (TypeError, ValueError, discord.NotFound, discord.Forbidden, discord.HTTPException):
        log.warning("Community channel unavailable for guild %s", guild_key)
        return False

    if not isinstance(channel, discord.TextChannel):
        log.warning("Community target is not a text channel for guild %s", guild_key)
        return False

    try:
        if activity == "animal":
            post = await fetch_funny_animal_post(settings)
            embed = discord.Embed(
                title=f"🐾 Улыбка дня: {post['title']}",
                color=discord.Color.blurple(),
            )
            embed.set_image(url=post["image_url"])
            await channel.send(embed=embed)
            return True

        if activity == "morning":
            enabled = [
                code for code in preferences.get(guild_key, [])
                if code in MORNING_GREETINGS
            ]
            language = random.choice(enabled or list(MORNING_GREETINGS))
            content = f"{LANGUAGE_FLAGS.get(language, '🌐')} {MORNING_GREETINGS[language]}"
        else:
            if activity == "country":
                base_text = await community_country_text(today)
            elif activity == "word":
                base_text = await community_word_text(today)
            elif activity == "question":
                base_text = await community_question_text(today)
            else:
                base_text = community_daily_text(activity, today)
            content = await build_community_translations(base_text, guild_key)

        await send_community_post(channel, content)
        return True
    except (discord.Forbidden, discord.HTTPException, OSError):
        log.exception("Could not publish community activity %s for guild %s", activity, guild_key)
        return False
    except Exception:
        log.exception("Unexpected error publishing community activity %s for guild %s", activity, guild_key)
        return False


@tasks.loop(minutes=1)
async def community_activities_loop():
    now = datetime.now(MOSCOW_TZ)
    today = now.date()
    today_key = today.isoformat()

    for guild_key, settings in list(community_settings.items()):
        if not isinstance(settings, dict) or not settings.get("enabled"):
            continue

        last_sent = settings.setdefault("last_sent_dates", {})
        for activity, (hour, minute) in COMMUNITY_SCHEDULE.items():
            if now.hour != hour or now.minute != minute:
                continue
            if last_sent.get(activity) == today_key:
                continue

            sent = await publish_community_activity(guild_key, settings, activity, today)
            if sent:
                last_sent[activity] = today_key
                save_community_settings()


@community_activities_loop.before_loop
async def before_community_activities_loop():
    await bot.wait_until_ready()


@bot.tree.command(
    name="community_enable",
    description="Enable daily International Community activities (admins only)",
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
        f"🌍 Ежедневные активности International Community включены в {channel.mention}.\n"
        "Публикации (МСК): 09:00 приветствие · 12:00 слово дня · "
        "15:00 вопрос дня · 20:45 картинка с животным · 21:00 страна дня.",
        ephemeral=True,
    )


@bot.tree.command(
    name="community_disable",
    description="Disable daily International Community activities (admins only)",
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
        "⛔ Ежедневные активности International Community отключены.",
        ephemeral=True,
    )


@bot.tree.command(
    name="community_status",
    description="Show daily International Community activity settings (admins only)",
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
            f"🌍 **International Community: включено**\n"
            f"Канал: {channel_text}\n"
            "Расписание (МСК): 09:00 приветствие · 12:00 слово дня · "
            "15:00 вопрос дня · 20:45 картинка с животным · 21:00 страна дня."
        )
    else:
        answer = "International Community отключено. Используйте /community_enable."
    await interaction.response.send_message(
        answer,
        ephemeral=True,
        allowed_mentions=discord.AllowedMentions.none(),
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


@bot.event
async def on_ready():
    global commands_synced

    if not commands_synced:
        await bot.tree.sync()
        commands_synced = True

    if animal_auto_import_was_enabled() and not animal_auto_import_task:
        start_animal_auto_import()

    if COMMUNITY_ACTIVITIES_PAUSED:
        log.info("Community activities are temporarily paused")
    elif not community_activities_loop.is_running():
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
                if candidate.lang in SUPPORTED_CODES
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

            if cyrillic_source in SUPPORTED_CODES:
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
        elif source not in SUPPORTED_CODES:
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
        if source not in SUPPORTED_CODES and latin_letters and len(latin_letters) <= 20:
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
                    text, target, source, guild_id=message.guild.id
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

        # Split all successful translations into Discord-sized messages.
        translation_blocks = []

        for target, translated in results:
            if translated:
                first_prefix = f"-# {LANGUAGE_FLAGS.get(target, '🌐')} "
                continuation_prefix = "-# "
                flag_pending = True

                # Keep the language flag once per translation; use subtext
                # formatting on every line without repeating the flag.
                for translated_line in translated.strip().splitlines():
                    remaining = translated_line.strip()

                    if not remaining:
                        translation_blocks.append(continuation_prefix.rstrip())
                        continue

                    while remaining:
                        prefix = first_prefix if flag_pending else continuation_prefix
                        max_text_length = 1900 - len(prefix)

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
                            flag_pending = False

        if not translation_blocks:
            if is_edit:
                await remove_translation_messages(message.id, message.channel)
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

        # On edits, update the existing translation messages instead of posting duplicates.
        existing_ids = translation_messages.get(str(message.id), []) if is_edit else []
        updated_ids = []

        for index, chunk in enumerate(message_chunks):
            translated_message = None
            if index < len(existing_ids):
                try:
                    translated_message = await message.channel.fetch_message(existing_ids[index])
                    await translated_message.edit(
                        content=chunk,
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
                    translated_message = await message.reply(
                        chunk,
                        mention_author=False,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                else:
                    translated_message = await message.channel.send(
                        chunk,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )

            updated_ids.append(translated_message.id)

        # Remove old continuation messages if the edited text now needs fewer chunks.
        for old_id in existing_ids[len(message_chunks):]:
            try:
                old_message = await message.channel.fetch_message(old_id)
                await old_message.delete()
            except discord.NotFound:
                continue
            except (discord.Forbidden, discord.HTTPException):
                log.exception(
                    "Could not delete obsolete translated message %s for original %s",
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


@bot.event
async def on_message(message: discord.Message):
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
