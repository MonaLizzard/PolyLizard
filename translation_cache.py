import asyncio
import hashlib
import logging
import time
from pathlib import Path

import aiosqlite

log = logging.getLogger("polylizard.cache")


class TranslationCache:
    """Persistent SQLite cache for successful translations."""

    def __init__(
        self,
        database_path: Path,
        ttl_seconds: int = 30 * 24 * 60 * 60,
        max_entries: int = 50_000,
    ):
        self.database_path = Path(database_path)
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self.connection = None
        self.lock = asyncio.Lock()
        self.writes_since_cleanup = 0

    @staticmethod
    def _make_key(text: str, source: str, target: str) -> str:
        value = f"{source}\0{target}\0{text}"
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    async def open(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = await aiosqlite.connect(
            self.database_path,
            timeout=10,
        )
        await self.connection.execute("PRAGMA journal_mode=WAL")
        await self.connection.execute("PRAGMA synchronous=NORMAL")
        await self.connection.execute("PRAGMA busy_timeout=10000")
        await self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS translations (
                cache_key TEXT PRIMARY KEY,
                translated_text TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )
        await self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_translations_created_at "
            "ON translations(created_at)"
        )
        await self.connection.commit()
        log.info("SQLite translation cache opened: %s", self.database_path)

    async def get(self, text: str, source: str, target: str):
        if self.connection is None:
            return None

        key = self._make_key(text, source, target)
        cutoff = int(time.time()) - self.ttl_seconds

        async with self.lock:
            async with self.connection.execute(
                "SELECT translated_text, created_at FROM translations "
                "WHERE cache_key = ?",
                (key,),
            ) as cursor:
                row = await cursor.fetchone()

            if row is None:
                return None

            translated_text, created_at = row
            if created_at < cutoff:
                await self.connection.execute(
                    "DELETE FROM translations WHERE cache_key = ?",
                    (key,),
                )
                await self.connection.commit()
                return None

            return translated_text

    async def set(self, text: str, source: str, target: str, translated_text: str):
        if self.connection is None or not translated_text:
            return

        key = self._make_key(text, source, target)
        now = int(time.time())

        async with self.lock:
            await self.connection.execute(
                """
                INSERT INTO translations (cache_key, translated_text, created_at)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    translated_text = excluded.translated_text,
                    created_at = excluded.created_at
                """,
                (key, translated_text, now),
            )
            self.writes_since_cleanup += 1

            if self.writes_since_cleanup >= 100:
                cutoff = now - self.ttl_seconds
                await self.connection.execute(
                    "DELETE FROM translations WHERE created_at < ?",
                    (cutoff,),
                )
                await self.connection.execute(
                    """
                    DELETE FROM translations
                    WHERE cache_key IN (
                        SELECT cache_key FROM translations
                        ORDER BY created_at DESC
                        LIMIT -1 OFFSET ?
                    )
                    """,
                    (self.max_entries,),
                )
                self.writes_since_cleanup = 0

            await self.connection.commit()

    async def close(self):
        if self.connection is not None:
            await self.connection.close()
            self.connection = None
            log.info("SQLite translation cache closed")
