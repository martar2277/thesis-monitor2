"""LLM prompt templates for various analysis tasks."""

# Citation Extraction Prompt
CITATION_EXTRACTION_PROMPT = """Analyze the following document and extract ALL sources, citations, and references mentioned.

Document content:
{content}

Please identify:
1. **Direct citations**: Explicitly referenced sources (e.g., "according to Reuters", "based on EDA data")
2. **Hyperlinked sources**: Organizations, publications, or reports mentioned with URLs
3. **Implicit sources**: Data or claims that appear to come from specific sources even if not explicitly cited

For each source, provide:
- **Name**: The normalized name of the source (e.g., "European Defence Agency", "Reuters", "NATO Report 2024")
- **Raw citation**: The exact text from the document mentioning this source
- **URL**: If a link is provided or can be inferred
- **Type**: Best guess at source type (primary_data, secondary_analysis, news_reporting, news_aggregation, unknown)

Return your answer as a JSON array of objects with this structure:
[
  {{
    "name": "Source Name",
    "raw_citation": "exact quote from document",
    "url": "https://example.com/source" or null,
    "document_type": "primary_data|secondary_analysis|news_reporting|news_aggregation|unknown"
  }}
]

Be thorough but precise. Only include sources that are actually mentioned or clearly implied.
If no sources are found, return an empty array: []

IMPORTANT: Return ONLY the JSON array, no other text."""


# Document Classification Prompt
DOCUMENT_CLASSIFICATION_PROMPT = """Classify this document into one of the following categories:

Document title: {title}
Document URL: {url}
Document excerpt:
{excerpt}

Categories:
1. **primary_data**: Original research, official statistics, government reports, regulatory filings
2. **secondary_analysis**: Think tank analysis, academic papers, expert commentary
3. **news_reporting**: Original news reporting by journalists
4. **news_aggregation**: Republished or aggregated content, wire service republishing
5. **unknown**: Cannot determine from available information

Consider:
- Publication source (government agency → primary_data, think tank → secondary_analysis, news outlet → news_reporting)
- Content style (data tables → primary_data, analysis/opinion → secondary_analysis, news style → news_reporting)
- Originality (original content vs republished → news_reporting vs news_aggregation)
- Citation density (high citations → secondary_analysis, low → primary_data or news_reporting)

Return ONLY one of: primary_data, secondary_analysis, news_reporting, news_aggregation, unknown

No explanation, just the category."""


# Source Normalization Prompt
SOURCE_NORMALIZATION_PROMPT = """Normalize these source names to their canonical forms:

Sources:
{sources}

Rules:
- Use official full names (e.g., "European Defence Agency" not "EDA")
- Remove articles and extra words (e.g., "Reuters" not "Reuters news agency")
- Standardize organization names (e.g., "NATO" for "North Atlantic Treaty Organization")
- Keep specific report names when important (e.g., "EDA Defence Data 2024")
- Group variants together (e.g., "Reuters", "Reuters.com", "Reuters News" → "Reuters")

Return a JSON object mapping original names to normalized names:
{{
  "original name 1": "Normalized Name 1",
  "original name 2": "Normalized Name 2"
}}

Return ONLY the JSON object, no other text."""


# Independence Scoring Prompt
INDEPENDENCE_SCORING_PROMPT = """Analyze the independence of these two documents based on their citation chains.

Document A: {doc_a_title}
Document A sources (depth {depth}):
Immediate: {doc_a_immediate}
Level 1: {doc_a_level1}
Level 2: {doc_a_level2}

Document B: {doc_b_title}
Document B sources (depth {depth}):
Immediate: {doc_b_immediate}
Level 1: {doc_b_level1}
Level 2: {doc_b_level2}

Analyze:
1. **Direct citation**: Does one document cite the other? (LOW independence if yes)
2. **Shared immediate sources**: Do they cite the same sources directly? (MEDIUM-LOW independence)
3. **Shared root sources**: Do they trace to the same ultimate sources? (MEDIUM independence if different paths)
4. **Echo chamber**: Do they only cite shared sources with no independent verification? (LOW independence)
5. **True independence**: Do they use completely different source chains? (HIGH independence)

Classification criteria:
- **HIGH (0.7-1.0)**: No shared sources OR minimal overlap with diverse source sets
- **MEDIUM (0.3-0.7)**: Shared root sources but different paths, OR some overlap with independent sources too
- **LOW (0.0-0.3)**: Direct citation, derivative content, or echo chamber (same sources, no independent verification)

Return a JSON object:
{{
  "independence": "high|medium|low",
  "score": 0.0-1.0,
  "reasoning": "2-3 sentence explanation",
  "shared_sources": ["Source 1", "Source 2"],
  "direct_citation": true|false
}}

Return ONLY the JSON object, no other text."""


# Document Discovery Prompt (Mode B)
DOCUMENT_DISCOVERY_PROMPT = """Find {num_documents} high-quality articles analyzing: {query}

Requirements:
- Recent articles (last {recency_months} months preferred)
- Reputable sources:
  * Financial news: Reuters, Bloomberg, Financial Times, WSJ, Barron's
  * Think tanks: Brookings, CSIS, IISS, SIPRI, RAND
  * Research: Academic papers, industry reports, consulting firms
  * Official sources: Government agencies, regulatory bodies, international organizations
- Analytical depth (not just headlines or press releases)
- Diverse sources (avoid multiple from same publisher if possible)
- Different perspectives (bullish AND skeptical if relevant)
- Focus on investment/business analysis, not general news

Search strategy:
1. Use the web_search tool to find relevant articles
2. Prioritize authoritative sources over blogs/forums
3. Look for substantive analysis, not just news headlines
4. Balance recency with quality

For each document found, verify:
- URL is accessible
- Source is reputable
- Content is relevant to the query
- Not a duplicate or near-duplicate

Return ONLY a JSON array of objects:
[
  {{
    "url": "https://...",
    "title": "Article Title",
    "source": "Publication Name",
    "relevance_reason": "1 sentence why this is relevant"
  }}
]

Return ONLY the JSON array, no other text."""
