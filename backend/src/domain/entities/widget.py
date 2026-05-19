"""Widget entity"""
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class WidgetType(str, Enum):
    """Widget types"""
    STOCK_PRICE = "stock_price"
    ANALYSIS_SUMMARY = "analysis_summary"
    RECOMMENDATIONS = "recommendations"
    PORTFOLIO_SUMMARY = "portfolio_summary"
    MARKET_TRENDS = "market_trends"
    CUSTOM_CHART = "custom_chart"
    NEWS_FEED = "news_feed"
    NEWS_PULSE = "news_pulse"


class Widget:
    """Widget domain entity"""
    
    def __init__(
        self,
        id: Optional[int],
        user_id: int,
        widget_type: WidgetType,
        config: Dict[str, Any],
        position: int = 0,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        self.id = id
        self.user_id = user_id
        self.widget_type = widget_type
        self.config = config
        self.position = position
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def update_config(self, new_config: Dict[str, Any]) -> None:
        """Update widget configuration"""
        self.config = new_config
        self.updated_at = datetime.utcnow()
    
    def update_position(self, new_position: int) -> None:
        """Update widget position"""
        self.position = new_position
        self.updated_at = datetime.utcnow()
    
    def get_stock_symbol(self) -> Optional[str]:
        """Get stock symbol from config if applicable"""
        return self.config.get("stock_symbol")
    
    def get_refresh_interval(self) -> int:
        """Get widget refresh interval in seconds"""
        return self.config.get("refresh_interval", 60)

