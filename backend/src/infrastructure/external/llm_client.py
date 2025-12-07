"""LLM client for OpenAI and Anthropic"""
from typing import Optional, Dict, Any, List
import openai
from anthropic import Anthropic
from src.config import settings


class LLMClient:
    """LLM client supporting OpenAI and Anthropic"""
    
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model = settings.LLM_MODEL
        
        if self.provider == "openai":
            if not settings.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY is required for OpenAI provider")
            openai.api_key = settings.OPENAI_API_KEY
            self._openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        
        elif self.provider == "anthropic":
            if not settings.ANTHROPIC_API_KEY:
                raise ValueError("ANTHROPIC_API_KEY is required for Anthropic provider")
            self._anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    async def analyze_stock(
        self,
        symbol: str,
        stock_data: Dict[str, Any],
        analysis_type: str,
        prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Analyze stock using LLM"""
        system_prompt = self._get_system_prompt(analysis_type)
        user_prompt = prompt or self._get_default_prompt(analysis_type, symbol, stock_data)
        
        if self.provider == "openai":
            return await self._analyze_with_openai(system_prompt, user_prompt)
        else:
            return await self._analyze_with_anthropic(system_prompt, user_prompt)
    
    async def _analyze_with_openai(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> Dict[str, Any]:
        """Analyze with OpenAI"""
        try:
            response = self._openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.7,
                max_tokens=2000,
            )
            
            content = response.choices[0].message.content
            
            # Try to parse as JSON, fallback to text
            import json
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "analysis": content,
                    "format": "text",
                }
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
    
    async def _analyze_with_anthropic(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> Dict[str, Any]:
        """Analyze with Anthropic"""
        try:
            message = self._anthropic_client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt},
                ],
            )
            
            content = message.content[0].text
            
            # Try to parse as JSON, fallback to text
            import json
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "analysis": content,
                    "format": "text",
                }
        except Exception as e:
            raise Exception(f"Anthropic API error: {str(e)}")
    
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
        
        Please provide a detailed {analysis_type} analysis.
        """

