"""Custom exceptions for the thesis validator."""


class ThesisValidatorError(Exception):
    """Base exception for all thesis validator errors."""

    pass


class DocumentFetchError(ThesisValidatorError):
    """Raised when a document cannot be fetched."""

    pass


class ExtractionError(ThesisValidatorError):
    """Raised when source extraction fails."""

    pass


class AnalysisError(ThesisValidatorError):
    """Raised when analysis fails."""

    pass


class ConfigurationError(ThesisValidatorError):
    """Raised when configuration is invalid."""

    pass


class LLMError(ThesisValidatorError):
    """Raised when LLM API call fails."""

    pass
