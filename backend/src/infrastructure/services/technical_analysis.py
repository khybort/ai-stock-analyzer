"""Technical analysis service for calculating indicators"""
from typing import List, Dict, Any, Optional
from decimal import Decimal
import math


class TechnicalAnalysisService:
    """Service for calculating technical indicators"""
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> Optional[float]:
        """Calculate Relative Strength Index (RSI)"""
        if len(prices) < period + 1:
            return None
        
        gains = []
        losses = []
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        if len(gains) < period:
            return None
        
        # Calculate average gain and loss
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return round(rsi, 2)
    
    @staticmethod
    def calculate_moving_average(prices: List[float], period: int) -> Optional[float]:
        """Calculate Simple Moving Average (SMA)"""
        if len(prices) < period:
            return None
        
        return sum(prices[-period:]) / period
    
    @staticmethod
    def calculate_ema(prices: List[float], period: int) -> Optional[float]:
        """Calculate Exponential Moving Average (EMA)"""
        if len(prices) < period:
            return None
        
        multiplier = 2 / (period + 1)
        ema = prices[0]
        
        for price in prices[1:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))
        
        return ema
    
    @staticmethod
    def calculate_macd(prices: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Optional[Dict[str, float]]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(prices) < slow:
            return None
        
        ema_fast = TechnicalAnalysisService.calculate_ema(prices, fast)
        ema_slow = TechnicalAnalysisService.calculate_ema(prices, slow)
        
        if ema_fast is None or ema_slow is None:
            return None
        
        macd_line = ema_fast - ema_slow
        
        # For signal line, we need MACD history, simplified here
        # In production, maintain MACD history
        signal_line = macd_line * 0.9  # Simplified
        
        histogram = macd_line - signal_line
        
        return {
            "macd": round(macd_line, 2),
            "signal": round(signal_line, 2),
            "histogram": round(histogram, 2)
        }
    
    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20, std_dev: int = 2) -> Optional[Dict[str, float]]:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            return None
        
        sma = TechnicalAnalysisService.calculate_moving_average(prices, period)
        if sma is None:
            return None
        
        # Calculate standard deviation
        variance = sum((p - sma) ** 2 for p in prices[-period:]) / period
        std = math.sqrt(variance)
        
        upper_band = sma + (std_dev * std)
        lower_band = sma - (std_dev * std)
        
        return {
            "upper": round(upper_band, 2),
            "middle": round(sma, 2),
            "lower": round(lower_band, 2)
        }
    
    @staticmethod
    def analyze_trend(prices: List[float], short_period: int = 10, long_period: int = 30) -> Dict[str, Any]:
        """Analyze price trend"""
        if len(prices) < long_period:
            return {"trend": "neutral", "strength": 0}
        
        short_ma = TechnicalAnalysisService.calculate_moving_average(prices, short_period)
        long_ma = TechnicalAnalysisService.calculate_moving_average(prices, long_period)
        current_price = prices[-1]
        
        if short_ma is None or long_ma is None:
            return {"trend": "neutral", "strength": 0}
        
        # Determine trend
        if short_ma > long_ma and current_price > short_ma:
            trend = "uptrend"
            strength = min(100, int((short_ma / long_ma - 1) * 1000))
        elif short_ma < long_ma and current_price < short_ma:
            trend = "downtrend"
            strength = min(100, int((1 - short_ma / long_ma) * 1000))
        else:
            trend = "neutral"
            strength = 0
        
        return {
            "trend": trend,
            "strength": strength,
            "short_ma": round(short_ma, 2),
            "long_ma": round(long_ma, 2)
        }
    
    @staticmethod
    def calculate_volume_profile(prices: List[float], volumes: List[int]) -> Optional[Dict[str, Any]]:
        """Calculate volume profile indicators"""
        if len(prices) != len(volumes) or len(prices) < 20:
            return None
        
        # Average volume
        avg_volume = sum(volumes) / len(volumes)
        recent_volume = sum(volumes[-5:]) / 5
        
        # Volume trend
        volume_trend = "increasing" if recent_volume > avg_volume * 1.2 else "decreasing" if recent_volume < avg_volume * 0.8 else "stable"
        
        return {
            "average_volume": int(avg_volume),
            "recent_volume": int(recent_volume),
            "volume_trend": volume_trend,
            "volume_ratio": round(recent_volume / avg_volume, 2) if avg_volume > 0 else 1.0
        }
    
    @staticmethod
    def get_technical_summary(historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get comprehensive technical analysis summary"""
        if not historical_data or len(historical_data) < 20:
            return {"error": "Insufficient data"}
        
        prices = [d["close"] for d in historical_data if d.get("close")]
        volumes = [d.get("volume", 0) for d in historical_data if d.get("volume")]
        
        if len(prices) < 20:
            return {"error": "Insufficient price data"}
        
        # Calculate indicators
        rsi = TechnicalAnalysisService.calculate_rsi(prices)
        sma_20 = TechnicalAnalysisService.calculate_moving_average(prices, 20)
        sma_50 = TechnicalAnalysisService.calculate_moving_average(prices, 50)
        macd = TechnicalAnalysisService.calculate_macd(prices)
        bollinger = TechnicalAnalysisService.calculate_bollinger_bands(prices)
        trend = TechnicalAnalysisService.analyze_trend(prices)
        volume_profile = TechnicalAnalysisService.calculate_volume_profile(prices, volumes) if len(volumes) == len(prices) else None
        
        # Generate signals
        signals = []
        
        # RSI signals
        if rsi:
            if rsi < 30:
                signals.append({"type": "oversold", "indicator": "RSI", "value": rsi})
            elif rsi > 70:
                signals.append({"type": "overbought", "indicator": "RSI", "value": rsi})
        
        # MACD signals
        if macd and macd["histogram"] > 0:
            signals.append({"type": "bullish", "indicator": "MACD", "value": macd["histogram"]})
        elif macd and macd["histogram"] < 0:
            signals.append({"type": "bearish", "indicator": "MACD", "value": macd["histogram"]})
        
        # Bollinger Bands signals
        if bollinger and prices[-1] < bollinger["lower"]:
            signals.append({"type": "oversold", "indicator": "Bollinger", "value": prices[-1]})
        elif bollinger and prices[-1] > bollinger["upper"]:
            signals.append({"type": "overbought", "indicator": "Bollinger", "value": prices[-1]})
        
        return {
            "rsi": rsi,
            "sma_20": sma_20,
            "sma_50": sma_50,
            "macd": macd,
            "bollinger_bands": bollinger,
            "trend": trend,
            "volume_profile": volume_profile,
            "signals": signals,
            "current_price": prices[-1],
            "price_change_24h": prices[-1] - prices[-2] if len(prices) > 1 else 0,
            "price_change_percent_24h": ((prices[-1] - prices[-2]) / prices[-2] * 100) if len(prices) > 1 and prices[-2] > 0 else 0
        }

