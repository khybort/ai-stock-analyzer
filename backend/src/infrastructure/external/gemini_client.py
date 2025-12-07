"""Google Gemini LLM client"""
from typing import Optional, Dict, Any
import google.generativeai as genai
import json


class GeminiClient:
    """Google Gemini LLM client"""
    
    def __init__(self, api_key: str, model_name: str = "gemini-pro"):
        genai.configure(api_key=api_key)
        self.model_name = model_name
        self._model = genai.GenerativeModel(model_name)
    
    async def analyze_stock(
        self,
        symbol: str,
        stock_data: Dict[str, Any],
        analysis_type: str,
        prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Analyze stock using Gemini"""
        system_prompt = self._get_system_prompt(analysis_type)
        user_prompt = prompt or self._get_default_prompt(analysis_type, symbol, stock_data)
        
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        
        try:
            response = self._model.generate_content(
                full_prompt,
                generation_config={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_output_tokens": 2000,
                },
            )
            
            content = response.text
            
            # Try to parse as JSON, fallback to text
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "analysis": content,
                    "format": "text",
                    "model": self.model_name,
                }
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
        """Get default user prompt"""
        return f"""
        Analyze the stock {symbol} with the following data:
        
        Current Price: ${stock_data.get('price', 'N/A')}
        Volume: {stock_data.get('volume', 'N/A')}
        Market Cap: {stock_data.get('market_cap', 'N/A')}
        P/E Ratio: {stock_data.get('pe_ratio', 'N/A')}
        
        Please provide a detailed {analysis_type} analysis in JSON format.
        """

