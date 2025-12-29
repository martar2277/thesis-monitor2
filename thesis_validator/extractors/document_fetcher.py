"""Document fetching with caching and error handling."""

import logging
from typing import Optional

import requests
from bs4 import BeautifulSoup
from pydantic import HttpUrl

from thesis_validator.config.settings import get_settings
from thesis_validator.core.exceptions import DocumentFetchError
from thesis_validator.utils.cache import get_cache

logger = logging.getLogger(__name__)


class DocumentFetcher:
    """Fetches documents from URLs with caching."""

    def __init__(self) -> None:
        """Initialize document fetcher."""
        settings = get_settings()
        self.timeout = settings.request_timeout
        self.max_retries = settings.max_retries
        self.user_agent = settings.user_agent
        self.cache = get_cache()

    def fetch(self, url: HttpUrl | str, use_cache: bool = True) -> tuple[str, str]:
        """Fetch document content from URL.

        Args:
            url: Document URL
            use_cache: Whether to use cached content

        Returns:
            Tuple of (content, title)

        Raises:
            DocumentFetchError: If fetch fails
        """
        url_str = str(url)
        logger.info(f"Fetching document: {url_str}")

        # Check cache
        if use_cache:
            cached = self.cache.get("document", url_str)
            if cached:
                logger.debug(f"Using cached content for {url_str}")
                return cached["content"], cached["title"]

        # Fetch from web
        try:
            headers = {"User-Agent": self.user_agent}
            response = requests.get(
                url_str,
                headers=headers,
                timeout=self.timeout,
                allow_redirects=True,
            )
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.content, "lxml")

            # Extract title
            title = ""
            if soup.title:
                title = soup.title.string or ""
            elif soup.find("h1"):
                h1 = soup.find("h1")
                title = h1.get_text() if h1 else ""  # type: ignore[union-attr]

            # Extract main content
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()

            # Get text
            content = soup.get_text(separator="\n", strip=True)

            # Basic cleanup
            lines = [line.strip() for line in content.split("\n") if line.strip()]
            content = "\n".join(lines)

            logger.info(f"Fetched {len(content)} characters from {url_str}")

            # Cache result
            if use_cache:
                self.cache.set("document", url_str, {"content": content, "title": title})

            return content, title

        except requests.RequestException as e:
            logger.error(f"Failed to fetch {url_str}: {e}")
            raise DocumentFetchError(f"Failed to fetch {url_str}: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error fetching {url_str}: {e}")
            raise DocumentFetchError(f"Unexpected error: {e}") from e

    def fetch_with_retry(self, url: HttpUrl | str) -> tuple[str, str]:
        """Fetch with retry logic.

        Args:
            url: Document URL

        Returns:
            Tuple of (content, title)

        Raises:
            DocumentFetchError: If all retries fail
        """
        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries):
            try:
                return self.fetch(url, use_cache=(attempt == 0))
            except DocumentFetchError as e:
                last_error = e
                logger.warning(f"Fetch attempt {attempt + 1}/{self.max_retries} failed: {e}")
                if attempt < self.max_retries - 1:
                    import time
                    time.sleep(2 ** attempt)  # Exponential backoff

        raise DocumentFetchError(
            f"Failed after {self.max_retries} attempts: {last_error}"
        ) from last_error


def fetch_document(url: HttpUrl | str) -> tuple[str, str]:
    """Convenience function to fetch a document.

    Args:
        url: Document URL

    Returns:
        Tuple of (content, title)

    Raises:
        DocumentFetchError: If fetch fails
    """
    fetcher = DocumentFetcher()
    return fetcher.fetch_with_retry(url)
