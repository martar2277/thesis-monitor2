"""Tests for core data models."""

import pytest
from pydantic import ValidationError

from thesis_validator.core.models import (
    Document,
    DocumentType,
    IndependenceLevel,
    PairwiseIndependenceScore,
    Source,
)


class TestSource:
    """Tests for Source model."""

    def test_source_creation(self) -> None:
        """Test creating a basic source."""
        source = Source(
            name="Reuters",
            url="https://reuters.com/article",
            raw_citation="According to Reuters",
            document_type=DocumentType.NEWS_REPORTING,
        )

        assert source.name == "Reuters"
        assert str(source.url) == "https://reuters.com/article"
        assert source.document_type == DocumentType.NEWS_REPORTING

    def test_source_name_normalization(self) -> None:
        """Test that source names are normalized."""
        source = Source(
            name="  Reuters  ",
            raw_citation="test",
        )

        assert source.name == "Reuters"  # Stripped

    def test_source_hashable(self) -> None:
        """Test that sources can be used in sets."""
        source1 = Source(name="Reuters", raw_citation="test")
        source2 = Source(name="Reuters", raw_citation="test")

        sources = {source1, source2}
        assert len(sources) == 1  # Should deduplicate


class TestDocument:
    """Tests for Document model."""

    def test_document_with_url(self) -> None:
        """Test creating document with URL."""
        doc = Document(url="https://example.com/article")

        assert str(doc.url) == "https://example.com/article"
        assert doc.identifier == "https://example.com/article"

    def test_document_with_content(self) -> None:
        """Test creating document with content."""
        doc = Document(content="Article text here", title="My Article")

        assert doc.content == "Article text here"
        assert doc.identifier == "My Article"

    def test_document_requires_url_or_content(self) -> None:
        """Test that document needs either URL or content."""
        with pytest.raises(ValidationError):
            Document()  # type: ignore[call-arg]

    def test_document_hashable(self) -> None:
        """Test that documents can be used in sets."""
        doc1 = Document(url="https://example.com")
        doc2 = Document(url="https://example.com")

        docs = {doc1, doc2}
        assert len(docs) == 1


class TestPairwiseIndependenceScore:
    """Tests for PairwiseIndependenceScore model."""

    def test_high_independence_score(self) -> None:
        """Test HIGH independence score."""
        score = PairwiseIndependenceScore(
            doc_a="doc1",
            doc_b="doc2",
            independence=IndependenceLevel.HIGH,
            score=0.85,
            reasoning="No shared sources",
        )

        assert score.independence == IndependenceLevel.HIGH
        assert score.score == 0.85

    def test_score_level_validation(self) -> None:
        """Test that score and level must align."""
        # HIGH independence with low score should fail
        with pytest.raises(ValidationError):
            PairwiseIndependenceScore(
                doc_a="doc1",
                doc_b="doc2",
                independence=IndependenceLevel.HIGH,
                score=0.2,  # Too low for HIGH
                reasoning="test",
            )

        # LOW independence with high score should fail
        with pytest.raises(ValidationError):
            PairwiseIndependenceScore(
                doc_a="doc1",
                doc_b="doc2",
                independence=IndependenceLevel.LOW,
                score=0.8,  # Too high for LOW
                reasoning="test",
            )

    def test_valid_medium_score(self) -> None:
        """Test MEDIUM independence with valid score."""
        score = PairwiseIndependenceScore(
            doc_a="doc1",
            doc_b="doc2",
            independence=IndependenceLevel.MEDIUM,
            score=0.5,
            reasoning="Shared root sources",
        )

        assert score.independence == IndependenceLevel.MEDIUM
        assert 0.3 <= score.score < 0.7
