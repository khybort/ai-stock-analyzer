"""LLM client factory for multi-provider support with fallback"""
import logging
from typing import Any, Dict, List, Optional

from src.config import settings
from src.domain.entities.user_api_key import LLMProvider
from src.infrastructure.external.gemini_client import GeminiClient
from src.infrastructure.external.llm_client import LLMClient

logger = logging.getLogger(__name__)


# Default model per provider (Anthropic is the system default).
DEFAULT_MODELS = {
    LLMProvider.ANTHROPIC: "claude-sonnet-4-6",
    LLMProvider.OPENAI: "gpt-4o-mini",
    LLMProvider.GEMINI: "gemini-1.5-flash",
}


class LLMFactory:
    """Factory for creating LLM clients based on provider"""

    @staticmethod
    def create_client(
        provider: LLMProvider,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs,
    ):
        """Create LLM client based on provider"""
        if provider == LLMProvider.OPENAI:
            key = api_key or settings.OPENAI_API_KEY
            if not key:
                raise ValueError("OpenAI API key is required")
            client = LLMClient(
                provider="openai", api_key=key, model=model_name or DEFAULT_MODELS[provider]
            )
            return client

        elif provider == LLMProvider.ANTHROPIC:
            key = api_key or settings.ANTHROPIC_API_KEY
            if not key:
                raise ValueError("Anthropic API key is required")
            client = LLMClient(
                provider="anthropic", api_key=key, model=model_name or DEFAULT_MODELS[provider]
            )
            return client

        elif provider == LLMProvider.GEMINI:
            key = api_key or settings.GEMINI_API_KEY
            if not key:
                raise ValueError("Gemini API key is required")
            model = model_name or DEFAULT_MODELS[provider]
            return GeminiClient(api_key=key, model_name=model)

        else:
            raise ValueError(f"Unsupported provider: {provider}")

    @staticmethod
    async def analyze_with_provider(
        provider: LLMProvider,
        symbol: str,
        stock_data: Dict[str, Any],
        analysis_type: str,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        prompt: Optional[str] = None,
        fallback_providers: Optional[List[LLMProvider]] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Analyze stock with specified provider, with automatic fallback.

        System default fallback: Anthropic first (uses system ANTHROPIC_API_KEY),
        then OpenAI/Gemini if their keys are configured.
        """
        if fallback_providers is None:
            fallback_providers = [
                LLMProvider.ANTHROPIC,
                LLMProvider.OPENAI,
                LLMProvider.GEMINI,
            ]

        fallback_providers = [p for p in fallback_providers if p != provider]
        providers_to_try = [provider] + fallback_providers
        last_error = None

        for attempt_provider in providers_to_try:
            try:
                logger.info(f"Attempting analysis with {attempt_provider.value} for {symbol}")

                client = LLMFactory.create_client(
                    provider=attempt_provider,
                    api_key=api_key if attempt_provider == provider else None,
                    model_name=model_name if attempt_provider == provider else None,
                    **kwargs,
                )

                try:
                    result = await client.analyze_stock(
                        symbol=symbol,
                        stock_data=stock_data,
                        analysis_type=analysis_type,
                        prompt=prompt,
                    )

                    if result and isinstance(result, dict):
                        result["provider_used"] = attempt_provider.value
                        if attempt_provider != provider:
                            result["fallback_used"] = True
                            logger.info(
                                f"Successfully used fallback provider {attempt_provider.value}"
                            )
                        return result
                    else:
                        raise ValueError("Invalid result format from LLM")

                finally:
                    if hasattr(client, "close"):
                        await client.close()

            except ValueError as e:
                logger.warning(f"Provider {attempt_provider.value} failed: {e}")
                last_error = e
                continue
            except Exception as e:
                logger.warning(f"Provider {attempt_provider.value} error: {e}")
                last_error = e
                continue

        raise Exception(
            f"All LLM providers failed. Last error: {str(last_error)}. "
            f"Tried providers: {[p.value for p in providers_to_try]}"
        )
