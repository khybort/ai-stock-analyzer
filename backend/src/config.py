"""Application configuration"""
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # App
    APP_NAME: str = "AI Stock Analyzer"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # API
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8080"]
    # Pattern for CORS preflight: matches any *.vercel.app subdomain so
    # ephemeral preview deploys can call the API without redeploying the
    # backend on every new deployment URL.
    CORS_ORIGIN_REGEX: Optional[str] = r"https://([a-zA-Z0-9-]+\.)*vercel\.app"

    # Where to scrape Celery worker prometheus metrics from. Local dev
    # uses the compose service name; Railway uses the project-internal DNS.
    WORKER_METRICS_URL: str = "http://celery-worker:9100/metrics"

    # Grafana Cloud remote_write — set these three to enable hourly push.
    # Unset → push task is a no-op, system runs unchanged.
    GRAFANA_CLOUD_REMOTE_WRITE_URL: Optional[str] = None
    GRAFANA_CLOUD_USERNAME: Optional[str] = None
    GRAFANA_CLOUD_API_KEY: Optional[str] = None

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/stock_analyzer"
    DATABASE_ECHO: bool = False

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 3600  # 1 hour default

    # Kafka — enabled in dev (docker-compose runs a broker). Set
    # KAFKA_ENABLED=false in environments without a broker (Railway, Vercel
    # previews) and the producer becomes a silent no-op.
    KAFKA_ENABLED: bool = True
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_GROUP_ID: str = "stock-analyzer-group"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # JWT
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # LLM
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    LLM_PROVIDER: str = "anthropic"  # openai, anthropic, gemini
    LLM_MODEL: str = "claude-sonnet-4-6"  # Default Anthropic model
    ENCRYPTION_KEY: Optional[str] = None  # For encrypting user API keys

    # Stock data provider — selects which IStockDataClient implementation
    # to use. See infrastructure/external/stock_data_factory.py.
    #   - "yfinance"    (default) maintained Python package, handles auth.
    #   - "yahoo_http"            direct aiohttp + manual crumb auth.
    STOCK_DATA_PROVIDER: str = "yfinance"

    # Yahoo Finance
    YAHOO_FETCH_INTERVAL: int = 60  # seconds

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000

    # WebSocket
    WEBSOCKET_HEARTBEAT_INTERVAL: int = 30

    # Loki (Log Aggregation)
    LOKI_URL: Optional[str] = None  # Default: http://loki:3100 (set via env)

    # Portfolio Data Sources (Optional - enhances portfolio data)
    FMP_API_KEY: Optional[str] = None  # Financial Modeling Prep API key
    ALPHA_VANTAGE_API_KEY: Optional[str] = None  # Alpha Vantage API key
    POLYGON_API_KEY: Optional[str] = None  # Polygon.io API key
    QUANDL_API_KEY: Optional[str] = None  # Quandl/Nasdaq Data Link API key

    # News providers — structured headlines + sentiment for each tracked symbol.
    # NEWS_PROVIDER selects the primary client; "disabled" turns the feature off.
    NEWS_PROVIDER: str = "marketaux"  # marketaux | finnhub | disabled
    MARKETAUX_API_KEY: Optional[str] = None
    FINNHUB_API_KEY: Optional[str] = None
    NEWS_MAX_ARTICLES_PER_STOCK: int = 10
    NEWS_MAX_SYMBOLS_PER_RUN: int = 15
    NEWS_RETENTION_DAYS: int = 30
    NEWS_ANALYSIS_ENABLE_WEB_SEARCH: bool = True

    # Brave Search — supplements the news provider with long-tail blogs/social
    # results. Free tier: 1 req/sec, 2000/month — used only on-demand by default.
    BRAVE_API_KEY: Optional[str] = None
    BRAVE_SEARCH_ENABLED: bool = True
    BRAVE_NEWS_FRESHNESS: str = "pd"  # pd=past day, pw=past week, pm=past month
    BRAVE_RESULTS_PER_QUERY: int = 10
    BRAVE_RATE_LIMIT_SEC: float = 1.1

    # Live signal discovery pipeline — scans market for high-confidence
    # technical setups and emits system recommendations to all dashboards.
    SIGNAL_DISCOVERY_ENABLED: bool = True
    SIGNAL_UNIVERSE_TARGET_SIZE: int = 150
    SIGNAL_MIN_CONFIDENCE: float = 0.60
    SIGNAL_MIN_PRICE: float = 1.0
    SIGNAL_MIN_AVG_VOLUME: int = 500_000
    SIGNAL_COOLDOWN_HOURS: int = 4
    SIGNAL_LLM_ENRICH_TOP_N: int = 5  # 0 disables LLM enrichment
    SIGNAL_MAX_EMITTED_PER_CYCLE: int = 30
    SIGNAL_PER_SYMBOL_DELAY_SEC: float = 0.3  # rate-limit safety vs Yahoo

    # Prometheus query endpoint — admin LLM usage panel hits this to surface
    # the same data Grafana shows. In docker-compose this resolves over the
    # internal network; in cloud deploys set to your scrape endpoint.
    PROMETHEUS_URL: str = "http://prometheus:9090"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
