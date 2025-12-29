"""Document type classification."""

import logging
from typing import Optional

from pydantic import HttpUrl

from thesis_validator.config.prompts import DOCUMENT_CLASSIFICATION_PROMPT
from thesis_validator.core.exceptions import AnalysisError
from thesis_validator.core.models import DocumentType
from thesis_validator.utils.llm_client import get_llm_client

logger = logging.getLogger(__name__)


class DocumentClassifier:
    """Classify documents by type."""

    def __init__(self) -> None:
        """Initialize document classifier."""
        self.llm = get_llm_client()

    def classify(
        self,
        content: str,
        title: Optional[str] = None,
        url: Optional[HttpUrl | str] = None,
    ) -> DocumentType:
        """Classify document type.

        Args:
            content: Document content
            title: Document title (optional)
            url: Document URL (optional)

        Returns:
            DocumentType classification

        Raises:
            AnalysisError: If classification fails
        """
        try:
            # Extract excerpt from content
            excerpt = content[:1000] if len(content) > 1000 else content

            # Build prompt
            prompt = DOCUMENT_CLASSIFICATION_PROMPT.format(
                title=title or "Unknown",
                url=url or "Unknown",
                excerpt=excerpt,
            )

            logger.info("Classifying document type using LLM...")

            # Call LLM
            response = self.llm.generate(prompt, temperature=0.0)

            # Parse response
            response_clean = response.strip().lower()

            # Map to DocumentType
            if "primary_data" in response_clean:
                doc_type = DocumentType.PRIMARY_DATA
            elif "secondary_analysis" in response_clean:
                doc_type = DocumentType.SECONDARY_ANALYSIS
            elif "news_reporting" in response_clean:
                doc_type = DocumentType.NEWS_REPORTING
            elif "news_aggregation" in response_clean:
                doc_type = DocumentType.NEWS_AGGREGATION
            else:
                doc_type = DocumentType.UNKNOWN

            logger.info(f"Classified as: {doc_type.value}")
            return doc_type

        except Exception as e:
            logger.error(f"Document classification failed: {e}")
            # Return UNKNOWN rather than failing
            return DocumentType.UNKNOWN


def classify_document(
    content: str,
    title: Optional[str] = None,
    url: Optional[HttpUrl | str] = None,
) -> DocumentType:
    """Convenience function to classify document.

    Args:
        content: Document content
        title: Document title (optional)
        url: Document URL (optional)

    Returns:
        DocumentType classification
    """
    classifier = DocumentClassifier()
    return classifier.classify(content, title, url)
