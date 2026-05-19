"""API routes"""
from fastapi import APIRouter

router = APIRouter()

from .admin import router as admin_router
from .analysis import router as analysis_router

# Import and include sub-routers
from .auth import router as auth_router
from .backtest import router as backtest_router
from .dashboard import router as dashboard_router
from .financials import router as financials_router
from .market import router as market_router
from .market_screener import router as market_screener_router
from .monitoring import router as monitoring_router
from .news import router as news_router
from .portfolios import router as portfolios_router
from .realtime_dashboard import router as realtime_router
from .recommendations import router as recommendations_router
from .risk_profile import router as risk_profile_router
from .schedules import router as schedules_router
from .stock_detail import router as stock_detail_router
from .stocks import router as stocks_router
from .user_api_keys import router as api_keys_router
from .wallet import router as wallet_router
from .watchlist import router as watchlist_router
from .websocket_endpoint import router as websocket_router
from .widgets import router as widgets_router

router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
router.include_router(websocket_router, tags=["WebSocket"])
router.include_router(api_keys_router, tags=["API Keys"])
router.include_router(stocks_router, prefix="/stocks", tags=["Stocks"])
router.include_router(stock_detail_router, prefix="/stocks", tags=["Stock Detail"])
router.include_router(analysis_router, prefix="/analysis", tags=["Analysis"])
router.include_router(schedules_router, prefix="/schedules", tags=["Schedules"])
router.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
router.include_router(widgets_router, prefix="/widgets", tags=["Widgets"])
router.include_router(realtime_router, prefix="/dashboard", tags=["Real-time Dashboard"])
router.include_router(recommendations_router, prefix="/recommendations", tags=["Recommendations"])
router.include_router(admin_router, tags=["Admin"])
router.include_router(monitoring_router, tags=["Monitoring"])
router.include_router(wallet_router, tags=["Wallet & Trading"])
router.include_router(portfolios_router, tags=["Portfolios & Signals"])
router.include_router(market_screener_router, tags=["Market Screener"])
router.include_router(risk_profile_router, tags=["Risk Profile"])
router.include_router(watchlist_router, tags=["Watchlist"])
router.include_router(financials_router, prefix="/stocks", tags=["Fundamentals"])
router.include_router(backtest_router, prefix="/backtest", tags=["Backtesting"])
router.include_router(market_router, tags=["Market Intelligence"])
router.include_router(news_router, tags=["News"])
