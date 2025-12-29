# Usage Guide - Investment Thesis Validator Module 1

## Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Set up your environment
cp .env.example .env

# Edit .env and add your Anthropic API key
nano .env  # or your favorite editor
```

In `.env`:
```bash
ANTHROPIC_API_KEY=your_actual_api_key_here
```

### 2. Run Example Analysis

```bash
# Run the example script
python example_mode_a.py
```

### 3. Use in Your Code

```python
from thesis_validator.core.models import Document
from thesis_validator.module1 import analyze_document_independence

# Create documents
documents = [
    Document(url="https://www.reuters.com/article/..."),
    Document(url="https://www.ft.com/content/..."),
    Document(url="https://www.brookings.edu/research/..."),
]

# Analyze
report = analyze_document_independence(
    documents=documents,
    thesis="Your investment thesis here",
    max_chain_depth=2,
)

# View results
print(report.summary())

# Export to JSON
report.to_json("my_analysis.json")
```

## Detailed Usage

### Creating Documents

#### From URLs (most common)

```python
from thesis_validator.core.models import Document

# Simplest form - just URLs
docs = [
    Document(url="https://example.com/article1"),
    Document(url="https://example.com/article2"),
]
```

#### With Pre-loaded Content

```python
# If you already have the content
doc = Document(
    url="https://example.com/article",
    content="<article text>",
    title="Article Title",
    published_date="2024-01-15",
)
```

#### From Text Only

```python
# For documents without URLs
doc = Document(
    content="Research report text...",
    title="Private Research Report",
)
```

### Running Analysis

#### Basic Analysis

```python
from thesis_validator.module1 import analyze_document_independence

report = analyze_document_independence(
    documents=documents,
    thesis="European defense industry is growing",
)
```

#### Custom Parameters

```python
report = analyze_document_independence(
    documents=documents,
    thesis="Your thesis",
    max_chain_depth=1,  # Only trace 1 level (faster)
    sources_per_level=3,  # Limit sources traced per level
)
```

### Understanding Results

#### Independence Scores

```python
for score in report.independence_scores:
    print(f"{score.doc_a} vs {score.doc_b}")
    print(f"  Independence: {score.independence}")  # HIGH/MEDIUM/LOW
    print(f"  Score: {score.score}")  # 0.0-1.0
    print(f"  Reason: {score.reasoning}")

    if score.shared_sources:
        print(f"  Shared sources: {score.shared_sources}")

    if score.direct_citation:
        print("  ⚠️  One document cites the other!")
```

#### Report Metrics

```python
print(f"Documents analyzed: {report.num_documents}")
print(f"Unique sources found: {report.num_unique_sources}")
print(f"Average independence: {report.average_independence_score:.2f}")
print(f"High independence ratio: {report.high_independence_ratio:.1%}")
```

#### Export Results

```python
# JSON export
report.to_json("analysis.json", indent=2)

# Dictionary for custom processing
data = report.to_dict()

# Text summary
summary_text = report.summary()
print(summary_text)
```

### Inspecting Citation Chains

```python
for doc in report.documents:
    if doc.citation_chain:
        print(f"\n{doc.title}")
        print(f"  Immediate sources: {len(doc.citation_chain.immediate_sources)}")
        print(f"  Level 1 sources: {len(doc.citation_chain.level_1_sources)}")
        print(f"  Level 2 sources: {len(doc.citation_chain.level_2_sources)}")

        # See all sources
        for source in doc.citation_chain.immediate_sources:
            print(f"    - {source.name}")
```

### Document Classification

```python
for doc in report.documents:
    print(f"{doc.title}: {doc.document_type.value}")

# Document types:
# - primary_data: Official statistics, government reports
# - secondary_analysis: Think tank analysis, research papers
# - news_reporting: News articles
# - news_aggregation: Republished content
# - unknown: Could not determine
```

## Command Line Usage

### Direct Execution

```bash
python -m thesis_validator.module1 \
    "https://example.com/article1" \
    "https://example.com/article2" \
    "https://example.com/article3"
```

This will:
1. Analyze the provided URLs
2. Print a summary to console
3. Save detailed report to `independence_report.json`

## Configuration

All settings can be configured via environment variables or `.env` file:

```bash
# Required
ANTHROPIC_API_KEY=your_key

# Analysis Settings
MAX_CHAIN_DEPTH=2              # Citation depth (0-2)
SOURCES_PER_LEVEL=5            # Max sources per level
CACHE_TTL=3600                 # Cache time-to-live (seconds)

# Logging
LOG_LEVEL=INFO                 # DEBUG, INFO, WARNING, ERROR

