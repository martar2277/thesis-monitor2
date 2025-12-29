"""Source name normalization utilities."""

import logging
import re
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# Common source name mappings
KNOWN_SOURCES = {
    # News agencies
    "reuters": "Reuters",
    "reuters.com": "Reuters",
    "reuters news": "Reuters",
    "bloomberg": "Bloomberg",
    "bloomberg.com": "Bloomberg",
    "bloomberg news": "Bloomberg",
    "financial times": "Financial Times",
    "ft.com": "Financial Times",
    "ft": "Financial Times",
    "wall street journal": "Wall Street Journal",
    "wsj": "Wall Street Journal",
    "wsj.com": "Wall Street Journal",
    "associated press": "Associated Press",
    "ap": "Associated Press",
    "ap news": "Associated Press",

    # Think tanks and research
    "brookings": "Brookings Institution",
    "brookings institution": "Brookings Institution",
    "csis": "Center for Strategic and International Studies",
    "center for strategic and international studies": "Center for Strategic and International Studies",
    "iiss": "International Institute for Strategic Studies",
    "international institute for strategic studies": "International Institute for Strategic Studies",
    "sipri": "Stockholm International Peace Research Institute",
    "stockholm international peace research institute": "Stockholm International Peace Research Institute",
    "rand": "RAND Corporation",
    "rand corporation": "RAND Corporation",

    # European institutions
    "european defence agency": "European Defence Agency",
    "eda": "European Defence Agency",
    "european commission": "European Commission",
    "ec": "European Commission",
    "nato": "NATO",
    "north atlantic treaty organization": "NATO",
    "european parliament": "European Parliament",
    "ep": "European Parliament",

    # Other common sources
    "wikipedia": "Wikipedia",
    "google": "Google",
    "twitter": "Twitter",
    "linkedin": "LinkedIn",
}


def normalize_source_name(name: str) -> str:
    """Normalize a source name to canonical form.

    Args:
        name: Raw source name

    Returns:
        Normalized source name
    """
    # Basic cleanup
    name_clean = name.strip().lower()

    # Remove common prefixes/suffixes
    name_clean = re.sub(r'^(the|a|an)\s+', '', name_clean)
    name_clean = re.sub(r'\s+(news|agency|report|article|website)$', '', name_clean)

    # Check known sources
    if name_clean in KNOWN_SOURCES:
        return KNOWN_SOURCES[name_clean]

    # Try to extract from URL if it looks like one
    if '.' in name_clean and '/' in name_clean:
        try:
            domain = urlparse(name_clean).netloc or urlparse(f"http://{name_clean}").netloc
            domain = domain.replace('www.', '')
            if domain in KNOWN_SOURCES:
                return KNOWN_SOURCES[domain]
        except Exception:
            pass

    # Title case for unknown sources
    return name.strip().title()


def normalize_url(url: str) -> str:
    """Normalize a URL to canonical form.

    Args:
        url: Raw URL

    Returns:
        Normalized URL
    """
    # Remove tracking parameters and fragments
    try:
        parsed = urlparse(url)
        # Keep only the essential parts
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        return normalized.rstrip('/')
    except Exception:
        return url


def extract_domain(url: str) -> str:
    """Extract domain from URL.

    Args:
        url: URL string

    Returns:
        Domain name
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.replace('www.', '')
        return domain
    except Exception:
        return url


def is_same_source(name1: str, name2: str) -> bool:
    """Check if two source names refer to the same entity.

    Args:
        name1: First source name
        name2: Second source name

    Returns:
        True if likely the same source
    """
    # Normalize both
    norm1 = normalize_source_name(name1)
    norm2 = normalize_source_name(name2)

    # Direct match
    if norm1 == norm2:
        return True

    # Check if one contains the other (for variants)
    norm1_lower = norm1.lower()
    norm2_lower = norm2.lower()

    if norm1_lower in norm2_lower or norm2_lower in norm1_lower:
        # But not for very short names (avoid false positives)
        if len(norm1_lower) > 3 and len(norm2_lower) > 3:
            return True

    return False
