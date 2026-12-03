# PolyLizard

A multilingual Discord translation bot written in Python.

## Features

- Automatic source-language detection.
- Server-wide target-language configuration by administrators.
- Optional per-channel translation.
- Translations are posted as replies to the original message.
- Supported target languages: Russian, English, German, French, Italian, Dutch, Spanish, and Portuguese.
- Daily multilingual morning greetings.
- Google Translate (unofficial Googletrans client) as the primary translation engine.
- MyMemory API as a fallback when Googletrans fails or is rate-limited.
- Persistent SQLite translation cache to avoid repeating successful translations.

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
- MYMEMORY_EMAIL: optional MyMemory contact email, if you have one

If the host supports persistent storage, mount the configured DATA_DIR (default: /app/data) so server settings and the SQLite translation cache survive restarts. The cache database is stored at `/app/data/translation_cache.sqlite3` by default.

## Translation engines and limitations

PolyLizard tries Googletrans first. Googletrans is an unofficial client for Google Translate's web interface, not the official Google Cloud Translation API. It is not guaranteed to be available, unlimited, or stable; Google may rate-limit requests or change its interface.

If Googletrans fails, PolyLizard tries MyMemory. MyMemory requests are split to stay below the service's request-size limit. Anonymous MyMemory usage is subject to daily quotas and other service limits.

Both providers receive message text for translation. Do not use the bot to translate private or sensitive information.

Documentation:
- Googletrans fork: https://github.com/UnBonWhisky/googletrans
- MyMemory API: https://mymemory.translated.net/doc/spec.php
- MyMemory usage limits: https://mymemory.translated.net/doc/usagelimits.php
- MyMemory terms: https://mymemory.translated.net/terms-and-conditions