# HTTP
REQUEST_TIMEOUT=30             # Request timeout (seconds)
MAX_RETRIES=3                  # Retry attempts

# LLM
LLM_MAX_TOKENS=4096           # Max tokens for LLM responses
LLM_TEMPERATURE=0.0           # LLM temperature (0=deterministic)
```

### Programmatic Configuration

```python
from thesis_validator.config.settings import override_settings

# Override specific settings
settings = override_settings(
    max_chain_depth=1,
    log_level="DEBUG",
)
```

## Real-World Example

```python
"""
Analyze articles about Rheinmetall stock to understand
if they're all citing the same sources (echo chamber) or
have independent information.
"""

from thesis_validator.core.models import Document
from thesis_validator.module1 import analyze_document_independence

# Investment thesis
thesis = "Rheinmetall is undervalued due to European rearmament"

# Articles from different sources
documents = [
    Document(url="https://www.reuters.com/business/rheinmetall-2024"),
    Document(url="https://www.ft.com/content/rheinmetall-analysis"),
    Document(url="https://seekingalpha.com/article/rheinmetall-buy"),
    Document(url="https://www.defense-aerospace.com/rheinmetall-contracts"),
]

# Analyze
report = analyze_document_independence(
    documents=documents,
    thesis=thesis,
)

# Check for echo chamber
low_independence = [
    s for s in report.independence_scores
    if s.independence.value == "low"
]

if len(low_independence) > len(report.independence_scores) / 2:
    print("⚠️  WARNING: Potential echo chamber detected!")
    print("More than half of document pairs show LOW independence.")
    print("\nShared sources across articles:")

    all_shared = set()
    for score in low_independence:
        all_shared.update(score.shared_sources)

    for source in all_shared:
        print(f"  - {source}")
else:
    print("✓ Sources appear independent - diverse information")
    print(f"Average independence: {report.average_independence_score:.2f}")
```

## Interpreting Independence Scores

### HIGH Independence (0.7-1.0)

**Meaning:** Documents use completely different sources or minimal overlap.

**Interpretation:** These documents likely provide independent perspectives. Information verified by both is more reliable.

**Example:**
- Doc A cites: Reuters, Bloomberg, JP Morgan research
- Doc B cites: SIPRI data, Brookings analysis, Financial Times

### MEDIUM Independence (0.3-0.7)

**Meaning:** Documents share some root sources but via different paths.

**Interpretation:** Both trace to common authoritative sources (e.g., official statistics) but add different analysis. This is often okay.

**Example:**
- Doc A cites: Think tank A → EDA Defence Data
- Doc B cites: Think tank B → EDA Defence Data
- Both use same root data but different interpretations

### LOW Independence (0.0-0.3)

**Meaning:** Direct citation, derivative content, or echo chamber.

**Interpretation:** One document may be based on the other, or both repeat the same sources without independent verification. Be cautious.

**Example:**
- Doc A is original Reuters article
- Doc B republishes Reuters article
- Or: Both cite only NATO report, nothing else

## Troubleshooting

### API Key Error

```
ConfigurationError: Failed to load settings: anthropic_api_key field required
```

**Solution:** Set `ANTHROPIC_API_KEY` in `.env` file or environment

### Document Fetch Errors

```
DocumentFetchError: Failed to fetch https://...
```

**Solutions:**
- Check URL is accessible
- Check internet connection
- Some sites block automated access - try with pre-loaded content:
  ```python
  Document(url="...", content="<paste content here>")
  ```

### Rate Limiting

If you hit Anthropic API rate limits:

```python
# Reduce chain depth (fewer API calls)
report = analyze_document_independence(
    documents=docs,
    max_chain_depth=0,  # Only analyze immediate sources
)
```

### Memory Issues

For large numbers of documents:

```python
# Limit sources traced per level
report = analyze_document_independence(
    documents=docs,
    sources_per_level=3,  # Default is 5
)
```

## Best Practices

### 1. Start Small

Test with 2-3 documents first, then scale up.

### 2. Use Caching

The system automatically caches fetched documents. Subsequent runs are faster.

### 3. Check Log Output

Set `LOG_LEVEL=DEBUG` in `.env` to see detailed progress.

### 4. Validate URLs First

Ensure URLs are accessible before running analysis.

### 5. Review Shared Sources

Always review the `shared_sources` field to understand why documents were scored as they were.

## Next Steps

- Read the [README.md](README.md) for architecture details
- See [example_mode_a.py](example_mode_a.py) for complete example
- Check test files in `thesis_validator/tests/` for more examples
- Mode B (automated document discovery) coming soon!
