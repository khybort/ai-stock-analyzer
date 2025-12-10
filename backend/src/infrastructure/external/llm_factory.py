"""LLM client factory for multi-provider support with fallback"""
from typing import Optional, Dict, Any, List
from src.domain.entities.user_api_key import LLMProvider
from src.infrastructure.external.llm_client import LLMClient
from src.infrastructure.external.local_llm_client import LocalLLMClient
from src.infrastructure.external.gemini_client import GeminiClient
from src.config import settings
import logging

logger = logging.getLogger(__name__)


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
        if provider == LLMProvider.LOCAL:
            # Use Docker service name for Ollama in container
            default_url = "http://ollama:11434"
            base_url = kwargs.get("base_url", default_url)
            model = model_name or kwargs.get("model_name", "llama2")
            return LocalLLMClient(base_url=base_url, model_name=model)
        
        elif provider == LLMProvider.OPENAI:
            key = api_key or settings.OPENAI_API_KEY
            if not key:
                raise ValueError("OpenAI API key is required")
            client = LLMClient()
            client.provider = "openai"
            client.model = model_name or settings.LLM_MODEL
            client._openai_client = __import__("openai").OpenAI(api_key=key)
            return client
        
        elif provider == LLMProvider.ANTHROPIC:
            key = api_key or settings.ANTHROPIC_API_KEY
            if not key:
                raise ValueError("Anthropic API key is required")
            client = LLMClient()
            client.provider = "anthropic"
            client.model = model_name or "claude-3-opus-20240229"
            client._anthropic_client = __import__("anthropic").Anthropic(api_key=key)
            return client
        
        elif provider == LLMProvider.GEMINI:
            key = api_key
            if not key:
                raise ValueError("Gemini API key is required")
            # Use gemini-1.5-flash as default (faster and cheaper)
            # gemini-1.5-pro for more complex analysis
            model = model_name or "gemini-1.5-flash"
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
        Analyze stock with specified provider, with automatic fallback
        
        Args:
            provider: Primary provider to use
            fallback_providers: List of providers to try if primary fails
            **kwargs: Additional arguments for client creation
        """
        # Default fallback order: try premium providers first, then local
        if fallback_providers is None:
            fallback_providers = [
                LLMProvider.GEMINI,
                LLMProvider.OPENAI,
                LLMProvider.ANTHROPIC,
                LLMProvider.LOCAL,
            ]
        
        # Remove primary provider from fallback list
        fallback_providers = [p for p in fallback_providers if p != provider]
        
        providers_to_try = [provider] + fallback_providers
        last_error = None
        
        for attempt_provider in providers_to_try:
            try:
                logger.info(f"Attempting analysis with {attempt_provider.value} for {symbol}")
                
                client = LLMFactory.create_client(
                    provider=attempt_provider,
                    api_key=api_key,
                    model_name=model_name,
                    **kwargs,
                )
                
                try:
                    result = await client.analyze_stock(
                        symbol=symbol,
                        stock_data=stock_data,
                        analysis_type=analysis_type,
                        prompt=prompt,
                    )
                    
                    # Validate result
                    if result and isinstance(result, dict):
                        # Add provider info to result
                        result["provider_used"] = attempt_provider.value
                        if attempt_provider != provider:
                            result["fallback_used"] = True
                            logger.info(f"Successfully used fallback provider {attempt_provider.value}")
                        
                        return result
                    else:
                        raise ValueError("Invalid result format from LLM")
                        
                finally:
                    # Cleanup if needed
                    if hasattr(client, "close"):
                        await client.close()
                        
            except ValueError as e:
                # API key missing or invalid - try next provider
                logger.warning(f"Provider {attempt_provider.value} failed: {e}")
                last_error = e
                continue
            except Exception as e:
                # Other errors - log and try next provider
                logger.warning(f"Provider {attempt_provider.value} error: {e}")
                last_error = e
                continue
        
        # All providers failed
        raise Exception(
            f"All LLM providers failed. Last error: {str(last_error)}. "
            f"Tried providers: {[p.value for p in providers_to_try]}"
        )

