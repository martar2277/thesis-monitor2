"""Citation chain tracing logic."""

import logging
from typing import Optional

from pydantic import HttpUrl

from thesis_validator.config.settings import get_settings
from thesis_validator.core.exceptions import AnalysisError, DocumentFetchError
from thesis_validator.core.models import CitationChain, Document, Source
from thesis_validator.extractors.citation_extractor import extract_citations_from_document
from thesis_validator.extractors.document_fetcher import fetch_document
from thesis_validator.extractors.link_extractor import extract_links_from_document

logger = logging.getLogger(__name__)


class ChainTracer:
    """Trace citation chains through multiple levels."""

    def __init__(self, max_depth: int = 2, sources_per_level: int = 5) -> None:
        """Initialize chain tracer.

        Args:
            max_depth: Maximum depth to trace (0-2)
            sources_per_level: Max sources to follow per level
        """
        self.max_depth = min(max_depth, 2)  # Enforce maximum of 2
        self.sources_per_level = sources_per_level

    def trace(self, document: Document) -> CitationChain:
        """Trace citation chain for a document.

        Args:
            document: Document to analyze

        Returns:
            CitationChain object

        Raises:
            AnalysisError: If tracing fails
        """
        if not document.url:
            raise AnalysisError("Document must have URL for citation tracing")

        logger.info(f"Tracing citation chain for {document.url}")

        try:
            # Initialize citation chain
            chain = CitationChain(
                document_url=document.url,
                depth=self.max_depth,
            )

            # Fetch document if needed
            if not document.content:
                content, title = fetch_document(document.url)
                document.content = content
                document.title = title

            # Level 0: Extract immediate sources from the document
            logger.info("Extracting level 0 sources (immediate)")
            immediate_sources = self._extract_sources(document.content, document.url)
            chain.immediate_sources = immediate_sources[:self.sources_per_level]

            logger.info(f"Found {len(chain.immediate_sources)} immediate sources")

            # Level 1: Extract sources from immediate sources (if depth >= 1)
            if self.max_depth >= 1 and chain.immediate_sources:
                logger.info("Extracting level 1 sources")
                level_1_sources: list[Source] = []

                for source in chain.immediate_sources[:self.sources_per_level]:
                    if source.url:
                        sources = self._trace_source(source.url, level=1)
                        level_1_sources.extend(sources)

                # Deduplicate
                chain.level_1_sources = self._deduplicate_sources(level_1_sources)[
                    :self.sources_per_level
                ]
                logger.info(f"Found {len(chain.level_1_sources)} level 1 sources")

            # Level 2: Extract sources from level 1 sources (if depth >= 2)
            if self.max_depth >= 2 and chain.level_1_sources:
                logger.info("Extracting level 2 sources")
                level_2_sources: list[Source] = []

                for source in chain.level_1_sources[:self.sources_per_level]:
                    if source.url:
                        sources = self._trace_source(source.url, level=2)
                        level_2_sources.extend(sources)

                # Deduplicate
                chain.level_2_sources = self._deduplicate_sources(level_2_sources)[
                    :self.sources_per_level
                ]
                logger.info(f"Found {len(chain.level_2_sources)} level 2 sources")

            return chain

        except Exception as e:
            logger.error(f"Citation chain tracing failed: {e}")
            raise AnalysisError(f"Citation chain tracing failed: {e}") from e

    def _extract_sources(self, content: str, base_url: HttpUrl) -> list[Source]:
        """Extract sources from content using hybrid approach.

        Args:
            content: Document content
            base_url: Base URL for resolving links

        Returns:
            List of sources
        """
        sources: list[Source] = []

        # Method 1: Programmatic link extraction
        try:
            link_sources = extract_links_from_document(content, base_url)
            sources.extend(link_sources)
            logger.debug(f"Extracted {len(link_sources)} sources via link extraction")
        except Exception as e:
            logger.warning(f"Link extraction failed: {e}")

        # Method 2: LLM-based citation extraction
        try:
            citation_sources = extract_citations_from_document(content)
            sources.extend(citation_sources)
            logger.debug(f"Extracted {len(citation_sources)} sources via LLM")
        except Exception as e:
            logger.warning(f"LLM citation extraction failed: {e}")

        # Deduplicate
        return self._deduplicate_sources(sources)

    def _trace_source(self, url: HttpUrl, level: int) -> list[Source]:
        """Trace sources from a URL.

        Args:
            url: Source URL to trace
            level: Current depth level (for logging)

        Returns:
            List of sources found
        """
        try:
            logger.debug(f"Tracing level {level} source: {url}")

            # Fetch document
            content, _ = fetch_document(url)

            # Extract sources (but limit to avoid exponential explosion)
            sources = self._extract_sources(content, url)

            # Return limited number
            return sources[:3]  # Only top 3 per source to limit branching

        except DocumentFetchError as e:
            logger.warning(f"Failed to fetch source {url}: {e}")
            return []
        except Exception as e:
            logger.warning(f"Error tracing source {url}: {e}")
            return []

    def _deduplicate_sources(self, sources: list[Source]) -> list[Source]:
        """Remove duplicate sources.

        Args:
            sources: List of sources

        Returns:
            Deduplicated list
        """
        seen: set[str] = set()
        unique: list[Source] = []

        for source in sources:
            # Use normalized name + URL as key
            key = f"{source.name}:{source.url}" if source.url else source.name

            if key not in seen:
                seen.add(key)
                unique.append(source)

        return unique


def trace_citation_chain(document: Document, max_depth: Optional[int] = None) -> CitationChain:
    """Convenience function to trace citation chain.

    Args:
        document: Document to analyze
        max_depth: Maximum depth (uses settings if not provided)

    Returns:
        CitationChain object
    """
    if max_depth is None:
        max_depth = get_settings().max_chain_depth

    tracer = ChainTracer(max_depth=max_depth)
    return tracer.trace(document)
