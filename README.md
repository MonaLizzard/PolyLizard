# PolyLizard

A multilingual Discord translation bot written in Python.

## Features

- Members choose a preferred translation language with /language.
- Automatic source-language detection.
- Translations are posted as replies to the original message.
- Supported target languages: Russian, English, German, French, Italian, and Dutch.
- Preferences are stored in languages.json.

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

Build and run the included Dockerfile. Configure this environment variable:

- DISCORD_TOKEN: your Discord bot token

If the host supports persistent storage, mount it for languages.json so member preferences survive restarts.

## Translation service and limits

The first version uses the MyMemory translation API. Anonymous use is limited to 5,000 characters per day. Each request is limited to 500 bytes, so the bot splits longer messages into smaller requests.

MyMemory is a community translation service, so translations may be imperfect. Avoid using this bot for private or sensitive messages: message text is sent to the external translation provider.

Official documentation:
- https://mymemory.translated.net/doc/spec.php
- https://mymemory.translated.net/doc/usagelimits.php
- https://mymemory.translated.net/terms-and-conditions
