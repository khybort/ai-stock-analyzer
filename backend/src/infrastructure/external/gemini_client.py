"""Google Gemini LLM client.

The legacy ``google-generativeai`` SDK conflicts with
``prometheus-remote-writer`` over protobuf versions, so it's not pinned in
``requirements.txt``. The import is therefore done lazily inside the class
methods — if the package isn't installed the rest of the LLM stack
(Anthropic + OpenAI) still works, and Gemini calls raise a clear error.

To re-enable Gemini in production:
    pip install google-generativeai
or migrate this client to the new ``google-genai`` SDK (different API).
"""
import logging
from typing import Any, Dict, List, Optional

from src.infrastructure.observability.llm_metrics import llm_call_timer

logger = logging.getLogger(__name__)


def _genai():
    """Import google.generativeai lazily; raise a friendly error if missing."""
    try:
        import google.generativeai as genai

        return genai
    except ImportError as e:
        raise RuntimeError(
            "Gemini provider requires the optional `google-generativeai` "
            "package. Install it with `pip install google-generativeai` (note: "
            "protobuf conflicts with prometheus-remote-writer, so keep them in "
            "isolated environments)."
        ) from e


class GeminiClient:
    """Google Gemini LLM client"""

    @staticmethod
    def list_available_models(api_key: str) -> List[Dict[str, Any]]:
        """
        Dynamically fetch available Gemini models from Google API

        Returns list of models with their details:
        - name: Model identifier
        - display_name: Human-readable name
        - description: Model description
        - supported_generation_methods: Available methods
        """
        try:
            genai = _genai()
            genai.configure(api_key=api_key)
            models = genai.list_models()

            available_models = []
            for model in models:
                # Only include models that support generateContent
                if "generateContent" in model.supported_generation_methods:
                    model_info = {
                        "name": model.name.replace("models/", ""),
                        "display_name": model.display_name or model.name.replace("models/", ""),
                        "description": getattr(model, "description", ""),
                        "supported_methods": list(model.supported_generation_methods),
                        "input_token_limit": getattr(model, "input_token_limit", None),
                        "output_token_limit": getattr(model, "output_token_limit", None),
                    }
                    available_models.append(model_info)

            # Sort by name
            available_models.sort(key=lambda x: x["name"])

            logger.info(f"Found {len(available_models)} available Gemini models")
            return available_models

        except Exception as e:
            logger.error(f"Error fetching Gemini models: {e}")
            # Return default models as fallback
            return [
                {
                    "name": "gemini-1.5-flash",
                    "display_name": "Gemini 1.5 Flash",
                    "description": "Fast and efficient model for quick responses",
                    "supported_methods": ["generateContent"],
                },
                {
                    "name": "gemini-1.5-pro",
                    "display_name": "Gemini 1.5 Pro",
                    "description": "Most capable model for complex tasks",
                    "supported_methods": ["generateContent"],
                },
                {
                    "name": "gemini-pro",
                    "display_name": "Gemini Pro (Legacy)",
                    "description": "Previous generation model",
                    "supported_methods": ["generateContent"],
                },
            ]

    def __init__(self, api_key: str, model_name: str = "gemini-1.5-flash"):
        genai = _genai()
        genai.configure(api_key=api_key)
        self.model_name = model_name
        try:
            self._model = genai.GenerativeModel(model_name)
        except Exception as e:
            # Fallback to flash if pro fails
            if "gemini-pro" in model_name or "gemini-1.5-pro" in model_name:
                logger.warning(f"Model {model_name} failed, falling back to gemini-1.5-flash")
                self.model_name = "gemini-1.5-flash"
                self._model = genai.GenerativeModel(self.model_name)
            else:
                raise e

    async def analyze_stock(
        self,
        symbol: str,
        stock_data: Dict[str, Any],
        analysis_type: str,
        prompt: Optional[str] = None,
        operation: str = "stock_analysis",
    ) -> Dict[str, Any]:
        """Analyze stock using Gemini"""
        system_prompt = self._get_system_prompt(analysis_type)
        user_prompt = prompt or self._get_default_prompt(analysis_type, symbol, stock_data)

        full_prompt = f"{system_prompt}\n\n{user_prompt}"

        try:
            with llm_call_timer("gemini", self.model_name, operation) as ctx:
                response = self._model.generate_content(
                    full_prompt,
                    generation_config={
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_output_tokens": 2000,
                    },
                )
                usage = getattr(response, "usage_metadata", None)
                if usage is not None:
                    ctx["usage"] = {
                        "input_tokens": getattr(usage, "prompt_token_count", 0) or 0,
                        "output_tokens": getattr(usage, "candidates_token_count", 0) or 0,
                        "cache_read_input_tokens": getattr(usage, "cached_content_token_count", 0)
                        or 0,
                    }

            content = response.text

            # Enhanced JSON parsing with fallback
            from src.infrastructure.external.llm_client import LLMClient

            result = LLMClient._parse_response(content)
            result["model"] = self.model_name
            return result
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")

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
        """Get optimized default user prompt with more context"""
        # Build comprehensive stock data string
        data_parts = []

        if stock_data.get("price"):
            data_parts.append(f"Current Price: ${stock_data['price']:.2f}")
        if stock_data.get("volume"):
            data_parts.append(f"Volume: {stock_data['volume']:,}")
        if stock_data.get("sector"):
            data_parts.append(f"Sector: {stock_data['sector']}")
        if stock_data.get("industry"):
            data_parts.append(f"Industry: {stock_data['industry']}")
        if stock_data.get("market_cap"):
            data_parts.append(f"Market Cap: ${stock_data['market_cap']:,}")
        if stock_data.get("pe_ratio"):
            data_parts.append(f"P/E Ratio: {stock_data['pe_ratio']:.2f}")
        if stock_data.get("historical_prices"):
            prices = stock_data["historical_prices"]
            if len(prices) > 0:
                price_change = ((prices[-1] - prices[0]) / prices[0] * 100) if prices[0] > 0 else 0
                data_parts.append(f"30-day Price Change: {price_change:.2f}%")
        if stock_data.get("price_change_30d"):
            data_parts.append(f"30-day Price Change: {stock_data['price_change_30d']:.2f}%")

        data_string = "\n".join(data_parts) if data_parts else "Limited data available"

        return f"""
Analyze the stock {symbol} ({stock_data.get('name', symbol)}) with the following data:

{data_string}

Please provide a detailed {analysis_type} analysis in JSON format with the following structure:
- sentiment: overall market sentiment (very_positive, positive, neutral, negative, very_negative)
- trend: price trend direction (strong_uptrend, uptrend, neutral, downtrend, strong_downtrend)
- risk_level: investment risk level (low, medium, high, very_high)
- confidence: analysis confidence score (0.0 to 1.0)
- reasoning: detailed explanation of your analysis
- recommendation: actionable recommendation (strong_buy, buy, hold, sell, strong_sell)

Ensure all fields are included and the response is valid JSON.
"""
