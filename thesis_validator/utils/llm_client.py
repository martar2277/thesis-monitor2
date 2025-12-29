"""LLM client wrapper for Anthropic API."""

import json
import logging
from typing import Any, Optional

import anthropic
from anthropic import Anthropic
from anthropic.types import Message

from thesis_validator.config.settings import get_settings
from thesis_validator.core.exceptions import LLMError

logger = logging.getLogger(__name__)


class LLMClient:
    """Wrapper for Anthropic API interactions."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        """Initialize LLM client.

        Args:
            api_key: Anthropic API key (uses settings if not provided)
            model: Model identifier (uses settings if not provided)
        """
        settings = get_settings()
        self.api_key = api_key or settings.anthropic_api_key
        self.model = model or settings.anthropic_model
        self.max_tokens = settings.llm_max_tokens
        self.temperature = settings.llm_temperature

        try:
            self.client = Anthropic(api_key=self.api_key)
        except Exception as e:
            raise LLMError(f"Failed to initialize Anthropic client: {e}") from e

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Generate text completion from prompt.

        Args:
            prompt: User prompt
            system: System prompt (optional)
            max_tokens: Override max tokens
            temperature: Override temperature

        Returns:
            Generated text

        Raises:
            LLMError: If API call fails
        """
        try:
            logger.debug(f"Generating completion for prompt: {prompt[:100]}...")

            messages = [{"role": "user", "content": prompt}]

            kwargs: dict[str, Any] = {
                "model": self.model,
                "max_tokens": max_tokens or self.max_tokens,
                "temperature": temperature or self.temperature,
                "messages": messages,
            }

            if system:
                kwargs["system"] = system

            message: Message = self.client.messages.create(**kwargs)

            # Extract text from response
            if message.content and len(message.content) > 0:
                text_content = message.content[0]
                if hasattr(text_content, "text"):
                    result = text_content.text
                    logger.debug(f"Generated {len(result)} characters")
                    return result

            raise LLMError("No content in LLM response")

        except anthropic.APIError as e:
            logger.error(f"Anthropic API error: {e}")
            raise LLMError(f"API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in LLM generation: {e}")
            raise LLMError(f"Generation failed: {e}") from e

    def generate_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> dict[str, Any] | list[Any]:
        """Generate JSON response from prompt.

        Args:
            prompt: User prompt (should request JSON output)
            system: System prompt (optional)
            max_tokens: Override max tokens

        Returns:
            Parsed JSON object or array

        Raises:
            LLMError: If API call fails or response is not valid JSON
        """
        response = self.generate(
            prompt=prompt,
            system=system,
            max_tokens=max_tokens,
            temperature=0.0,  # Deterministic for JSON
        )

        try:
            # Try to extract JSON from markdown code blocks
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            else:
                json_str = response.strip()

            result: dict[str, Any] | list[Any] = json.loads(json_str)
            logger.debug(f"Successfully parsed JSON response")
            return result

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {response[:200]}")
            raise LLMError(f"Invalid JSON in response: {e}") from e

    def generate_with_tools(
        self,
        prompt: str,
        tools: list[dict[str, Any]],
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> Message:
        """Generate response using tools (e.g., web_search).

        Args:
            prompt: User prompt
            tools: Tool definitions
            system: System prompt (optional)
            max_tokens: Override max tokens

        Returns:
            Raw message object

        Raises:
            LLMError: If API call fails
        """
        try:
            logger.debug(f"Generating with tools: {[t.get('name', t.get('type')) for t in tools]}")

            messages = [{"role": "user", "content": prompt}]

            kwargs: dict[str, Any] = {
                "model": self.model,
                "max_tokens": max_tokens or self.max_tokens,
                "temperature": self.temperature,
                "messages": messages,
                "tools": tools,
            }

            if system:
                kwargs["system"] = system

            message: Message = self.client.messages.create(**kwargs)
            logger.debug(f"Tool response received with {len(message.content)} content blocks")
            return message

        except anthropic.APIError as e:
            logger.error(f"Anthropic API error with tools: {e}")
            raise LLMError(f"API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in tool generation: {e}")
            raise LLMError(f"Tool generation failed: {e}") from e


def get_llm_client() -> LLMClient:
    """Get a configured LLM client instance.

    Returns:
        LLMClient instance
    """
    return LLMClient()
