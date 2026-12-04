"""Local multilingual animal dictionary with on-demand GBIF expansion."""
import asyncio
import json
import logging
import re
import time
import unicodedata
from pathlib import Path

_DICTIONARY_PATH = Path(__file__).resolve().with_name("animal_dictionary.json")
_RUNTIME_CACHE_PATH = Path("/app/data/animal_dictionary_cache.json")
_LOCAL_CACHE_PATH = Path(__file__).resolve().with_name("animal_dictionary_cache.json")
_ANIMALS = None
_GBIF_API = "https://api.gbif.org/v1"
_GBIF_CACHE = {}
_GBIF_CACHE_SECONDS = 6 * 60 * 60
_GBIF_SEMAPHORE = asyncio.Semaphore(8)
_DICTIONARY_LOCK = asyncio.Lock()
log = logging.getLogger(__name__)

_LANGUAGE_CODES = {
    "ru": "ru", "rus": "ru",
    "en": "en", "eng": "en",
    "de": "de", "deu": "de", "ger": "de",
    "fr": "fr", "fra": "fr", "fre": "fr",
    "it": "it", "ita": "it",
    "nl": "nl", "nld": "nl", "dut": "nl",
}

_CLASS_GROUPS = {
    "mammalia": "mammals",
    "aves": "birds",
    "reptilia": "reptiles",
    "amphibia": "amphibians",
    "actinopterygii": "fish",
    "chondrichthyes": "fish",
    "sarcopterygii": "fish",
    "myxini": "fish",
    "cephalaspidomorphi": "fish",
    "insecta": "insects",
    "arachnida": "arachnids",
    "malacostraca": "crustaceans",
    "gastropoda": "molluscs",
    "bivalvia": "molluscs",
    "cephalopoda": "molluscs",
}


