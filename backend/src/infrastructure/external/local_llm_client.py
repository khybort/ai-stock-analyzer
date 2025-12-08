"""Local LLM client using Ollama or direct LLaMA"""
from typing import Optional, Dict, Any, List
import httpx
import json
import os
from src.config import settings
import logging

logger = logging.getLogger(__name__)


class LocalLLMClient:
    """Local LLM client using Ollama API"""
    
    # Default Ollama URL - use Docker service name in container, localhost otherwise
    DEFAULT_OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
    
    def __init__(self, base_url: str = None, model_name: str = "llama2"):
        self.base_url = base_url or self.DEFAULT_OLLAMA_URL
        self.model_name = model_name
        # Longer timeout for local models - first run may take time to load model into memory
        timeout = httpx.Timeout(
            timeout=300.0,  # 5 minutes total
            connect=30.0,   # 30 seconds to connect
            read=300.0,     # 5 minutes to read response
            write=30.0,     # 30 seconds to write request
        )
        self._client = httpx.AsyncClient(timeout=timeout)
    
    async def analyze_stock(
        self,
        symbol: str,
        stock_data: Dict[str, Any],
        analysis_type: str,
        prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Analyze stock using local LLM"""
        # Check if model is available first
        available_models = await self.list_available_models()
        
        if not available_models:
            raise Exception(
                "No LLM models installed in Ollama. Please install a model first:\n"
                "  docker exec -it stock-analyzer-ollama ollama pull llama2\n"
                "Or configure an API key (OpenAI, Anthropic, Gemini) in Settings."
            )
        
        # Check if requested model is available
        model_available = any(m.startswith(self.model_name) for m in available_models)
        if not model_available:
            # Try to use first available model
            self.model_name = available_models[0].split(':')[0]
            logger.info(f"Requested model not found, using: {self.model_name}")
        
        system_prompt = self._get_system_prompt(analysis_type)
        user_prompt = prompt or self._get_default_prompt(analysis_type, symbol, stock_data)
        
        # Combine system and user prompt for Ollama
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        
        try:
            logger.info(f"Sending request to Ollama: {self.base_url}/api/generate with model {self.model_name}")
            response = await self._client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "num_predict": 2000,
                    },
                },
            )
            response.raise_for_status()
            
            result = response.json()
            content = result.get("response", "")
            logger.info(f"Ollama response received, length: {len(content)}")
            
            # Try to parse as JSON, fallback to text
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "analysis": content,
                    "format": "text",
                    "model": self.model_name,
                }
        except httpx.ConnectError as e:
            logger.error(f"Cannot connect to Ollama: {e}")
            raise Exception(
                "Cannot connect to Ollama service. Please ensure Ollama is running:\n"
                "  docker-compose up -d ollama\n"
                "Or configure an API key (OpenAI, Anthropic, Gemini) in Settings."
            )
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama HTTP error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Ollama API returned error: {e.response.status_code} - {e.response.text[:200]}")
        except Exception as e:
            logger.error(f"Unexpected error in Ollama client: {type(e).__name__}: {e}")
            raise Exception(f"Local LLM API error: {type(e).__name__}: {str(e)}")
    
    async def check_model_available(self) -> bool:
        """Check if model is available"""
        try:
            response = await self._client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            models = response.json().get("models", [])
            return any(model.get("name", "").startswith(self.model_name) for model in models)
        except Exception:
            return False
    
    async def list_available_models(self) -> list[str]:
        """List available local models"""
        try:
            response = await self._client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            models = response.json().get("models", [])
            return [model.get("name", "") for model in models]
        except Exception:
            return []
    
    def _get_system_prompt(self, analysis_type: str) -> str:
        """Get system prompt based on analysis type"""
        prompts = {
            "technical": (
                "You are a technical stock analyst. Analyze stock price trends, "
                "support/resistance levels, and technical indicators. Provide "
                "actionable insights in JSON format with fields: trend, indicators, "
                "support_levels, resistance_levels, recommendation."
            ),
            "fundamental": (
                "You are a fundamental stock analyst. Analyze company financials, "
                "valuation metrics, and business health. Provide insights in JSON format "
                "with fields: financial_metrics, valuation, company_health, risk_level, "
                "recommendation."
            ),
            "sentiment": (
                "You are a sentiment analyst. Analyze market sentiment, news impact, "
                "and social media trends. Provide insights in JSON format with fields: "
                "sentiment, news_impact, social_trends, market_perception, recommendation."
            ),
            "comprehensive": (
                "You are a comprehensive stock analyst. Provide a complete analysis "
                "combining technical, fundamental, and sentiment analysis. Provide insights "
                "in JSON format with fields: technical, fundamental, sentiment, overall_score, "
                "recommendation, confidence."
            ),
        }
        return prompts.get(analysis_type, prompts["comprehensive"])
    
    def _get_default_prompt(
        self,
        analysis_type: str,
        symbol: str,
        stock_data: Dict[str, Any],
    ) -> str:
        """Get default user prompt"""
        return f"""
        Analyze the stock {symbol} with the following data:
        
        Current Price: ${stock_data.get('price', 'N/A')}
        Volume: {stock_data.get('volume', 'N/A')}
        Market Cap: {stock_data.get('market_cap', 'N/A')}
        P/E Ratio: {stock_data.get('pe_ratio', 'N/A')}
        
        Please provide a detailed {analysis_type} analysis in JSON format.
        """
    
    async def close(self):
        """Close HTTP client"""
        await self._client.aclose()

