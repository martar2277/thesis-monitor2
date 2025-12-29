#!/usr/bin/env python3
"""Example: Mode A - Manual URL Analysis

This example demonstrates Mode A functionality where you provide
specific URLs to analyze for source independence.
"""

from thesis_validator.core.models import Document
from thesis_validator.module1 import analyze_document_independence


def main() -> None:
    """Run Mode A example analysis."""

    print("\n" + "=" * 70)
    print("Investment Thesis Validator - Module 1 (Mode A)")
    print("Example: Analyzing European Defense Industry Articles")
    print("=" * 70 + "\n")

    # Investment thesis
    thesis = "European defense spending is increasing due to geopolitical tensions"

    # Documents to analyze (example URLs - replace with real ones)
    documents = [
        Document(
            url="https://www.reuters.com/business/aerospace-defense/european-defense-stocks-2024-01-15/",
            # Content can be pre-loaded if you have it, otherwise will be fetched
        ),
        Document(
            url="https://www.ft.com/content/european-defence-spending-2024",
        ),
        Document(
            url="https://eda.europa.eu/publications/european-defence-data-2024",
        ),
    ]

    print(f"Thesis: {thesis}\n")
    print(f"Analyzing {len(documents)} documents:")
    for i, doc in enumerate(documents, 1):
        print(f"  {i}. {doc.url}")
    print()

    # Run analysis
    print("Starting analysis...\n")
    print("This will:")
    print("  1. Fetch documents from URLs")
    print("  2. Classify document types")
    print("  3. Extract citations (links + LLM analysis)")
    print("  4. Trace citation chains (2 levels deep)")
    print("  5. Calculate pairwise independence scores")
    print()

    try:
        report = analyze_document_independence(
            documents=documents,
            thesis=thesis,
            max_chain_depth=2,  # Trace 2 levels deep
        )

        # Display results
        print("\n" + "=" * 70)
        print("ANALYSIS RESULTS")
        print("=" * 70 + "\n")

        print(report.summary())

        # Save detailed report
        output_file = "independence_report.json"
        report.to_json(output_file)
        print(f"\n\nDetailed report saved to: {output_file}")

        # Additional insights
        print("\n" + "-" * 70)
        print("KEY INSIGHTS")
        print("-" * 70)

        print(f"\nTotal unique sources found: {report.num_unique_sources}")
        print(f"Average independence score: {report.average_independence_score:.2f}")
        print(f"Pairs with HIGH independence: {report.high_independence_ratio:.1%}")

        # Check for echo chambers
        low_independence_count = sum(
            1 for score in report.independence_scores
            if score.independence.value == "low"
        )

        if low_independence_count > 0:
            print(f"\n⚠️  Warning: {low_independence_count} pairs show LOW independence")
            print("    This may indicate an echo chamber or derivative content.")
        else:
            print("\n✓ No echo chambers detected - sources appear independent")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import logging
        logging.exception("Analysis failed")
        return

    print("\n" + "=" * 70)
    print("Analysis complete!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