def _normalize(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    value = value.replace("ё", "е")
    value = re.sub(r"[_’']", " ", value)
    value = re.sub(r"[^\w -]+", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def _merge_record(existing, incoming):
    _merge_names(existing.setdefault("names", {}), incoming.get("names", {}))
    for alias in incoming.get("synonyms", []):
        if alias and _normalize(alias) not in {
            _normalize(value) for value in existing.setdefault("synonyms", [])
        }:
            existing["synonyms"].append(alias)
    for field in ("gbif_key", "source", "image_query", "group"):
        if incoming.get(field) and not existing.get(field):
            existing[field] = incoming[field]
    return existing


def _load_animals():
    global _ANIMALS
    if _ANIMALS is not None:
        return _ANIMALS

    try:
        with _DICTIONARY_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
        animals = data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        animals = []

    # Runtime discoveries are stored separately from the GitHub seed file.
    # Bothost keeps /app/data across bot restarts and deployments.
    for cache_path in (_RUNTIME_CACHE_PATH, _LOCAL_CACHE_PATH):
        try:
            with cache_path.open("r", encoding="utf-8") as file:
                cached_records = json.load(file)
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(cached_records, list):
            continue
        for incoming in cached_records:
            if not isinstance(incoming, dict):
                continue
            scientific_name = _normalize(incoming.get("scientific_name"))
            gbif_key = incoming.get("gbif_key")
            existing = next(
                (
                    item for item in animals
                    if (gbif_key and item.get("gbif_key") == gbif_key)
                    or (
                        scientific_name
                        and _normalize(item.get("scientific_name")) == scientific_name
                    )
                ),
                None,
            )
            if existing:
                _merge_record(existing, incoming)
            else:
                animals.append(incoming)

    _ANIMALS = animals
    return _ANIMALS


def find_animal(name):
    """Return a record only when the complete name matches an alias."""
    normalized = _normalize(name)
    if not normalized:
        return None

    for animal in _load_animals():
        names = animal.get("names", {})
        if isinstance(names, dict):
            for language_names in names.values():
                if isinstance(language_names, list) and any(
                    _normalize(alias) == normalized for alias in language_names
                ):
                    return animal

        synonyms = animal.get("synonyms", [])
        if isinstance(synonyms, list) and any(
            _normalize(alias) == normalized for alias in synonyms
        ):
            return animal

        scientific_name = animal.get("scientific_name")
        if scientific_name and _normalize(scientific_name) == normalized:
            return animal
    return None


def _merge_names(target, incoming):
    for language, aliases in incoming.items():
        if not isinstance(aliases, list):
            continue
        existing = target.setdefault(language, [])
        known = {_normalize(alias) for alias in existing}
        for alias in aliases:
            if alias and _normalize(alias) not in known:
                existing.append(alias)
                known.add(_normalize(alias))


async def _store_animal_record(record):
    """Merge a GBIF record into the local JSON file using an atomic replace."""
    global _ANIMALS
    async with _DICTIONARY_LOCK:
        animals = _load_animals()
        scientific_name = _normalize(record.get("scientific_name"))
        gbif_key = record.get("gbif_key")
        existing = next(
            (
                item for item in animals
                if (gbif_key and item.get("gbif_key") == gbif_key)
                or (
                    scientific_name
                    and _normalize(item.get("scientific_name")) == scientific_name
                )
            ),
            None,
        )

        if existing:
            _merge_names(existing.setdefault("names", {}), record.get("names", {}))
            _merge_names(
                {"synonyms": existing.setdefault("synonyms", [])},
                {"synonyms": record.get("synonyms", [])},
            )
            if not existing.get("image_query"):
                existing["image_query"] = record.get("image_query")
            if not existing.get("group"):
                existing["group"] = record.get("group", "other_animals")
            if record.get("gbif_key"):
                existing.setdefault("gbif_key", record["gbif_key"])
            if record.get("source"):
                existing.setdefault("source", record["source"])
        else:
            animals.append(record)

        cache_path = _RUNTIME_CACHE_PATH
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            cache_path = _LOCAL_CACHE_PATH

        temporary_path = cache_path.with_suffix(".json.tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(animals, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(cache_path)
        _ANIMALS = animals
        return existing or record


async def resolve_gbif_animal(candidate, session):
    """Find an exact GBIF animal name, cache its multilingual aliases locally."""
    normalized = _normalize(candidate)
    if not normalized or session is None or session.closed:
        return None

    cached = _GBIF_CACHE.get(normalized)
    now = time.monotonic()
    if cached and now - cached[0] < _GBIF_CACHE_SECONDS:
        return cached[1]

    headers = {
        "Accept": "application/json",
        "Accept-Language": "en",
        "User-Agent": "PolyLizard Discord bot (multilingual animal dictionary)",
    }

    try:
        async with _GBIF_SEMAPHORE:
            async with session.get(
                _GBIF_API + "/species/search",
                params={"q": candidate, "qField": "VERNACULAR", "limit": 20},
                headers=headers,
                timeout=__import__("aiohttp").ClientTimeout(total=8),
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)

            results = payload.get("results", []) if isinstance(payload, dict) else []
            exact = []
            for item in results:
                kingdom = str(item.get("kingdom") or "").casefold()
                is_animal = kingdom == "animalia" or str(item.get("kingdomKey") or "") == "1"
                if not is_animal:
                    continue

                exact_names = (
                    item.get("vernacularName"),
                    item.get("canonicalName"),
                    item.get("scientificName"),
                )
                if any(_normalize(value) == normalized for value in exact_names if value):
                    exact.append(item)

            if not exact:
                _GBIF_CACHE[normalized] = (now, None)
                return None

            # Prefer species-level matches, then the most specific available rank.
            rank_order = {
                "SPECIES": 0, "SUBSPECIES": 1, "VARIETY": 2,
                "FORM": 3, "GENUS": 4, "FAMILY": 5, "ORDER": 6,
                "CLASS": 7, "PHYLUM": 8,
            }
            exact.sort(key=lambda item: rank_order.get(item.get("rank"), 20))
            taxon = exact[0]
            key = taxon.get("key")
            if not key:
                return None

            async with session.get(
                _GBIF_API + f"/species/{key}/vernacularNames",
                params={"limit": 1000},
                headers=headers,
                timeout=__import__("aiohttp").ClientTimeout(total=8),
            ) as response:
                response.raise_for_status()
                names_payload = await response.json(content_type=None)

            names = {code: [] for code in ("ru", "en", "de", "fr", "it", "nl")}
            vernaculars = names_payload.get("results", []) if isinstance(names_payload, dict) else []
            vernaculars.sort(key=lambda item: bool(item.get("preferred")), reverse=True)
            for item in vernaculars:
                language = _LANGUAGE_CODES.get(str(item.get("language") or "").lower())
                name = str(item.get("vernacularName") or "").strip()
                if language and name:
                    names[language].append(name)

            # Keep only taxa with at least one supported-language common name.
            # Scientific Latin names alone are not useful for ordinary chat matching.
            if not any(names.values()):
                _GBIF_CACHE[normalized] = (time.monotonic(), None)
                return None

            english_name = next(iter(names["en"]), None)
            image_query = english_name or candidate
            class_name = str(taxon.get("class") or "").casefold()
            group = _CLASS_GROUPS.get(class_name, "other_animals")

            record = {
                "scientific_name": taxon.get("canonicalName") or taxon.get("scientificName"),
                "image_query": image_query,
                "group": group,
                "names": {
                    language: list(dict.fromkeys(aliases))
                    for language, aliases in names.items()
                    if aliases
                },
                "synonyms": [],
                "gbif_key": key,
                "source": "GBIF",
            }

            try:
                async with session.get(
                    _GBIF_API + f"/species/{key}/synonyms",
                    params={"limit": 100},
                    headers=headers,
                    timeout=__import__("aiohttp").ClientTimeout(total=8),
                ) as response:
                    response.raise_for_status()
                    synonyms_payload = await response.json(content_type=None)
                synonym_rows = (
                    synonyms_payload.get("results", [])
                    if isinstance(synonyms_payload, dict) else []
                )
                for synonym in synonym_rows:
                    synonym_name = (
                        synonym.get("canonicalName") or synonym.get("scientificName")
                    )
                    if synonym_name:
                        record["synonyms"].append(synonym_name)
            except Exception:
                # The accepted taxon and its common names are enough if synonyms fail.
                pass

            stored = await _store_animal_record(record)
            _GBIF_CACHE[normalized] = (time.monotonic(), stored)
            return stored

    except Exception as error:
        # Do not cache temporary network failures for hours; retry on a later message.
        log.warning("GBIF ANIMAL LOOKUP FAILED for %r: %s", candidate, error)
        return None



async def expand_gbif_animal_dictionary(session, limit=100):
    """Import up to 10,000 accepted animal species with supported common names."""
    if session is None or session.closed:
        raise RuntimeError("HTTP session is not ready")

    limit = max(1, min(int(limit), 10000))
    state_path = _RUNTIME_CACHE_PATH.with_name("animal_dictionary_import_state.json")
    local_state_path = _DICTIONARY_PATH.with_name("animal_dictionary_import_state.json")
    state = {}
    for candidate_path in (state_path, local_state_path):
        try:
            with candidate_path.open("r", encoding="utf-8") as file:
                loaded_state = json.load(file)
            if isinstance(loaded_state, dict):
                state = loaded_state
                state_path = candidate_path
                break
        except (OSError, json.JSONDecodeError):
            continue

    if state.get("complete"):
        return {
            "added": 0, "updated": 0, "offset": int(state.get("offset", 0)),
            "total": int(state.get("count", 0)), "complete": True,
            "imported": 0, "skipped_without_names": 0,
        }

    offset = max(0, int(state.get("offset", 0)))
    headers = {
        "Accept": "application/json",
        "Accept-Language": "en",
        "User-Agent": "PolyLizard Discord bot (GBIF animal dictionary importer)",
    }
    supported_languages = ("ru", "en", "de", "fr", "it", "nl")
    rows = []
    total = int(state.get("count", 0))

    # GBIF paginates large searches; fetch up to 1,000 taxa per request.
    while len(rows) < limit:
        page_size = min(1000, limit - len(rows))
        async with _GBIF_SEMAPHORE:
            async with session.get(
                _GBIF_API + "/species/search",
                params={
                    "higherTaxonKey": 1, "rank": "SPECIES", "status": "ACCEPTED",
                    "limit": page_size, "offset": offset + len(rows),
                },
                headers=headers,
                timeout=__import__("aiohttp").ClientTimeout(total=30),
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)

        page = payload.get("results", []) if isinstance(payload, dict) else []
        if isinstance(payload, dict):
            total = int(payload.get("count", total))
        if not page:
            break
        rows.extend(item for item in page if isinstance(item, dict))
        if len(page) < page_size:
            break

    async def load_names(taxon):
        key = taxon.get("key")
        if not key:
            return None

        names_payload = None
        last_error = None
        for attempt in range(3):
            try:
                async with _GBIF_SEMAPHORE:
                    async with session.get(
                        _GBIF_API + f"/species/{key}/vernacularNames",
                        params={"limit": 1000},
                        headers=headers,
                        timeout=__import__("aiohttp").ClientTimeout(total=20),
                    ) as response:
                        response.raise_for_status()
                        names_payload = await response.json(content_type=None)
                last_error = None
                break
            except Exception as error:
                last_error = error
                log.warning(
                    "GBIF VERNACULAR NAMES RETRY %s/3 for key=%s: %s",
                    attempt + 1, key, error,
                )
                if attempt < 2:
                    await asyncio.sleep(1.5 * (attempt + 1))

        if last_error is not None:
            raise RuntimeError(f"GBIF names request failed for key={key}") from last_error

        names = {code: [] for code in supported_languages}
        vernaculars = (
            names_payload.get("results", [])
            if isinstance(names_payload, dict) else []
        )
        vernaculars.sort(key=lambda item: bool(item.get("preferred")), reverse=True)
        for item in vernaculars:
            language = _LANGUAGE_CODES.get(str(item.get("language") or "").lower())
            name = str(item.get("vernacularName") or "").strip()
            if language and name and name not in names[language]:
                names[language].append(name)

        english_name = next(iter(names["en"]), None)
        fallback_name = str(taxon.get("vernacularName") or "").strip()
        if fallback_name and not english_name:
            names["en"].append(fallback_name)
            english_name = fallback_name

        if not any(names.values()):
            return None

        scientific_name = taxon.get("canonicalName") or taxon.get("scientificName")
        if not scientific_name:
            return None

        class_name = str(taxon.get("class") or "").casefold()
        return {
            "scientific_name": scientific_name,
            "image_query": english_name or next(
                (aliases[0] for aliases in names.values() if aliases), scientific_name
            ),
            "group": _CLASS_GROUPS.get(class_name, "other_animals"),
            "names": {
                language: aliases for language, aliases in names.items() if aliases
            },
            "synonyms": [],
            "gbif_key": key,
            "source": "GBIF",
        }

    # Process in manageable slices while retaining the requested 10,000-item batch.
    records = []
    skipped_without_names = 0
    slice_size = 250
    for index in range(0, len(rows), slice_size):
        batch = rows[index:index + slice_size]
        loaded = await asyncio.gather(
            *(load_names(taxon) for taxon in batch),
            return_exceptions=True,
        )
        failures = [item for item in loaded if isinstance(item, Exception)]
        if failures:
            raise RuntimeError(
                f"GBIF временно не ответил для {len(failures)} записей. "
                "Позиция импорта не изменена — повторите команду."
            ) from failures[0]
        records.extend(item for item in loaded if isinstance(item, dict))
        skipped_without_names += sum(item is None for item in loaded)

    # Merge all records in memory and write the cache once, not once per species.
    global _ANIMALS
    async with _DICTIONARY_LOCK:
        animals = _load_animals()
        before = len(animals)
        by_key = {
            item.get("gbif_key"): item for item in animals
            if isinstance(item, dict) and item.get("gbif_key")
        }
        by_scientific = {
            _normalize(item.get("scientific_name")): item for item in animals
            if isinstance(item, dict) and item.get("scientific_name")
        }
        for record in records:
            existing = by_key.get(record.get("gbif_key")) or by_scientific.get(
                _normalize(record.get("scientific_name"))
            )
            if existing:
                _merge_record(existing, record)
            else:
                animals.append(record)
                if record.get("gbif_key"):
                    by_key[record["gbif_key"]] = record
                if record.get("scientific_name"):
                    by_scientific[_normalize(record["scientific_name"])] = record

        cache_path = _RUNTIME_CACHE_PATH
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            cache_path = _LOCAL_CACHE_PATH
        temporary_path = cache_path.with_suffix(".json.tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(animals, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(cache_path)
        _ANIMALS = animals
        after = len(animals)

    next_offset = offset + len(rows)
    complete = not rows or next_offset >= total
    state = {
        "offset": next_offset,
        "count": total,
        "complete": complete,
        "last_batch": len(records),
        "skipped_without_names": skipped_without_names,
        "updated_at": int(time.time()),
    }
    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = state_path.with_suffix(".json.tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(state, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(state_path)
    except OSError:
        log.exception("Could not save GBIF import progress in /app/data; trying local fallback")
        try:
            local_state_path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path = local_state_path.with_suffix(".json.tmp")
            with temporary_path.open("w", encoding="utf-8") as file:
                json.dump(state, file, ensure_ascii=False, indent=2)
                file.write("\n")
            temporary_path.replace(local_state_path)
        except OSError:
            log.exception("Could not save GBIF import progress in local fallback either")

    return {
        "added": max(0, after - before),
        "updated": max(0, len(records) - max(0, after - before)),
        "offset": next_offset,
        "total": total,
        "complete": complete,
        "imported": len(records),
        "skipped_without_names": skipped_without_names,
    }

def animal_dictionary_stats():
    animals = _load_animals()
    groups = sorted({
        item.get("group", "other")
        for item in animals
        if isinstance(item, dict)
    })
    return {"animals": len(animals), "groups": groups}
