"""Core data models for the thesis validator."""

import json
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class DocumentType(str, Enum):
    """Classification of document types based on their role in information flow."""

    PRIMARY_DATA = "primary_data"  # Original research, official statistics
    SECONDARY_ANALYSIS = "secondary_analysis"  # Think tanks, academic papers
    NEWS_REPORTING = "news_reporting"  # Original news reporting
    NEWS_AGGREGATION = "news_aggregation"  # Republished/aggregated content
    UNKNOWN = "unknown"


class IndependenceLevel(str, Enum):
    """Classification of source independence between documents."""

    HIGH = "high"  # No shared sources, different citation chains
    MEDIUM = "medium"  # Shared root sources but different paths
    LOW = "low"  # Direct citation or echo chamber


class Source(BaseModel):
    """Represents a cited source extracted from a document."""

    name: str = Field(..., description="Normalized name of the source")
    url: Optional[HttpUrl] = Field(None, description="URL if available")
    raw_citation: str = Field(..., description="Original citation text")
    document_type: DocumentType = Field(
        default=DocumentType.UNKNOWN, description="Type of source document"
    )

    @field_validator("name")
    @classmethod
    def normalize_name(cls, v: str) -> str:
        """Ensure source names are normalized."""
        return v.strip()

    def __hash__(self) -> int:
        """Make Source hashable for use in sets."""
        return hash((self.name, str(self.url) if self.url else None))

    def __eq__(self, other: object) -> bool:
        """Compare sources by name and URL."""
        if not isinstance(other, Source):
            return NotImplemented
        return self.name == other.name and self.url == other.url


class CitationChain(BaseModel):
    """Represents the citation chain traced from a document."""

    document_url: HttpUrl = Field(..., description="URL of the analyzed document")
    depth: int = Field(..., ge=0, le=2, description="Depth of tracing (0-2)")
    immediate_sources: list[Source] = Field(
        default_factory=list, description="Level 0: Direct sources cited by document"
    )
    level_1_sources: list[Source] = Field(
        default_factory=list, description="Level 1: Sources of immediate sources"
    )
    level_2_sources: list[Source] = Field(
        default_factory=list, description="Level 2: Root sources (2 steps back)"
    )
    traced_at: datetime = Field(default_factory=datetime.utcnow, description="When tracing occurred")

    @property
    def all_sources(self) -> set[Source]:
        """Get all unique sources across all levels."""
        return set(self.immediate_sources + self.level_1_sources + self.level_2_sources)

    @property
    def root_sources(self) -> set[Source]:
        """Get the deepest level sources (roots of the tree)."""
        if self.level_2_sources:
            return set(self.level_2_sources)
        elif self.level_1_sources:
            return set(self.level_1_sources)
        else:
            return set(self.immediate_sources)


