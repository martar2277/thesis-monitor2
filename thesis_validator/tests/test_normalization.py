"""Tests for source normalization utilities."""

from thesis_validator.utils.normalization import (
    extract_domain,
    is_same_source,
    normalize_source_name,
    normalize_url,
)


class TestSourceNormalization:
    """Tests for source name normalization."""

    def test_known_source_normalization(self) -> None:
        """Test normalization of known sources."""
        assert normalize_source_name("reuters") == "Reuters"
        assert normalize_source_name("Reuters.com") == "Reuters"
        assert normalize_source_name("Reuters News") == "Reuters"

    def test_removes_common_prefixes(self) -> None:
        """Test removal of common prefixes."""
        assert "The New York Times" not in normalize_source_name("The New York Times")

    def test_title_case_unknown_sources(self) -> None:
        """Test that unknown sources get title cased."""
        result = normalize_source_name("unknown research institute")
        assert result == "Unknown Research Institute"

    def test_is_same_source(self) -> None:
        """Test source matching."""
        assert is_same_source("Reuters", "Reuters.com")
        assert is_same_source("Bloomberg", "Bloomberg News")
        assert not is_same_source("Reuters", "Bloomberg")


class TestURLNormalization:
    """Tests for URL normalization."""

    def test_normalize_url(self) -> None:
        """Test URL normalization."""
        url = "https://example.com/article?utm_source=twitter#section"
        normalized = normalize_url(url)

        assert normalized == "https://example.com/article"
        assert "#" not in normalized
        assert "?" not in normalized

    def test_extract_domain(self) -> None:
        """Test domain extraction."""
        url = "https://www.reuters.com/business/article"
        domain = extract_domain(url)

        assert domain == "reuters.com"
        assert "www." not in domain
