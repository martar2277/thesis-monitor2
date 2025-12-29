"""LLM-based citation extraction from documents."""

import json
import logging
from typing import Any

from pydantic import HttpUrl, ValidationError

from thesis_validator.config.prompts import CITATION_EXTRACTION_PROMPT
from thesis_validator.core.exceptions import ExtractionError
from thesis_validator.core.models import DocumentType, Source
from thesis_validator.utils.llm_client import get_llm_client
from thesis_validator.utils.normalization import normalize_source_name

logger = logging.getLogger(__name__)


class CitationExtractor:
    """Extract citations using LLM analysis."""

    def __init__(self) -> None:
        """Initialize citation extractor."""
        self.llm = get_llm_client()

    def extract_citations(self, content: str, max_length: int = 8000) -> list[Source]:
        """Extract citations from document content using LLM.

        Args:
            content: Document text content
            max_length: Maximum content length to send to LLM

        Returns:
            List of Source objects

        Raises:
            ExtractionError: If extraction fails
        """
        try:
            # Truncate content if too long
            if len(content) > max_length:
                logger.warning(f"Truncating content from {len(content)} to {max_length} chars")
                content = content[:max_length] + "\n\n[Content truncated...]"

            # Build prompt
            prompt = CITATION_EXTRACTION_PROMPT.format(content=content)

            logger.info("Extracting citations using LLM...")

            # Call LLM
            response = self.llm.generate_json(prompt)

            # Parse response
            if not isinstance(response, list):
                logger.warning(f"Expected list, got {type(response)}. Wrapping in list.")
                response = [response] if response else []

            sources: list[Source] = []

            for item in response:
                try:
                    # Validate and create Source
                    source = self._parse_source(item)
                    if source:
                        sources.append(source)
                except Exception as e:
                    logger.warning(f"Failed to parse source {item}: {e}")
                    continue

            logger.info(f"Extracted {len(sources)} citations via LLM")
            return sources

        except Exception as e:
            logger.error(f"Citation extraction failed: {e}")
            raise ExtractionError(f"Citation extraction failed: {e}") from e

    def _parse_source(self, data: dict[str, Any]) -> Source | None:
        """Parse source from LLM response data.

        Args:
            data: Source data dict

        Returns:
            Source object or None if invalid
        """
        try:
            # Extract fields
            name = data.get("name", "").strip()
            raw_citation = data.get("raw_citation", "").strip()
            url_str = data.get("url")
            doc_type_str = data.get("document_type", "unknown")

            if not name or not raw_citation:
                return None

            # Normalize name
            name = normalize_source_name(name)

            # Parse URL if provided
            url: HttpUrl | None = None
            if url_str and url_str != "null" and isinstance(url_str, str):
                try:
                    url = HttpUrl(url_str)  # type: ignore[arg-type]
                except ValidationError:
                    logger.debug(f"Invalid URL for source {name}: {url_str}")
                    url = None

            # Parse document type
            try:
                doc_type = DocumentType(doc_type_str)
            except ValueError:
                doc_type = DocumentType.UNKNOWN

            return Source(
                name=name,
                url=url,
                raw_citation=raw_citation,
                document_type=doc_type,
            )

        except Exception as e:
            logger.warning(f"Failed to parse source: {e}")
            return None


def extract_citations_from_document(content: str) -> list[Source]:
    """Convenience function to extract citations.

    Args:
        content: Document text content

    Returns:
        List of Source objects
    """
    extractor = CitationExtractor()
    return extractor.extract_citations(content)
