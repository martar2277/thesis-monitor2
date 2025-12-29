"""Caching utilities for document fetching and analysis."""

import hashlib
import json
import logging
import sqlite3
import time
from pathlib import Path
from typing import Any, Optional

from thesis_validator.config.settings import get_settings

logger = logging.getLogger(__name__)


class Cache:
    """Simple in-memory and optional persistent cache."""

    def __init__(self, enable_persistent: bool = False, cache_dir: Optional[str] = None) -> None:
        """Initialize cache.

        Args:
            enable_persistent: Enable SQLite persistent cache
            cache_dir: Directory for cache database
        """
        self.memory_cache: dict[str, tuple[Any, float]] = {}
        self.enable_persistent = enable_persistent
        self.cache_dir = cache_dir or get_settings().cache_dir
        self.ttl = get_settings().cache_ttl

        if self.enable_persistent:
            self._init_db()

    def _init_db(self) -> None:
        """Initialize SQLite database for persistent cache."""
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
        db_path = Path(self.cache_dir) / "cache.db"

        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                timestamp REAL NOT NULL
            )
        """)
        conn.commit()
        conn.close()
        logger.debug(f"Initialized persistent cache at {db_path}")

    def _get_key(self, namespace: str, identifier: str) -> str:
        """Generate cache key.

        Args:
            namespace: Cache namespace (e.g., 'document', 'source')
            identifier: Unique identifier within namespace

        Returns:
            Cache key
        """
        key_str = f"{namespace}:{identifier}"
        return hashlib.sha256(key_str.encode()).hexdigest()

    def get(self, namespace: str, identifier: str) -> Optional[Any]:
        """Get value from cache.

        Args:
            namespace: Cache namespace
            identifier: Unique identifier

        Returns:
            Cached value or None if not found/expired
        """
        key = self._get_key(namespace, identifier)

        # Try memory cache first
        if key in self.memory_cache:
            value, timestamp = self.memory_cache[key]
            if self.ttl == 0 or (time.time() - timestamp) < self.ttl:
                logger.debug(f"Memory cache hit: {namespace}:{identifier[:50]}")
                return value
            else:
                del self.memory_cache[key]

        # Try persistent cache
        if self.enable_persistent:
            try:
                db_path = Path(self.cache_dir) / "cache.db"
                conn = sqlite3.connect(str(db_path))
                cursor = conn.cursor()
                cursor.execute("SELECT value, timestamp FROM cache WHERE key = ?", (key,))
                result = cursor.fetchone()
                conn.close()

                if result:
                    value_json, timestamp = result
                    if self.ttl == 0 or (time.time() - timestamp) < self.ttl:
                        value = json.loads(value_json)
                        # Store in memory cache too
                        self.memory_cache[key] = (value, timestamp)
                        logger.debug(f"Persistent cache hit: {namespace}:{identifier[:50]}")
                        return value
            except Exception as e:
                logger.warning(f"Persistent cache read failed: {e}")

        logger.debug(f"Cache miss: {namespace}:{identifier[:50]}")
        return None

    def set(self, namespace: str, identifier: str, value: Any) -> None:
        """Set value in cache.

        Args:
            namespace: Cache namespace
            identifier: Unique identifier
            value: Value to cache
        """
        key = self._get_key(namespace, identifier)
        timestamp = time.time()

        # Store in memory
        self.memory_cache[key] = (value, timestamp)
        logger.debug(f"Cached in memory: {namespace}:{identifier[:50]}")

        # Store in persistent cache
        if self.enable_persistent:
            try:
                db_path = Path(self.cache_dir) / "cache.db"
                conn = sqlite3.connect(str(db_path))
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR REPLACE INTO cache (key, value, timestamp) VALUES (?, ?, ?)",
                    (key, json.dumps(value), timestamp),
                )
                conn.commit()
                conn.close()
                logger.debug(f"Cached persistently: {namespace}:{identifier[:50]}")
            except Exception as e:
                logger.warning(f"Persistent cache write failed: {e}")

    def clear(self) -> None:
        """Clear all caches."""
        self.memory_cache.clear()

        if self.enable_persistent:
            try:
                db_path = Path(self.cache_dir) / "cache.db"
                if db_path.exists():
                    conn = sqlite3.connect(str(db_path))
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM cache")
                    conn.commit()
                    conn.close()
                    logger.info("Cleared persistent cache")
            except Exception as e:
                logger.warning(f"Failed to clear persistent cache: {e}")

        logger.info("Cleared memory cache")


# Global cache instance
_cache: Optional[Cache] = None


def get_cache() -> Cache:
    """Get global cache instance.

    Returns:
        Cache instance
    """
    global _cache
    if _cache is None:
        settings = get_settings()
        _cache = Cache(
            enable_persistent=settings.enable_persistent_cache,
            cache_dir=settings.cache_dir,
        )
    return _cache
