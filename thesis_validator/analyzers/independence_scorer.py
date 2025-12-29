"""Independence scoring for document pairs."""

import logging
from typing import Any

from thesis_validator.config.prompts import INDEPENDENCE_SCORING_PROMPT
from thesis_validator.core.exceptions import AnalysisError
from thesis_validator.core.models import Document, IndependenceLevel, PairwiseIndependenceScore
from thesis_validator.utils.llm_client import get_llm_client
from thesis_validator.utils.normalization import is_same_source

logger = logging.getLogger(__name__)


class IndependenceScorer:
    """Calculate independence scores between document pairs."""

    def __init__(self) -> None:
        """Initialize independence scorer."""
        self.llm = get_llm_client()

    def score_pair(self, doc_a: Document, doc_b: Document) -> PairwiseIndependenceScore:
        """Calculate independence score between two documents.

        Args:
            doc_a: First document
            doc_b: Second document

        Returns:
            PairwiseIndependenceScore

        Raises:
            AnalysisError: If scoring fails
        """
        try:
            logger.info(f"Scoring independence: {doc_a.identifier} vs {doc_b.identifier}")

            # Check if citation chains exist
            if not doc_a.citation_chain or not doc_b.citation_chain:
                raise AnalysisError("Both documents must have traced citation chains")

            # Check for direct citation
            direct_citation = self._check_direct_citation(doc_a, doc_b)

            # Find shared sources
            shared_sources = self._find_shared_sources(doc_a, doc_b)

            # Calculate base score
            if direct_citation:
                # One cites the other = LOW independence
                score = 0.1
                independence = IndependenceLevel.LOW
                reasoning = "One document directly cites the other (derivative content)"

            elif len(shared_sources) == 0:
                # No shared sources = HIGH independence
                score = 0.95
                independence = IndependenceLevel.HIGH
                reasoning = "No shared sources detected - completely independent information chains"

            else:
                # Shared sources - use LLM for nuanced analysis
                llm_result = self._score_with_llm(doc_a, doc_b)
                score = llm_result["score"]
                independence = IndependenceLevel(llm_result["independence"])
                reasoning = llm_result["reasoning"]

            return PairwiseIndependenceScore(
                doc_a=doc_a.identifier,
                doc_b=doc_b.identifier,
                independence=independence,
                score=score,
                reasoning=reasoning,
                shared_sources=[s for s in shared_sources],
                direct_citation=direct_citation,
            )

        except Exception as e:
            logger.error(f"Independence scoring failed: {e}")
            raise AnalysisError(f"Independence scoring failed: {e}") from e

    def _check_direct_citation(self, doc_a: Document, doc_b: Document) -> bool:
        """Check if one document directly cites the other.

        Args:
            doc_a: First document
            doc_b: Second document

        Returns:
            True if direct citation exists
        """
        if not doc_a.citation_chain or not doc_b.citation_chain:
            return False

        # Check if doc_a's URL appears in doc_b's immediate sources
        for source in doc_b.citation_chain.immediate_sources:
            if source.url and str(source.url) == str(doc_a.url):
                return True

        # Check if doc_b's URL appears in doc_a's immediate sources
        for source in doc_a.citation_chain.immediate_sources:
            if source.url and str(source.url) == str(doc_b.url):
                return True

        return False

    def _find_shared_sources(self, doc_a: Document, doc_b: Document) -> list[str]:
        """Find sources shared between two documents.

        Args:
            doc_a: First document
            doc_b: Second document

        Returns:
            List of shared source names
        """
        if not doc_a.citation_chain or not doc_b.citation_chain:
            return []

        # Get all sources from each document
        sources_a = doc_a.citation_chain.all_sources
        sources_b = doc_b.citation_chain.all_sources

        # Find matches
        shared: list[str] = []
        for src_a in sources_a:
            for src_b in sources_b:
                if is_same_source(src_a.name, src_b.name):
                    if src_a.name not in shared:
                        shared.append(src_a.name)

        return shared

    def _score_with_llm(self, doc_a: Document, doc_b: Document) -> dict[str, Any]:
        """Use LLM for nuanced independence scoring.

        Args:
            doc_a: First document
            doc_b: Second document

        Returns:
            Dict with score, independence, reasoning
        """
        if not doc_a.citation_chain or not doc_b.citation_chain:
            raise AnalysisError("Both documents must have citation chains")

        # Format sources for prompt
        def format_sources(sources: list[Any]) -> str:
            if not sources:
                return "None"
            return ", ".join([s.name for s in sources[:10]])

        prompt = INDEPENDENCE_SCORING_PROMPT.format(
            doc_a_title=doc_a.title or doc_a.identifier,
            doc_b_title=doc_b.title or doc_b.identifier,
            depth=doc_a.citation_chain.depth,
            doc_a_immediate=format_sources(doc_a.citation_chain.immediate_sources),
            doc_a_level1=format_sources(doc_a.citation_chain.level_1_sources),
            doc_a_level2=format_sources(doc_a.citation_chain.level_2_sources),
            doc_b_immediate=format_sources(doc_b.citation_chain.immediate_sources),
            doc_b_level1=format_sources(doc_b.citation_chain.level_1_sources),
            doc_b_level2=format_sources(doc_b.citation_chain.level_2_sources),
        )

        logger.debug("Using LLM for independence scoring")
        response = self.llm.generate_json(prompt)

        # Validate response
        if not isinstance(response, dict):
            raise AnalysisError(f"Expected dict response from LLM, got {type(response)}")

        # Ensure required fields
        required = ["independence", "score", "reasoning"]
        for field in required:
            if field not in response:
                raise AnalysisError(f"Missing field '{field}' in LLM response")

        return response


def score_independence(doc_a: Document, doc_b: Document) -> PairwiseIndependenceScore:
    """Convenience function to score document pair independence.

    Args:
        doc_a: First document
        doc_b: Second document

    Returns:
        PairwiseIndependenceScore
    """
    scorer = IndependenceScorer()
    return scorer.score_pair(doc_a, doc_b)
