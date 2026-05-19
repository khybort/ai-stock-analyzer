"""Application configuration"""
from pydantic_settings import BaseSettings
from typing import Optional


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
    LLM_PROVIDER: str = "local"  # local, openai, anthropic, gemini
    LLM_MODEL: str = "llama2"  # Default local model
    OLLAMA_BASE_URL: str = "http://localhost:11434"  # Ollama server URL
    ENCRYPTION_KEY: Optional[str] = None  # For encrypting user API keys
    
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
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

