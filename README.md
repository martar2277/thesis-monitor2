# Investment Thesis Validator - Module 1

**Status:** 🚧 In Development - Core infrastructure and Mode A implementation

## Overview

Module 1 of a multi-module investment thesis validation system that helps investors assess the independence and quality of information sources when evaluating investment theses.

### What This Module Does

- **Source Extraction:** Automatically identifies citations and references in documents
- **Citation Chain Analysis:** Traces sources 2 levels deep to find root sources
- **Independence Scoring:** Calculates how independent different information sources are
- **Echo Chamber Detection:** Identifies when multiple sources trace to the same roots

### Modes

**Mode A (Primary - In Development):**
- User provides URLs of documents to analyze
- System fetches, analyzes, and scores independence
- Full control over which documents are evaluated

**Mode B (Future):**
- User provides keyword/ticker (e.g., "Rheinmetall", "RHM.DE")
- System automatically finds relevant documents via web search
- Feeds results into Mode A pipeline

## Quick Start

### Installation

```bash
# Clone repository
git clone <repository-url>
cd thesis-monitor2

# Install dependencies
pip install -r requirements.txt

# Or install dev dependencies
pip install -r requirements-dev.txt

# Set up environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### Basic Usage (Mode A)

```python
from thesis_validator.module1 import analyze_document_independence
from thesis_validator.core.models import Document

# Provide URLs of documents to analyze
documents = [
    Document(url="https://example.com/article1"),
    Document(url="https://example.com/article2"),
    Document(url="https://example.com/article3"),
]

# Run analysis
report = analyze_document_independence(
    documents=documents,
    thesis="Your investment thesis here",
    max_chain_depth=2
)

# View results
print(report.summary())

# Export to JSON
report.to_json("analysis_report.json")
```

## Project Structure

```
thesis_validator/
├── config/              # Configuration and settings
│   ├── settings.py      # Pydantic settings from environment
│   └── prompts.py       # LLM prompt templates
├── core/                # Core data models
│   ├── models.py        # Document, Source, Report models
│   └── exceptions.py    # Custom exceptions
├── discovery/           # Mode B: Auto document discovery (Future)
│   └── search.py
├── extractors/          # Source and citation extraction
│   ├── document_fetcher.py
│   ├── link_extractor.py
│   └── citation_extractor.py
├── analyzers/           # Analysis logic
│   ├── chain_tracer.py
│   ├── independence_scorer.py
│   └── document_classifier.py
├── utils/               # Utilities
│   ├── llm_client.py    # Anthropic API wrapper
│   ├── cache.py         # Caching layer
│   └── normalization.py
├── tests/               # Test suite
│   └── fixtures/        # Test data
└── module1.py           # Main entry point
```

## Development

### Development Environment

This project is designed to run in GitHub Codespaces:

```bash
# The .devcontainer/devcontainer.json will automatically:
# - Set up Python 3.11
# - Install dependencies
# - Configure VS Code
```

### Code Quality

```bash
# Format code
make format

# Run linters
make lint

# Type check
make type-check

# Run tests
make test

# All quality checks
make format lint type-check test
```

### Pre-commit Hooks

```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

## Architecture

### Data Flow (Mode A)

```
User URLs
    ↓
Document Fetcher (with caching)
    ↓
Hybrid Source Extraction
    ├── Programmatic (BeautifulSoup for links)
    └── LLM-based (Claude for citations)
    ↓
Citation Chain Tracer (2 levels deep)
    ↓
Document Classifier (Primary/Secondary/News/Aggregation)
    ↓
Independence Scorer (Pairwise comparison)
    ↓
IndependenceReport
```

### Key Design Decisions

1. **Pydantic for Data Models:** Type-safe, validated data structures
2. **Hybrid Extraction:** Programmatic + LLM for best accuracy
3. **Smart Caching:** Avoid redundant fetches during chain tracing
4. **Configurable:** All settings via environment variables
5. **Extensible:** Clean interfaces for adding Modules 2-9

## Configuration

All configuration via environment variables (`.env` file):

```bash
# Required
ANTHROPIC_API_KEY=your_key_here

# Optional (defaults shown)
MAX_CHAIN_DEPTH=2
SOURCES_PER_LEVEL=5
CACHE_TTL=3600
LOG_LEVEL=INFO

# Mode B (Future)
DEFAULT_NUM_DOCUMENTS=10
SEARCH_RECENCY_MONTHS=6
```

## Testing

```bash
# Run all tests with coverage
pytest

# Run specific test file
pytest thesis_validator/tests/test_extractors.py

# Run with verbose output
pytest -v

# Generate HTML coverage report
pytest --cov-report=html
```

### Test Coverage Goals

- Minimum 70% code coverage
- Unit tests for all core functions
- Integration tests for full pipeline
- Mock external APIs (Anthropic, HTTP)

## Current Status

### ✅ Completed

- [x] Project structure and development environment
- [x] Core data models (Document, Source, CitationChain, etc.)
- [x] Configuration management with Pydantic settings
- [x] LLM client wrapper for Anthropic API
- [x] Caching infrastructure (memory + optional SQLite)
- [x] Prompt templates for all analysis tasks

### 🚧 In Progress

- [ ] Document fetcher with HTTP client
- [ ] Link extractor (programmatic)
- [ ] Citation extractor (LLM-based)
- [ ] Source normalization utilities
- [ ] Citation chain tracer
- [ ] Document classifier
- [ ] Independence scorer
- [ ] Main entry point and integration

### 📋 Planned

- [ ] Comprehensive test suite (>70% coverage)
- [ ] Example scripts and usage documentation
- [ ] Mode B: Automated document discovery
- [ ] Full README with examples
- [ ] Extension guide for Modules 2-9

## Contributing

### Development Workflow

1. Create feature branch
2. Write tests first (TDD)
3. Implement feature
4. Ensure all quality checks pass (`make format lint type-check test`)
5. Submit PR

### Code Standards

- **Type hints:** All functions must have type annotations
- **Docstrings:** Google style for all public functions
- **Testing:** >70% coverage required
- **Formatting:** Black + isort (enforced by pre-commit)
- **Linting:** Ruff (enforced by pre-commit)

## License

MIT License - See LICENSE file

## Contact

For questions or issues, please open a GitHub issue.

---

## Roadmap: Full System Vision

This is **Module 1** of a 9-module system:

1. **Module 1 (This):** Source extraction and citation analysis
2. **Module 2:** Bayesian bias detection
3. **Module 3:** Market cross-validation
4. **Modules 4-9:** Advanced analytical frameworks

Module 1 is designed to be standalone but with clean interfaces for future integration.
