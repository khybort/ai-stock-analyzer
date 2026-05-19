"""LLM client for OpenAI and Anthropic"""
import logging
from typing import Any, Dict, List, Optional

import openai
from anthropic import Anthropic

from src.config import settings
from src.infrastructure.observability.llm_metrics import llm_call_timer

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM client supporting OpenAI and Anthropic"""

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.provider = provider or settings.LLM_PROVIDER
        self.model = model or settings.LLM_MODEL

        if self.provider == "openai":
            key = api_key or settings.OPENAI_API_KEY
            if not key:
                raise ValueError("OPENAI_API_KEY is required for OpenAI provider")
            self._openai_client = openai.OpenAI(api_key=key)

        elif self.provider == "anthropic":
            key = api_key or settings.ANTHROPIC_API_KEY
            if not key:
                raise ValueError("ANTHROPIC_API_KEY is required for Anthropic provider")
            self._anthropic_client = Anthropic(api_key=key)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    async def analyze_stock(
        self,
        symbol: str,
        stock_data: Dict[str, Any],
        analysis_type: str,
        prompt: Optional[str] = None,
        operation: str = "stock_analysis",
    ) -> Dict[str, Any]:
        """Analyze stock using LLM"""
        system_prompt = self._get_system_prompt(analysis_type)
        user_prompt = prompt or self._get_default_prompt(analysis_type, symbol, stock_data)

        if self.provider == "openai":
            return await self._analyze_with_openai(system_prompt, user_prompt, operation=operation)
        else:
            return await self._analyze_with_anthropic(
                system_prompt, user_prompt, operation=operation
            )

    async def _analyze_with_openai(
        self,
        system_prompt: str,
        user_prompt: str,
        operation: str = "unknown",
    ) -> Dict[str, Any]:
        """Analyze with OpenAI"""
        try:
            with llm_call_timer("openai", self.model, operation) as ctx:
                response = self._openai_client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.7,
                    max_tokens=2000,
                )
                usage = getattr(response, "usage", None)
                if usage is not None:
                    ctx["usage"] = {
                        "input_tokens": getattr(usage, "prompt_tokens", 0) or 0,
                        "output_tokens": getattr(usage, "completion_tokens", 0) or 0,
                        "cache_read_input_tokens": (
                            (getattr(usage, "prompt_tokens_details", None) or {}).get(
                                "cached_tokens", 0
                            )
                            if hasattr(usage, "prompt_tokens_details")
                            else 0
                        ),
                    }

            content = response.choices[0].message.content
            return LLMClient._parse_response(content)
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")

    async def _analyze_with_anthropic(
        self,
        system_prompt: str,
        user_prompt: str,
        enable_web_search: bool = False,
        max_web_search_uses: int = 3,
        operation: str = "unknown",
    ) -> Dict[str, Any]:
        """Analyze with Anthropic, optionally letting the model use web_search."""
        try:
            kwargs: Dict[str, Any] = dict(
                model=self.model,
                max_tokens=2000,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt},
                ],
            )
            if enable_web_search:
                kwargs["tools"] = [
                    {
                        "type": "web_search_20250305",
                        "name": "web_search",
                        "max_uses": max_web_search_uses,
                    }
                ]
            with llm_call_timer("anthropic", self.model, operation) as ctx:
                message = self._anthropic_client.messages.create(**kwargs)
                usage = getattr(message, "usage", None)
                if usage is not None:
                    ctx["usage"] = {
                        "input_tokens": getattr(usage, "input_tokens", 0) or 0,
                        "output_tokens": getattr(usage, "output_tokens", 0) or 0,
                        "cache_creation_input_tokens": getattr(
                            usage, "cache_creation_input_tokens", 0
                        )
                        or 0,
                        "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0)
                        or 0,
                    }

            # Collect text from all content blocks (web_search produces extra blocks).
            text_parts: List[str] = []
            for block in message.content:
                if getattr(block, "type", None) == "text":
                    text_parts.append(block.text)
            content = (
                "\n".join(text_parts)
                if text_parts
                else (message.content[0].text if message.content else "")
            )

            return LLMClient._parse_response(content)
        except Exception as e:
            raise Exception(f"Anthropic API error: {str(e)}")

    async def analyze_news_sentiment(
        self,
        symbol: str,
        articles: List[Dict[str, Any]],
        enable_web_search: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Summarize a batch of news headlines for a symbol and score sentiment.

        Returns: { sentiment, sentiment_score (-1..1), summary, key_themes[],
                   article_relevance: {external_id: score 0..1}, confidence }
        """
        web_search = (
            settings.NEWS_ANALYSIS_ENABLE_WEB_SEARCH
            if enable_web_search is None
            else enable_web_search
        )

        bullets = []
        for art in articles[:15]:
            ext = art.get("external_id") or art.get("url", "")
            bullets.append(
                f"- [{ext}] {art.get('title','').strip()} "
                f"(source={art.get('source','?')}, published={art.get('published_at')})"
            )
        articles_block = "\n".join(bullets) if bullets else "(no recent articles)"

        system_prompt = (
            "You are a financial news analyst. Given a batch of recent headlines "
            "about a public company, produce a concise sentiment read for traders. "
            "Use web_search ONLY if you must verify a specific fact you're unsure about. "
            "Reply with strict JSON, no markdown fences."
        )
        user_prompt = f"""Symbol: {symbol}

Recent headlines:
{articles_block}

Return JSON exactly in this shape:
{{
  "sentiment": "positive" | "neutral" | "negative",
  "sentiment_score": float between -1 and 1,
  "summary": "2-3 sentence trader-oriented summary",
  "key_themes": ["theme1", "theme2"],
  "article_relevance": {{ "<external_id>": 0.0-1.0 }},
  "confidence": 0.0-1.0
}}
"""
        if self.provider == "anthropic":
            return await self._analyze_with_anthropic(
                system_prompt,
                user_prompt,
                enable_web_search=web_search,
                operation="news_sentiment",
            )
        # OpenAI / others — web_search not supported, fall back to text-only.
        return await self._analyze_with_openai(
            system_prompt, user_prompt, operation="news_sentiment"
        )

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

    @staticmethod
    def _parse_response(content: str) -> Dict[str, Any]:
        """
        Enhanced response parsing with multiple strategies:
        1. Try direct JSON parsing
        2. Try extracting JSON from markdown code blocks
        3. Try extracting JSON from text
        4. Fallback to structured text parsing
        """
        import json
        import re

        # Strategy 1: Direct JSON parsing
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        # Strategy 2: Extract JSON from markdown code blocks
        json_block_pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
        matches = re.findall(json_block_pattern, content, re.DOTALL)
        if matches:
            try:
                return json.loads(matches[0])
            except json.JSONDecodeError:
                pass

        # Strategy 3: Find JSON object in text
        json_object_pattern = r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}"
        matches = re.findall(json_object_pattern, content, re.DOTALL)
        for match in matches:
            try:
                parsed = json.loads(match)
                if isinstance(parsed, dict) and len(parsed) > 0:
                    return parsed
            except json.JSONDecodeError:
                continue

        # Strategy 4: Structured text parsing
        result = {
            "analysis": content,
            "format": "text",
        }

        # Try to extract key information from text
        sentiment_pattern = (
            r"sentiment[:\s]+(very_positive|positive|neutral|negative|very_negative)"
        )
        trend_pattern = r"trend[:\s]+(strong_uptrend|uptrend|neutral|downtrend|strong_downtrend)"
        risk_pattern = r"risk[:\s]+(low|medium|high|very_high)"
        recommendation_pattern = r"recommendation[:\s]+(strong_buy|buy|hold|sell|strong_sell)"

        sentiment_match = re.search(sentiment_pattern, content, re.IGNORECASE)
        if sentiment_match:
            result["sentiment"] = sentiment_match.group(1).lower()

        trend_match = re.search(trend_pattern, content, re.IGNORECASE)
        if trend_match:
            result["trend"] = trend_match.group(1).lower()

        risk_match = re.search(risk_pattern, content, re.IGNORECASE)
        if risk_match:
            result["risk_level"] = risk_match.group(1).lower()

        rec_match = re.search(recommendation_pattern, content, re.IGNORECASE)
        if rec_match:
            result["recommendation"] = rec_match.group(1).lower()

        return result