class Document(BaseModel):
    """Represents a document to analyze."""

    url: Optional[HttpUrl] = Field(None, description="URL of the document")
    content: Optional[str] = Field(None, description="Pre-fetched content")
    title: Optional[str] = Field(None, description="Document title")
    published_date: Optional[str] = Field(None, description="Publication date")
    document_type: DocumentType = Field(
        default=DocumentType.UNKNOWN, description="Classified document type"
    )
    citation_chain: Optional[CitationChain] = Field(
        None, description="Traced citation chain"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @model_validator(mode="after")
    def check_url_or_content(self) -> "Document":
        """Ensure document has either URL or content."""
        if not self.url and not self.content:
            raise ValueError("Document must have either url or content")
        return self

    @property
    def identifier(self) -> str:
        """Get a unique identifier for this document."""
        if self.url:
            return str(self.url)
        elif self.title:
            return self.title
        else:
            return f"doc_{hash(self.content[:100] if self.content else 'unknown')}"

    def __hash__(self) -> int:
        """Make Document hashable."""
        return hash(self.identifier)

    def __eq__(self, other: object) -> bool:
        """Compare documents by identifier."""
        if not isinstance(other, Document):
            return NotImplemented
        return self.identifier == other.identifier


class PairwiseIndependenceScore(BaseModel):
    """Independence score between two documents."""

    doc_a: str = Field(..., description="Identifier of first document")
    doc_b: str = Field(..., description="Identifier of second document")
    independence: IndependenceLevel = Field(..., description="Independence classification")
    score: float = Field(..., ge=0.0, le=1.0, description="Numerical score (0=dependent, 1=independent)")
    reasoning: str = Field(..., description="Explanation of the score")
    shared_sources: list[str] = Field(
        default_factory=list, description="Names of shared sources"
    )
    direct_citation: bool = Field(
        default=False, description="Whether one document directly cites the other"
    )

    @field_validator("score")
    @classmethod
    def validate_score_matches_level(cls, v: float, info: Any) -> float:
        """Ensure score aligns with independence level."""
        # Note: validator runs before all fields are set, so we check in model_validator
        return v

    @model_validator(mode="after")
    def check_score_level_alignment(self) -> "PairwiseIndependenceScore":
        """Ensure score and level are consistent."""
        if self.independence == IndependenceLevel.HIGH and self.score < 0.7:
            raise ValueError("HIGH independence must have score >= 0.7")
        elif self.independence == IndependenceLevel.MEDIUM and not (0.3 <= self.score < 0.7):
            raise ValueError("MEDIUM independence must have score between 0.3 and 0.7")
        elif self.independence == IndependenceLevel.LOW and self.score >= 0.3:
            raise ValueError("LOW independence must have score < 0.3")
        return self


class IndependenceReport(BaseModel):
    """Complete independence analysis report."""

    thesis: Optional[str] = Field(None, description="The investment thesis being analyzed")
    documents: list[Document] = Field(..., description="Documents that were analyzed")
    independence_scores: list[PairwiseIndependenceScore] = Field(
        ..., description="Pairwise independence scores"
    )
    analysis_timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="When analysis was performed"
    )
    max_chain_depth: int = Field(..., ge=0, le=2, description="Depth used for citation tracing")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional analysis metadata"
    )

    @property
    def num_documents(self) -> int:
        """Number of documents analyzed."""
        return len(self.documents)

    @property
    def num_unique_sources(self) -> int:
        """Total number of unique sources across all documents."""
        all_sources: set[Source] = set()
        for doc in self.documents:
            if doc.citation_chain:
                all_sources.update(doc.citation_chain.all_sources)
        return len(all_sources)

    @property
    def average_independence_score(self) -> float:
        """Average independence score across all pairs."""
        if not self.independence_scores:
            return 0.0
        return sum(score.score for score in self.independence_scores) / len(
            self.independence_scores
        )

    @property
    def high_independence_ratio(self) -> float:
        """Ratio of document pairs with HIGH independence."""
        if not self.independence_scores:
            return 0.0
        high_count = sum(
            1 for score in self.independence_scores if score.independence == IndependenceLevel.HIGH
        )
        return high_count / len(self.independence_scores)

    def to_json(self, filepath: str, indent: int = 2) -> None:
        """Export report to JSON file.

        Args:
            filepath: Path to save JSON file
            indent: JSON indentation level
        """
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.model_dump(mode="json"), f, indent=indent, default=str)

    def to_dict(self) -> dict[str, Any]:
        """Convert report to dictionary."""
        return self.model_dump(mode="json")

    def summary(self) -> str:
        """Generate a human-readable summary.

        Returns:
            Summary text
        """
        lines = [
            f"Independence Analysis Report",
            f"=" * 50,
            f"Thesis: {self.thesis or 'Not specified'}",
            f"Documents analyzed: {self.num_documents}",
            f"Unique sources found: {self.num_unique_sources}",
            f"Average independence: {self.average_independence_score:.2f}",
            f"High independence ratio: {self.high_independence_ratio:.1%}",
            f"",
            f"Pairwise Scores:",
            f"-" * 50,
        ]

        for score in self.independence_scores:
            lines.append(
                f"{score.doc_a[:40]}... vs {score.doc_b[:40]}..."
            )
            lines.append(
                f"  Independence: {score.independence.value.upper()} ({score.score:.2f})"
            )
            lines.append(f"  Reason: {score.reasoning[:100]}...")
            if score.shared_sources:
                lines.append(f"  Shared sources: {', '.join(score.shared_sources[:3])}")
            lines.append("")

        return "\n".join(lines)
