"""Programmatic link extraction from HTML content."""

import logging
import re
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from pydantic import HttpUrl

from thesis_validator.core.exceptions import ExtractionError
from thesis_validator.core.models import DocumentType, Source
from thesis_validator.utils.normalization import extract_domain, normalize_source_name, normalize_url

logger = logging.getLogger(__name__)


class LinkExtractor:
    """Extract links and citations from HTML content."""

    def __init__(self) -> None:
        """Initialize link extractor."""
        # Domains that are likely to be sources (not navigation/social)
        self.source_domains = {
            "reuters.com",
            "bloomberg.com",
            "ft.com",
            "wsj.com",
            "nytimes.com",
            "economist.com",
            "brookings.edu",
            "csis.org",
            "rand.org",
            "sipri.org",
            "iiss.org",
            "europa.eu",
            "eda.europa.eu",
            "nato.int",
            "defense.gov",
            "gov.uk",
            "europa.eu",
        }

        # Patterns to exclude (navigation, social, ads)
        self.exclude_patterns = [
            r"facebook\.com",
            r"twitter\.com",
            r"linkedin\.com",
            r"instagram\.com",
            r"youtube\.com",
            r"/tag/",
            r"/category/",
            r"/author/",
            r"/about",
            r"/contact",
            r"/privacy",
            r"/terms",
            r"mailto:",
            r"javascript:",
        ]

    def extract_links(self, content: str, base_url: HttpUrl | str) -> list[Source]:
        """Extract linked sources from HTML content.

        Args:
            content: HTML content
            base_url: Base URL for resolving relative links

        Returns:
            List of Source objects

        Raises:
            ExtractionError: If extraction fails
        """
        try:
            soup = BeautifulSoup(content, "lxml")
            sources: list[Source] = []
            seen_urls: set[str] = set()

            # Find all links
            for link in soup.find_all("a", href=True):
                href = link.get("href")
                if not href or not isinstance(href, str):
                    continue

                # Skip excluded patterns
                if any(re.search(pattern, href, re.I) for pattern in self.exclude_patterns):
                    continue

                # Resolve relative URLs
                try:
                    full_url = urljoin(str(base_url), href)
                    normalized = normalize_url(full_url)
                except Exception:
                    continue

                # Skip if already seen
                if normalized in seen_urls:
                    continue

                # Get link text for context
                link_text = link.get_text(strip=True)
                if not link_text or len(link_text) < 3:
                    # Try to get surrounding context
                    parent = link.parent
                    if parent:
                        link_text = parent.get_text(strip=True)[:100]

                # Determine if this looks like a source
                domain = extract_domain(full_url)
                is_likely_source = (
                    domain in self.source_domains
                    or self._looks_like_source_link(link_text)
                )

                if is_likely_source:
                    # Try to determine source name
                    source_name = self._extract_source_name(link_text, domain)

                    # Create source
                    source = Source(
                        name=normalize_source_name(source_name),
                        url=HttpUrl(normalized),  # type: ignore[arg-type]
                        raw_citation=link_text,
                        document_type=self._guess_document_type(domain),
                    )

                    sources.append(source)
                    seen_urls.add(normalized)

            logger.info(f"Extracted {len(sources)} linked sources")
            return sources

        except Exception as e:
            logger.error(f"Link extraction failed: {e}")
            raise ExtractionError(f"Link extraction failed: {e}") from e

    def _looks_like_source_link(self, text: str) -> bool:
        """Check if link text suggests it's a source citation.

        Args:
            text: Link text

        Returns:
            True if likely a source
        """
        # Keywords that suggest citations
        citation_keywords = [
            "according to",
            "reported by",
            "source:",
            "via",
            "from",
            "study by",
            "research by",
            "data from",
            "published by",
            "analysis by",
        ]

        text_lower = text.lower()
        return any(keyword in text_lower for keyword in citation_keywords)

    def _extract_source_name(self, text: str, domain: str) -> str:
        """Extract source name from link text or domain.

        Args:
            text: Link text
            domain: URL domain

        Returns:
            Source name
        """
        # If text is short and looks like a name, use it
        if len(text) < 100 and len(text) > 3:
            # Remove common prefixes
            cleaned = re.sub(r"^(according to|via|from|source:)\s+", "", text, flags=re.I)
            if cleaned != text and len(cleaned) > 3:
                return cleaned

        # Otherwise use domain
        return domain.replace("www.", "").split(".")[0]

    def _guess_document_type(self, domain: str) -> DocumentType:
        """Guess document type from domain.

        Args:
            domain: URL domain

        Returns:
            DocumentType
        """
        domain_lower = domain.lower()

        # Government/official
        if any(
            tld in domain_lower
            for tld in [".gov", ".mil", "europa.eu", "eda.europa.eu", "nato.int"]
        ):
            return DocumentType.PRIMARY_DATA

        # Think tanks/research
        if any(
            org in domain_lower
            for org in ["brookings", "csis", "rand", "sipri", "iiss", ".edu"]
        ):
            return DocumentType.SECONDARY_ANALYSIS

        # News
        if any(
            news in domain_lower
            for news in ["reuters", "bloomberg", "ft.com", "wsj", "nytimes", "economist"]
        ):
            return DocumentType.NEWS_REPORTING

        return DocumentType.UNKNOWN


def extract_links_from_document(content: str, base_url: HttpUrl | str) -> list[Source]:
    """Convenience function to extract links.

    Args:
        content: HTML content
        base_url: Base URL

    Returns:
        List of Source objects
    """
    extractor = LinkExtractor()
    return extractor.extract_links(content, base_url)
