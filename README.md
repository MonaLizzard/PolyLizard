# PolyLizard

A multilingual Discord translation bot written in Python.

## Features

- Automatic source-language detection with supported-language filtering.
- Automatic translation into server-enabled languages.
- Optional per-channel translation.
- Translations are posted as replies to the original message.
- Edited source messages update their existing translations instead of creating duplicates.
- Discord custom emoji and mention markup are protected during translation.
- Per-server special-terms glossary with slash commands.
- Translation cache with persistent storage.
- Optional image lookup for messages mentioning a recognized animal, city, country, or food name. Matching images are posted without a caption.
- Daily community activities (Moscow time):
  - 09:00 — morning greeting
  - 12:00 — word of the day
  - 15:00 — question of the day
  - 20:45 — funny animal picture
  - 21:00 — country of the day
- Administrative slash commands for language settings, channel settings, glossary management, cache clearing, and community activities.

## Supported languages

Russian, English, German, French, Italian, Dutch, Spanish, and Portuguese.

## Translation engines

PolyLizard tries translation providers in this order:

1. Yandex — primary provider.
2. Googletrans — first fallback.
3. MyMemory — final fallback.

Googletrans is an unofficial client for Google Translate's web interface, not the official Google Cloud Translation API. It is not guaranteed to be available, unlimited, or stable; Google may rate-limit requests or change its interface.

MyMemory usage is subject to daily quotas and other service limits. Requests are split to stay below the service's request-size limit.

## Requirements

- Python 3.12+
- A Discord bot application
- Discord Message Content Intent enabled
- A hosting service that can run the included Dockerfile

## Run locally

Install dependencies:

    pip install -r requirements.txt

Set the bot token as an environment variable. In PowerShell:

    $env:DISCORD_TOKEN="YOUR_BOT_TOKEN"
    python bot.py

Never commit your Discord token to GitHub.

## Hosting

Build and run the included Dockerfile. Configure one of these environment variables:

- DISCORD_BOT_TOKEN or DISCORD_TOKEN: your Discord bot token
- MYMEMORY_EMAIL: optional MyMemory contact email

If the host supports persistent storage, mount the configured DATA_DIR (default: /app/data) so server settings, glossary entries, translation mappings, and caches survive restarts.

## Privacy and limitations

Translation providers receive message text for translation. The image lookup tries public Yandex Images first, then Bing Images and Google Images as fallbacks; community features may still use Wikidata and Wikimedia Commons. Do not use the bot to translate private or sensitive information.

The entity-image feature attempts a lookup for short standalone names and recognized food terms inside longer sentences using public Yandex, Bing, and Google Images pages, without API keys. Search engines may change their page structures or return CAPTCHA/rate limits; the bot does not attempt to bypass those restrictions, so image lookup is best-effort.

## Documentation

- Googletrans fork: https://github.com/UnBonWhisky/googletrans
- MyMemory API: https://mymemory.translated.net/doc/spec.php
- MyMemory usage limits: https://mymemory.translated.net/doc/usagelimits.php
- MyMemory terms: https://mymemory.translated.net/terms-and-conditions
- Wikidata API: https://www.wikidata.org/wiki/Wikidata:Data_access
- Wikimedia Commons API: https://www.mediawiki.org/wiki/API:Main_page
