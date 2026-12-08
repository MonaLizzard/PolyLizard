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
- Customizable welcome messages for new members in `🗨️main-chat`, translated into all eight supported languages.
- One daily community activity: a morning greeting at 09:00 Moscow time, in a randomly selected enabled language.
- Catnip rewards: members earn 1 Catnip per qualifying message in the configured media channels. The automatically created `#viral-video` channel is video-only: video attachments and YouTube/Facebook video links earn 1 Catnip each; photos and plain text do not. Notifications are posted to the activity log channel.
- Administrative slash commands for language settings, channel settings, glossary management, cache clearing, and morning greeting control.

## Owner-only publishing

The Discord application owner can publish a plain-text message as the bot with `/bot_publish channel message`. The command verifies the application owner, only accepts a text channel from the current server, limits messages to Discord's 2,000-character limit, and suppresses automatic mention notifications.

## PolyLizard Games

On the configured International Community server, the bot creates the game and video-sharing channels if they do not already exist:

- `#rock-paper-scissors`
- `#tic-tac-toe`
- `#gecko-hunt`
- `#viral-video` — share viral videos and earn 1 Catnip per qualifying video post.

Administrators can start a round immediately with `/gecko_hunt_start`. Gecko Hunt also runs automatically at a random interval of 2–6 hours. The bot announces each appearance in the activity log channel, posts a catch button in `#gecko-hunt`, and gives the first successful player 5 Catnip. Each hunt stays open for five minutes. The active round and next scheduled time are persisted in `games_state.json`, so a bot restart does not reset the schedule or an active round. The bot needs **Manage Channels** to create missing game channels, plus permission to send messages and embed links in the game and announcement channels.

The `#rock-paper-scissors` and `#tic-tac-toe` channels each contain a persistent **Invite a player** button. Press it, choose a member, and the bot posts a public invitation with Accept and Decline buttons; only the invited member can respond. Accepting starts the game. The `/rps @member` and `/tic_tac_toe @member` slash commands remain available as direct-start alternatives. In Rock-Paper-Scissors, each player privately selects rock, paper, or scissors; choices are revealed after both have chosen. Matches expire after three minutes. In Tic-Tac-Toe, X moves first; players take turns selecting the nine buttons. The game detects wins and draws, rejects out-of-turn or occupied-square clicks, and expires after five minutes.

## Catnip rewards

The configured International Community server awards 1 Catnip for each qualifying message posted in one of the three configured media channels. A message qualifies if it includes at least one photo/video attachment or a YouTube/Facebook link. Multiple attachments or links in the same message still award only one point. Duplicate message events do not award points twice.

The bot posts the member, source channel, message link, and Catnip earned to the activity log channel. Members can use `/activity_points` to check their Catnip balance. Daily bonus tasks are available through `/daily_tasks`: post a photo (+2 Catnip), share a video (+3 Catnip), or share a YouTube/Facebook link (+2 Catnip). Each task can be claimed once per member per day, resetting at 00:00 Moscow time. Regular qualifying posts still earn their existing +1 Catnip; daily task bonuses are additional. Catnip balances and processed message IDs are stored in `activity_points.json` inside `DATA_DIR`.
`/activity_top` shows the server's top 10 Catnip earners. `/activity_history` shows each member their 10 most recent Catnip awards, including the reason, source channel when available, and relative time. New awards are recorded in a bounded history (up to 5,000 entries) in `activity_points.json`; existing balances remain intact.

## Welcome messages

Server administrators can customize the member-join message with `/welcome_set`. The source language can be selected explicitly or auto-detected. Every welcome is translated into all eight supported languages, independently of the server's ordinary translation-language settings.

- `/welcome_set message [source_language]` — save the welcome text.
- `/welcome_status` — show the current text and source language.
- `/welcome_reset` — restore the default welcome text.

Supported placeholders:
- `{user}` — the new member's display name (the member is also mentioned once above the translations).
- `{count}` — the current server member count.

The welcome text is limited to 350 characters and is stored separately for each server in `welcome_settings.json` inside `DATA_DIR`. The message is posted in `🗨️main-chat` by default; configure `WELCOME_CHANNEL_NAME` to use another channel name.

## AI assistant (Vireonix)

The optional AI assistant responds when a member mentions the bot or replies to one of its messages. Server administrators can enable or disable it with `/ai_enable` and `/ai_disable`.

The assistant uses Vireonix's OpenAI-compatible API and does not require an account, API key, or authorization header. The default endpoint is `https://vireonix.ai/v1/chat/completions`; the public model selector is `auto`.

Optional environment variables:

