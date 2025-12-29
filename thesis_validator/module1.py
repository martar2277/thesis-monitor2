"""Module 1: Source Independence Analysis - Main Entry Point."""

import logging
from itertools import combinations
from typing import Optional

from thesis_validator.analyzers.chain_tracer import trace_citation_chain
from thesis_validator.analyzers.document_classifier import classify_document
from thesis_validator.analyzers.independence_scorer import score_independence
from thesis_validator.config.settings import get_settings
from thesis_validator.core.exceptions import AnalysisError
from thesis_validator.core.models import Document, IndependenceReport
from thesis_validator.extractors.document_fetcher import fetch_document

logger = logging.getLogger(__name__)


def analyze_document_independence(
    documents: list[Document],
    thesis: Optional[str] = None,
    max_chain_depth: Optional[int] = None,
    sources_per_level: Optional[int] = None,
) -> IndependenceReport:
    """Analyze independence of information sources across documents (Mode A).

    This is the main entry point for Module 1 Mode A analysis.

    Args:
        documents: List of Document objects to analyze (must have URLs)
        thesis: Optional investment thesis statement for context
        max_chain_depth: Maximum citation chain depth (0-2, uses settings if not provided)
        sources_per_level: Max sources per level (uses settings if not provided)

    Returns:
        IndependenceReport with complete analysis

    Raises:
        AnalysisError: If analysis fails
        ValueError: If documents list is invalid

    Example:
        >>> from thesis_validator.module1 import analyze_document_independence
        >>> from thesis_validator.core.models import Document
        >>>
        >>> documents = [
        ...     Document(url="https://example.com/article1"),
        ...     Document(url="https://example.com/article2"),
        ... ]
        >>>
        >>> report = analyze_document_independence(
        ...     documents=documents,
        ...     thesis="European defense spending is increasing"
        ... )
        >>>
        >>> print(report.summary())
    """
    settings = get_settings()

    # Validate inputs
    if not documents or len(documents) < 2:
        raise ValueError("Must provide at least 2 documents to analyze")

    # Use settings defaults if not provided
    if max_chain_depth is None:
        max_chain_depth = settings.max_chain_depth
    if sources_per_level is None:
        sources_per_level = settings.sources_per_level

    logger.info(f"Starting independence analysis for {len(documents)} documents")
    logger.info(f"Thesis: {thesis or 'Not specified'}")
    logger.info(f"Max chain depth: {max_chain_depth}")

    try:
        # Step 1: Fetch and classify documents
        logger.info("Step 1: Fetching and classifying documents...")
        for i, doc in enumerate(documents, 1):
            logger.info(f"Processing document {i}/{len(documents)}: {doc.identifier}")

            # Fetch content if not provided
            if not doc.content and doc.url:
                content, title = fetch_document(doc.url)
                doc.content = content
                doc.title = title
                logger.debug(f"Fetched {len(content)} characters")

            # Classify document type
            if doc.content:
                doc.document_type = classify_document(
                    content=doc.content,
                    title=doc.title,
                    url=doc.url,
                )
                logger.debug(f"Classified as: {doc.document_type.value}")

        # Step 2: Trace citation chains
        logger.info("Step 2: Tracing citation chains...")
        for i, doc in enumerate(documents, 1):
            logger.info(f"Tracing citations for document {i}/{len(documents)}")

            chain = trace_citation_chain(doc, max_depth=max_chain_depth)
            doc.citation_chain = chain

            logger.debug(
                f"Found {len(chain.immediate_sources)} immediate, "
                f"{len(chain.level_1_sources)} level-1, "
                f"{len(chain.level_2_sources)} level-2 sources"
            )

        # Step 3: Calculate pairwise independence scores
        logger.info("Step 3: Calculating pairwise independence scores...")
        independence_scores = []

        # Generate all pairs
        pairs = list(combinations(documents, 2))
        logger.info(f"Analyzing {len(pairs)} document pairs")

        for i, (doc_a, doc_b) in enumerate(pairs, 1):
            logger.info(f"Scoring pair {i}/{len(pairs)}")

            score = score_independence(doc_a, doc_b)
            independence_scores.append(score)

            logger.debug(
                f"  {score.doc_a[:30]}... vs {score.doc_b[:30]}... "
                f"= {score.independence.value.upper()} ({score.score:.2f})"
            )

        # Step 4: Generate report
        logger.info("Step 4: Generating report...")
        report = IndependenceReport(
            thesis=thesis,
            documents=documents,
            independence_scores=independence_scores,
            max_chain_depth=max_chain_depth,
            metadata={
                "sources_per_level": sources_per_level,
                "total_documents": len(documents),
                "total_pairs": len(pairs),
            },
        )

        logger.info("Analysis complete!")
        logger.info(f"Average independence score: {report.average_independence_score:.2f}")
        logger.info(f"High independence ratio: {report.high_independence_ratio:.1%}")

        return report

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise AnalysisError(f"Independence analysis failed: {e}") from e


# Main execution
if __name__ == "__main__":
    import sys

    # Simple CLI for testing
    if len(sys.argv) < 3:
        print("Usage: python -m thesis_validator.module1 <url1> <url2> [url3...]")
        print("\nExample:")
        print('  python -m thesis_validator.module1 \\')
        print('    "https://example.com/article1" \\')
        print('    "https://example.com/article2"')
        sys.exit(1)

    # Get URLs from command line
    urls = sys.argv[1:]

    print(f"\n{'='*60}")
    print("Investment Thesis Validator - Module 1")
    print("Source Independence Analysis")
    print(f"{'='*60}\n")

    # Create documents from URLs
    docs = [Document(url=url) for url in urls]  # type: ignore[arg-type]

    # Run analysis
    print(f"Analyzing {len(docs)} documents...\n")

    try:
        report = analyze_document_independence(documents=docs)

        # Print summary
        print(report.summary())

        # Save to file
        output_file = "independence_report.json"
        report.to_json(output_file)
        print(f"\n\nFull report saved to: {output_file}")

    except Exception as e:
        print(f"\nError: {e}")
        logger.exception("Analysis failed")
        sys.exit(1)