- `VIREONIX_API_URL`: API endpoint; defaults to the endpoint above.
- `VIREONIX_MODEL`: model selector; defaults to `auto`.

The assistant keeps up to 10 recent messages per member and channel in RAM. This context is cleared when the bot restarts. Existing request cooldowns and concurrency limits remain enabled.

**Privacy notice:** Vireonix's terms state that prompts, outputs, and related chat traces may be retained and used to improve services and train models. Tell server members that messages sent to the AI assistant are processed by Vireonix. Do not send passwords, authentication codes, sensitive personal information, or confidential server content. Review the provider's current terms and privacy policy before enabling the assistant.

## Code structure

The bot is split into small helper modules so core Discord event handling stays in `bot.py`:

- `ai_assistant.py` — optional Lizzard AI integration.
- `animal_dictionary.py` — animal dictionary lookup and expansion.
- `language_detection.py` — source-language detection and fallbacks.
- `message_utils.py` — Discord markup, emoji-only messages, and link checks.
- `translation_text_utils.py` — text chunking, emoji-cluster boundaries, and translation sanity checks.
- `translation_pipeline.py` — Discord-safe translation orchestration with mention and emoji preservation.
- `glossary_utils.py` — per-server terminology replacement and restoration.
- `translation_cache_utils.py` — translation cache keys and expiry.
- `json_storage.py` — safe JSON reads and atomic writes.
- `image_search_utils.py` — parsing image-search provider responses.
- `image_query_filters.py` — image query normalization and exclusion rules.
- `image_hash_utils.py` — perceptual image hashes and duplicate detection.

Unit tests live in `tests/` and run automatically through GitHub Actions on pushes and pull requests.

## Supported languages

Russian, English, German, French, Italian, Dutch, Spanish, and Portuguese.

## Translation engines

PolyLizard tries translation providers in this order:

1. Yandex — primary provider.
2. Googletrans — first fallback.
3. MyMemory — final fallback.

Yandex requests are paced by `YANDEX_MIN_REQUEST_INTERVAL` (default: 0.25 seconds). If Yandex returns HTTP 403 or 429, it is temporarily skipped for `YANDEX_COOLDOWN_SECONDS` (default: 60 seconds), allowing fallback providers to respond without waiting through a queue of repeated failures. Yandex requests time out after 10 seconds; MyMemory requests also use a 10-second timeout. Set a higher Yandex interval if the endpoint starts rate-limiting frequently.

Googletrans is an unofficial client for Google Translate's web interface, not the official Google Cloud Translation API. It is not guaranteed to be available, unlimited, or stable; Google may rate-limit requests or change its interface.

MyMemory usage is subject to daily quotas and other service limits. Requests are split to stay below the service's request-size limit.

## Requirements

- Python 3.12+
- A Discord bot application
- Discord Message Content Intent enabled
- Discord Server Members Intent enabled (required for join events)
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
- VIREONIX_API_URL, VIREONIX_MODEL: optional AI assistant settings described above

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


## Video generation (self-hosted ComfyUI, no API key)

PolyLizard can submit video jobs to an instance of [ComfyUI](https://github.com/Comfy-Org/ComfyUI) that you own or are authorized to use. ComfyUI is open source and supports video workflows such as Wan and LTX. This integration uses the instance's local workflow endpoint; it does not scrape or automate third-party generator websites.

The Discord slash command is `/video prompt:`. A ComfyUI server with a compatible video workflow and the required model files must already be running. A normal Discord bot host such as a small VPS does not provide the GPU needed to run video models.

Configure these environment variables:

- `COMFYUI_URL`: base URL of your own ComfyUI server (for example, `http://127.0.0.1:8188` when both processes run on the same machine).
- `VIDEO_WORKFLOW_FILE`: path to a ComfyUI workflow exported in API format (default: `/app/data/video_workflow_api.json`).
- `VIDEO_PROMPT_NODE_ID`: node ID in that workflow that contains the positive text prompt.
- `VIDEO_PROMPT_INPUT`: prompt input name in that node (default: `text`).
- `VIDEO_TIMEOUT_SECONDS`: maximum wait (default: 900).
- `VIDEO_MAX_BYTES`: maximum result size sent to Discord (default: 25165824).

Export the workflow using ComfyUI's **Save (API Format)** option. Configure the node ID and input name to match the selected text-encoder node. The workflow must produce an MP4, WebM, MOV, or MKV video output.

The integration is disabled until the URL, workflow file, and prompt node ID are configured. Do not expose an unauthenticated ComfyUI server directly to the public internet. Use a private network or a properly secured tunnel. Keep the existing Discord bot token and other secrets out of the workflow and repository.
