# Sentiment Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add multi-source market sentiment analysis (news + social + fear/greed) to the stock analyzer, surfacing it in the AI prompt pipeline and as a dedicated API endpoint + frontend components.

**Architecture:** A layered sentiment aggregator pulls from Finnhub (primary freemium), Yahoo Finance news (free), Reddit (free), and CNN Fear & Greed index, then optionally enriches with Gemini LLM. A `GetSentimentUseCase` orchestrates the aggregation with Redis caching (15 min TTL). The result is injected into existing `AnalyzeStockUseCase._enhance_prompt_with_profile()` so every LLM analysis automatically gets sentiment context.

**Tech Stack:** Python httpx (async), VADER (local NLP, no API needed), praw (Reddit), FastAPI, Redis cache, React/TypeScript, recharts (gauge visualization)

---

## File Map

### New Backend Files
| File | Responsibility |
|------|---------------|
| `backend/src/infrastructure/external/sentiment/__init__.py` | Package marker |
| `backend/src/infrastructure/external/sentiment/finnhub_client.py` | Finnhub news + sentiment API client |
| `backend/src/infrastructure/external/sentiment/yahoo_news_client.py` | Yahoo Finance news via yfinance |
| `backend/src/infrastructure/external/sentiment/fear_greed_client.py` | CNN Fear & Greed index scraper |
| `backend/src/infrastructure/external/sentiment/news_aggregator.py` | Orchestrates all sources, VADER scoring, fallback logic |
| `backend/src/domain/entities/sentiment.py` | SentimentData, NewsItem, SentimentLabel dataclasses |
| `backend/src/application/use_cases/get_sentiment_use_case.py` | Cache-aware use case, calls aggregator |
| `backend/src/presentation/api/sentiment.py` | `GET /api/v1/sentiment/{symbol}` endpoint |
| `backend/tests/unit/test_news_aggregator.py` | Unit tests for aggregation + VADER scoring |
| `backend/tests/unit/test_get_sentiment_use_case.py` | Unit tests for use case + cache behavior |

### Modified Backend Files
| File | Change |
|------|--------|
| `backend/src/config.py` | Add `FINNHUB_API_KEY`, `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` |
| `backend/src/presentation/api/__init__.py` | Register sentiment router |
| `backend/src/application/use_cases/analyze_stock_use_case.py` | Inject sentiment into `_enhance_prompt_with_profile` |
| `backend/requirements.txt` | Add `praw`, `vaderSentiment` |

### New Frontend Files
| File | Responsibility |
|------|---------------|
| `frontend/src/domain/entities/Sentiment.ts` | TypeScript types for sentiment API response |
| `frontend/src/infrastructure/repositories/SentimentRepository.ts` | `getSentiment(symbol)` API call |
| `frontend/src/presentation/components/sentiment/SentimentGauge.tsx` | Arc gauge -1 to +1 |
| `frontend/src/presentation/components/sentiment/FearGreedWidget.tsx` | CNN F&G number + label |
| `frontend/src/presentation/components/sentiment/NewsHeadlines.tsx` | Scrollable news list with sentiment badge |
| `frontend/src/presentation/components/sentiment/SentimentSummaryCard.tsx` | Composite card: gauge + headlines |

### Modified Frontend Files
| File | Change |
|------|--------|
| `frontend/src/presentation/pages/stocks/[symbol].tsx` | Add SentimentSummaryCard below price section |
| `frontend/src/presentation/pages/analysis/[id].tsx` | Show sentiment context used in analysis |

---

## Task 1: Domain Entity — SentimentData

**Files:**
- Create: `backend/src/domain/entities/sentiment.py`
- Create: `backend/tests/__init__.py` (if missing)
- Create: `backend/tests/unit/__init__.py` (if missing)
- Create: `backend/tests/unit/test_sentiment_entity.py`

- [ ] **Step 1: Create tests directory structure**

```bash
mkdir -p backend/tests/unit
touch backend/tests/__init__.py backend/tests/unit/__init__.py
```

- [ ] **Step 2: Write the failing test**

Create `backend/tests/unit/test_sentiment_entity.py`:

```python
"""Tests for sentiment domain entities"""
import pytest
from decimal import Decimal
from datetime import datetime
from src.domain.entities.sentiment import (
    SentimentLabel,
    NewsItem,
    SentimentData,
)


def test_sentiment_label_from_score_bearish():
    assert SentimentLabel.from_score(-0.6) == SentimentLabel.BEARISH


def test_sentiment_label_from_score_neutral():
    assert SentimentLabel.from_score(0.0) == SentimentLabel.NEUTRAL
    assert SentimentLabel.from_score(0.1) == SentimentLabel.NEUTRAL
    assert SentimentLabel.from_score(-0.1) == SentimentLabel.NEUTRAL


def test_sentiment_label_from_score_bullish():
    assert SentimentLabel.from_score(0.6) == SentimentLabel.BULLISH


def test_news_item_creation():
    item = NewsItem(
        title="Apple beats earnings",
        url="https://example.com",
        source="finnhub",
        sentiment_score=0.7,
        published_at=datetime(2026, 4, 23, 10, 0, 0),
    )
    assert item.title == "Apple beats earnings"
    assert item.sentiment_score == 0.7
    assert item.sentiment_label == SentimentLabel.BULLISH


def test_sentiment_data_overall_label():
    data = SentimentData(
        symbol="AAPL",
        overall_score=-0.5,
        news_count=10,
        sources=["finnhub"],
        fear_greed_value=25,
        fear_greed_label="Fear",
        top_headlines=[],
    )
    assert data.label == SentimentLabel.BEARISH


def test_sentiment_data_to_dict():
    data = SentimentData(
        symbol="AAPL",
        overall_score=0.3,
        news_count=5,
        sources=["yahoo", "finnhub"],
        fear_greed_value=55,
        fear_greed_label="Neutral",
        top_headlines=[],
    )
    d = data.to_dict()
    assert d["symbol"] == "AAPL"
    assert d["overall_score"] == 0.3
    assert d["label"] == "neutral"
    assert d["fear_greed_index"]["value"] == 55
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/unit/test_sentiment_entity.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.domain.entities.sentiment'`

- [ ] **Step 4: Create the entity**

Create `backend/src/domain/entities/sentiment.py`:

```python
"""Sentiment domain entities"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional


class SentimentLabel(str, Enum):
    BEARISH = "bearish"
    NEUTRAL = "neutral"
    BULLISH = "bullish"

    @classmethod
    def from_score(cls, score: float) -> "SentimentLabel":
        if score <= -0.2:
            return cls.BEARISH
        if score >= 0.2:
            return cls.BULLISH
        return cls.NEUTRAL


@dataclass
class NewsItem:
    title: str
    url: str
    source: str
    sentiment_score: float
    published_at: datetime
    summary: Optional[str] = None

    @property
    def sentiment_label(self) -> SentimentLabel:
        return SentimentLabel.from_score(self.sentiment_score)


@dataclass
class SentimentData:
    symbol: str
    overall_score: float
    news_count: int
    sources: List[str]
    fear_greed_value: int
    fear_greed_label: str
    top_headlines: List[NewsItem]
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def label(self) -> SentimentLabel:
        return SentimentLabel.from_score(self.overall_score)

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "overall_score": self.overall_score,
            "label": self.label.value,
            "news_count": self.news_count,
            "sources": self.sources,
            "fear_greed_index": {
                "value": self.fear_greed_value,
                "label": self.fear_greed_label,
            },
            "top_headlines": [
                {
                    "title": h.title,
                    "url": h.url,
                    "sentiment": h.sentiment_label.value,
                    "score": h.sentiment_score,
                    "source": h.source,
                    "published_at": h.published_at.isoformat(),
                }
                for h in self.top_headlines
            ],
            "updated_at": self.updated_at.isoformat(),
        }
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/unit/test_sentiment_entity.py -v
```

Expected: All 5 tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/src/domain/entities/sentiment.py backend/tests/
git commit -m "feat: add SentimentData domain entity"
```

---

## Task 2: Install Dependencies + Config

**Files:**
- Modify: `backend/requirements.txt`
- Modify: `backend/src/config.py`

- [ ] **Step 1: Add dependencies to requirements.txt**

Add these lines to `backend/requirements.txt` after the existing entries:

```
praw==7.7.1
vaderSentiment==3.3.2
```

- [ ] **Step 2: Install them**

```bash
cd backend && pip install praw==7.7.1 vaderSentiment==3.3.2
```

Expected: Successfully installed praw and vaderSentiment

- [ ] **Step 3: Add config fields**

In `backend/src/config.py`, add inside the `Settings` class after `QUANDL_API_KEY`:

```python
    # Sentiment Data Sources
    FINNHUB_API_KEY: Optional[str] = None
    REDDIT_CLIENT_ID: Optional[str] = None
    REDDIT_CLIENT_SECRET: Optional[str] = None
    REDDIT_USER_AGENT: str = "ai-stock-analyzer/1.0"
    SENTIMENT_CACHE_TTL: int = 900  # 15 minutes
```

- [ ] **Step 4: Verify config loads**

```bash
cd backend && python -c "from src.config import settings; print(settings.SENTIMENT_CACHE_TTL)"
```

Expected: `900`

- [ ] **Step 5: Commit**

```bash
git add backend/requirements.txt backend/src/config.py
git commit -m "feat: add sentiment analysis dependencies and config"
```

---

## Task 3: Fear & Greed Client

**Files:**
- Create: `backend/src/infrastructure/external/sentiment/__init__.py`
- Create: `backend/src/infrastructure/external/sentiment/fear_greed_client.py`
- Create: `backend/tests/unit/test_fear_greed_client.py`

- [ ] **Step 1: Create package**

```bash
mkdir -p backend/src/infrastructure/external/sentiment
touch backend/src/infrastructure/external/sentiment/__init__.py
```

- [ ] **Step 2: Write the failing test**

Create `backend/tests/unit/test_fear_greed_client.py`:

```python
"""Tests for Fear & Greed client"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.infrastructure.external.sentiment.fear_greed_client import FearGreedClient


@pytest.mark.asyncio
async def test_fetch_returns_value_and_label():
    mock_response_data = {
        "fear_and_greed": {
            "score": 42.5,
            "rating": "Fear",
        }
    }
    client = FearGreedClient()
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = mock_response_data
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_get.return_value.__aexit__ = AsyncMock(return_value=False)

        value, label = await client.fetch()

    assert value == 42
    assert label == "Fear"


@pytest.mark.asyncio
async def test_fetch_returns_fallback_on_error():
    client = FearGreedClient()
    with patch("httpx.AsyncClient.get", side_effect=Exception("timeout")):
        value, label = await client.fetch()

    assert value == 50
    assert label == "Neutral"
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/unit/test_fear_greed_client.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 4: Implement the client**

Create `backend/src/infrastructure/external/sentiment/fear_greed_client.py`:

```python
"""CNN Fear & Greed Index client"""
import httpx
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

_CNN_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"


class FearGreedClient:
    """Fetches CNN Fear & Greed Index (free, no auth)"""

    async def fetch(self) -> Tuple[int, str]:
        """Return (score 0-100, label string). Falls back to (50, 'Neutral') on error."""
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(_CNN_URL)
                resp.raise_for_status()
                data = resp.json()
                score = int(data["fear_and_greed"]["score"])
                label = data["fear_and_greed"]["rating"]
                return score, label
        except Exception as e:
            logger.warning(f"Fear & Greed fetch failed: {e}")
            return 50, "Neutral"
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/unit/test_fear_greed_client.py -v
```

Expected: 2 tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/src/infrastructure/external/sentiment/ backend/tests/unit/test_fear_greed_client.py
git commit -m "feat: add Fear & Greed client"
```

---

## Task 4: Finnhub Client

**Files:**
- Create: `backend/src/infrastructure/external/sentiment/finnhub_client.py`
- Create: `backend/tests/unit/test_finnhub_client.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_finnhub_client.py`:

```python
"""Tests for Finnhub sentiment client"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime
from src.infrastructure.external.sentiment.finnhub_client import FinnhubClient
from src.domain.entities.sentiment import NewsItem


@pytest.mark.asyncio
async def test_get_news_returns_news_items():
    mock_data = [
        {
            "headline": "Apple reports record profits",
            "url": "https://finnhub.io/news/1",
            "datetime": 1745000000,
            "summary": "Apple Q1 results beat expectations.",
            "source": "Reuters",
        }
    ]
    client = FinnhubClient(api_key="test_key")
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = mock_data
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_get.return_value.__aexit__ = AsyncMock(return_value=False)

        items = await client.get_news("AAPL")

    assert len(items) == 1
    assert isinstance(items[0], NewsItem)
    assert items[0].title == "Apple reports record profits"
    assert items[0].source == "finnhub"


@pytest.mark.asyncio
async def test_get_news_returns_empty_on_error():
    client = FinnhubClient(api_key="test_key")
    with patch("httpx.AsyncClient.get", side_effect=Exception("timeout")):
        items = await client.get_news("AAPL")
    assert items == []


@pytest.mark.asyncio
async def test_get_news_returns_empty_without_api_key():
    client = FinnhubClient(api_key=None)
    items = await client.get_news("AAPL")
    assert items == []
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/unit/test_finnhub_client.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement the client**

Create `backend/src/infrastructure/external/sentiment/finnhub_client.py`:

```python
"""Finnhub news + sentiment client (60 req/min free tier)"""
import httpx
import logging
from datetime import datetime
from typing import List, Optional
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from src.domain.entities.sentiment import NewsItem

logger = logging.getLogger(__name__)
_BASE = "https://finnhub.io/api/v1"
_analyzer = SentimentIntensityAnalyzer()


class FinnhubClient:
    def __init__(self, api_key: Optional[str]):
        self._api_key = api_key

    async def get_news(self, symbol: str, limit: int = 10) -> List[NewsItem]:
        """Fetch company news from Finnhub. Returns [] if no API key or on error."""
        if not self._api_key:
            return []
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"{_BASE}/company-news",
                    params={
                        "symbol": symbol,
                        "from": "2026-01-01",
                        "to": "2026-12-31",
                        "token": self._api_key,
                    },
                )
                resp.raise_for_status()
                raw = resp.json()

            items = []
            for article in raw[:limit]:
                title = article.get("headline", "")
                score = _analyzer.polarity_scores(title)["compound"]
                items.append(
                    NewsItem(
                        title=title,
                        url=article.get("url", ""),
                        source="finnhub",
                        sentiment_score=score,
                        published_at=datetime.fromtimestamp(article.get("datetime", 0)),
                        summary=article.get("summary"),
                    )
                )
            return items
        except Exception as e:
            logger.warning(f"Finnhub news fetch failed for {symbol}: {e}")
            return []
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/unit/test_finnhub_client.py -v
```

Expected: 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/infrastructure/external/sentiment/finnhub_client.py backend/tests/unit/test_finnhub_client.py
git commit -m "feat: add Finnhub news client with VADER scoring"
```

---

## Task 5: Yahoo News Client

**Files:**
- Create: `backend/src/infrastructure/external/sentiment/yahoo_news_client.py`
- Create: `backend/tests/unit/test_yahoo_news_client.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_yahoo_news_client.py`:

```python
"""Tests for Yahoo News client"""
import pytest
from unittest.mock import patch, MagicMock
from src.infrastructure.external.sentiment.yahoo_news_client import YahooNewsClient
from src.domain.entities.sentiment import NewsItem


def test_get_news_returns_news_items():
    mock_ticker = MagicMock()
    mock_ticker.news = [
        {
            "title": "Apple stock surges",
            "link": "https://finance.yahoo.com/1",
            "providerPublishTime": 1745000000,
            "publisher": "Yahoo Finance",
        }
    ]
    client = YahooNewsClient()
    with patch("yfinance.Ticker", return_value=mock_ticker):
        items = client.get_news("AAPL", limit=5)

    assert len(items) == 1
    assert isinstance(items[0], NewsItem)
    assert items[0].source == "yahoo"
    assert items[0].title == "Apple stock surges"


def test_get_news_returns_empty_on_error():
    client = YahooNewsClient()
    with patch("yfinance.Ticker", side_effect=Exception("error")):
        items = client.get_news("AAPL")
    assert items == []
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/unit/test_yahoo_news_client.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement the client**

Create `backend/src/infrastructure/external/sentiment/yahoo_news_client.py`:

```python
"""Yahoo Finance news client (free, uses yfinance)"""
import logging
from datetime import datetime
from typing import List
import yfinance as yf
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from src.domain.entities.sentiment import NewsItem

logger = logging.getLogger(__name__)
_analyzer = SentimentIntensityAnalyzer()


class YahooNewsClient:
    def get_news(self, symbol: str, limit: int = 10) -> List[NewsItem]:
        """Fetch news from Yahoo Finance via yfinance (synchronous)."""
        try:
            ticker = yf.Ticker(symbol)
            articles = ticker.news or []
            items = []
            for article in articles[:limit]:
                title = article.get("title", "")
                score = _analyzer.polarity_scores(title)["compound"]
                published = datetime.fromtimestamp(
                    article.get("providerPublishTime", 0)
                )
                items.append(
                    NewsItem(
                        title=title,
                        url=article.get("link", ""),
                        source="yahoo",
                        sentiment_score=score,
                        published_at=published,
                    )
                )
            return items
        except Exception as e:
            logger.warning(f"Yahoo news fetch failed for {symbol}: {e}")
            return []
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/unit/test_yahoo_news_client.py -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/infrastructure/external/sentiment/yahoo_news_client.py backend/tests/unit/test_yahoo_news_client.py
git commit -m "feat: add Yahoo Finance news client"
```

---

## Task 6: News Aggregator

**Files:**
- Create: `backend/src/infrastructure/external/sentiment/news_aggregator.py`
- Create: `backend/tests/unit/test_news_aggregator.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_news_aggregator.py`:

```python
"""Tests for news aggregator"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from src.infrastructure.external.sentiment.news_aggregator import NewsAggregator
from src.domain.entities.sentiment import NewsItem, SentimentData


def _make_item(score: float, source: str = "test") -> NewsItem:
    return NewsItem(
        title="test headline",
        url="https://example.com",
        source=source,
        sentiment_score=score,
        published_at=datetime(2026, 4, 23),
    )


@pytest.mark.asyncio
async def test_aggregate_combines_sources_and_scores():
    aggregator = NewsAggregator(finnhub_api_key=None)

    with (
        patch.object(aggregator._yahoo, "get_news", return_value=[_make_item(0.8), _make_item(0.4)]),
        patch.object(aggregator._finnhub, "get_news", new_callable=AsyncMock, return_value=[_make_item(-0.2)]),
        patch.object(aggregator._fear_greed, "fetch", new_callable=AsyncMock, return_value=(60, "Greed")),
    ):
        result = await aggregator.aggregate("AAPL")

    assert isinstance(result, SentimentData)
    assert result.news_count == 3
    assert "yahoo" in result.sources
    assert result.fear_greed_value == 60
    # Avg of 0.8, 0.4, -0.2 = 0.333...
    assert abs(result.overall_score - 0.333) < 0.01


@pytest.mark.asyncio
async def test_aggregate_handles_all_sources_empty():
    aggregator = NewsAggregator(finnhub_api_key=None)

    with (
        patch.object(aggregator._yahoo, "get_news", return_value=[]),
        patch.object(aggregator._finnhub, "get_news", new_callable=AsyncMock, return_value=[]),
        patch.object(aggregator._fear_greed, "fetch", new_callable=AsyncMock, return_value=(50, "Neutral")),
    ):
        result = await aggregator.aggregate("AAPL")

    assert result.overall_score == 0.0
    assert result.news_count == 0
    assert result.label.value == "neutral"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/unit/test_news_aggregator.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement the aggregator**

Create `backend/src/infrastructure/external/sentiment/news_aggregator.py`:

```python
"""Aggregates news sentiment from multiple sources"""
import asyncio
import logging
from typing import List, Optional
from src.config import settings
from src.domain.entities.sentiment import NewsItem, SentimentData
from src.infrastructure.external.sentiment.finnhub_client import FinnhubClient
from src.infrastructure.external.sentiment.yahoo_news_client import YahooNewsClient
from src.infrastructure.external.sentiment.fear_greed_client import FearGreedClient

logger = logging.getLogger(__name__)


class NewsAggregator:
    def __init__(self, finnhub_api_key: Optional[str] = None):
        self._finnhub = FinnhubClient(api_key=finnhub_api_key or settings.FINNHUB_API_KEY)
        self._yahoo = YahooNewsClient()
        self._fear_greed = FearGreedClient()

    async def aggregate(self, symbol: str) -> SentimentData:
        """Aggregate sentiment from all available sources."""
        yahoo_task = asyncio.to_thread(self._yahoo.get_news, symbol, 10)
        finnhub_task = self._finnhub.get_news(symbol, 10)
        fear_greed_task = self._fear_greed.fetch()

        yahoo_items, finnhub_items, (fg_value, fg_label) = await asyncio.gather(
            yahoo_task, finnhub_task, fear_greed_task
        )

        all_items: List[NewsItem] = []
        sources = []

        if yahoo_items:
            all_items.extend(yahoo_items)
            sources.append("yahoo")
        if finnhub_items:
            all_items.extend(finnhub_items)
            sources.append("finnhub")

        if all_items:
            overall_score = sum(i.sentiment_score for i in all_items) / len(all_items)
        else:
            overall_score = 0.0

        # Top 5 headlines sorted by absolute sentiment magnitude
        top = sorted(all_items, key=lambda i: abs(i.sentiment_score), reverse=True)[:5]

        return SentimentData(
            symbol=symbol,
            overall_score=round(overall_score, 4),
            news_count=len(all_items),
            sources=sources,
            fear_greed_value=fg_value,
            fear_greed_label=fg_label,
            top_headlines=top,
        )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/unit/test_news_aggregator.py -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/infrastructure/external/sentiment/news_aggregator.py backend/tests/unit/test_news_aggregator.py
git commit -m "feat: add multi-source news aggregator"
```

---

## Task 7: GetSentimentUseCase with Redis Caching

**Files:**
- Create: `backend/src/application/use_cases/get_sentiment_use_case.py`
- Create: `backend/tests/unit/test_get_sentiment_use_case.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/unit/test_get_sentiment_use_case.py`:

```python
"""Tests for GetSentimentUseCase"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from src.application.use_cases.get_sentiment_use_case import GetSentimentUseCase
from src.domain.entities.sentiment import SentimentData, NewsItem


def _make_sentiment(symbol: str = "AAPL") -> SentimentData:
    return SentimentData(
        symbol=symbol,
        overall_score=0.3,
        news_count=5,
        sources=["yahoo"],
        fear_greed_value=55,
        fear_greed_label="Neutral",
        top_headlines=[],
    )


@pytest.mark.asyncio
async def test_execute_returns_fresh_data_when_cache_miss():
    mock_cache = AsyncMock()
    mock_cache.get.return_value = None

    mock_aggregator = AsyncMock()
    mock_aggregator.aggregate.return_value = _make_sentiment()

    use_case = GetSentimentUseCase(cache=mock_cache, aggregator=mock_aggregator)
    result = await use_case.execute("AAPL")

    assert result.symbol == "AAPL"
    mock_aggregator.aggregate.assert_called_once_with("AAPL")
    mock_cache.set.assert_called_once()


@pytest.mark.asyncio
async def test_execute_returns_cached_data_on_cache_hit():
    cached = _make_sentiment()
    mock_cache = AsyncMock()
    mock_cache.get.return_value = cached.to_dict()

    mock_aggregator = AsyncMock()

    use_case = GetSentimentUseCase(cache=mock_cache, aggregator=mock_aggregator)
    result = await use_case.execute("AAPL")

    assert result["symbol"] == "AAPL"
    mock_aggregator.aggregate.assert_not_called()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/unit/test_get_sentiment_use_case.py -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement the use case**

Create `backend/src/application/use_cases/get_sentiment_use_case.py`:

```python
"""Use case: get market sentiment for a symbol"""
import logging
from typing import Any, Dict, Optional
from src.config import settings
from src.domain.entities.sentiment import SentimentData
from src.infrastructure.external.sentiment.news_aggregator import NewsAggregator
from src.infrastructure.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class GetSentimentUseCase:
    def __init__(
        self,
        cache: Optional[RedisCache] = None,
        aggregator: Optional[NewsAggregator] = None,
    ):
        self._cache = cache
        self._aggregator = aggregator or NewsAggregator()

    async def execute(self, symbol: str) -> Any:
        """
        Return sentiment dict (cache hit) or SentimentData (cache miss).
        Callers should handle both types or call .to_dict() when needed.
        """
        cache_key = f"sentiment:{symbol.upper()}"

        if self._cache:
            cached = await self._cache.get(cache_key)
            if cached:
                logger.debug(f"Sentiment cache hit for {symbol}")
                return cached

        data: SentimentData = await self._aggregator.aggregate(symbol.upper())

        if self._cache:
            await self._cache.set(cache_key, data.to_dict(), ttl=settings.SENTIMENT_CACHE_TTL)

        return data
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/unit/test_get_sentiment_use_case.py -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/application/use_cases/get_sentiment_use_case.py backend/tests/unit/test_get_sentiment_use_case.py
git commit -m "feat: add GetSentimentUseCase with Redis caching"
```

---

## Task 8: Sentiment API Endpoint

**Files:**
- Create: `backend/src/presentation/api/sentiment.py`
- Modify: `backend/src/presentation/api/__init__.py`

- [ ] **Step 1: Create the endpoint**

Create `backend/src/presentation/api/sentiment.py`:

```python
"""Sentiment analysis endpoints"""
from fastapi import APIRouter, HTTPException, status
from src.application.use_cases.get_sentiment_use_case import GetSentimentUseCase
from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.external.sentiment.news_aggregator import NewsAggregator
from src.domain.entities.sentiment import SentimentData

router = APIRouter()


@router.get("/{symbol}", status_code=status.HTTP_200_OK)
async def get_sentiment(symbol: str):
    """Get market sentiment for a stock symbol.

    Returns overall sentiment score (-1 bearish to +1 bullish),
    top news headlines with sentiment badges, and CNN Fear & Greed index.
    Results are cached for 15 minutes.
    """
    use_case = GetSentimentUseCase(cache=cache, aggregator=NewsAggregator())
    result = await use_case.execute(symbol.upper())

    if isinstance(result, SentimentData):
        return result.to_dict()
    return result
```

- [ ] **Step 2: Register the router in `__init__.py`**

In `backend/src/presentation/api/__init__.py`, add after the last import:

```python
from .sentiment import router as sentiment_router
```

And after the last `router.include_router(...)` call:

```python
router.include_router(sentiment_router, prefix="/sentiment", tags=["Sentiment"])
```

- [ ] **Step 3: Verify the endpoint registers**

```bash
cd backend && python -c "from src.presentation.api import router; routes = [r.path for r in router.routes]; print([r for r in routes if 'sentiment' in r])"
```

Expected: `['/sentiment/{symbol}']`

- [ ] **Step 4: Commit**

```bash
git add backend/src/presentation/api/sentiment.py backend/src/presentation/api/__init__.py
git commit -m "feat: add GET /api/v1/sentiment/{symbol} endpoint"
```

---

## Task 9: Inject Sentiment into LLM Analysis Prompt

**Files:**
- Modify: `backend/src/application/use_cases/analyze_stock_use_case.py`

- [ ] **Step 1: Modify `_enhance_prompt_with_profile` to accept sentiment**

In `backend/src/application/use_cases/analyze_stock_use_case.py`, replace the `_enhance_prompt_with_profile` method (lines ~176–213) with:

```python
    def _enhance_prompt_with_profile(
        self,
        base_prompt: str,
        risk_profile: Dict[str, Any],
        stock: Any,
        sentiment_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Enhance prompt with user risk profile and optional sentiment context."""
        profile_parts = []

        if risk_profile.get("risk_tolerance"):
            profile_parts.append(f"User's risk tolerance: {risk_profile['risk_tolerance']}")

        if risk_profile.get("investment_horizon"):
            profile_parts.append(f"Investment horizon: {risk_profile['investment_horizon']}")

        if risk_profile.get("preferred_sectors"):
            sectors = risk_profile["preferred_sectors"]
            if sectors:
                profile_parts.append(f"User prefers these sectors: {sectors}")
                if stock.sector and stock.sector in sectors:
                    profile_parts.append(
                        f"NOTE: This stock ({stock.symbol}) is in user's preferred sector ({stock.sector})"
                    )

        if risk_profile.get("esg_preference"):
            profile_parts.append(
                "User has ESG (Environmental, Social, Governance) preferences - consider ESG factors in analysis"
            )

        if risk_profile.get("dividend_preference"):
            profile_parts.append(
                "User prefers dividend-paying stocks - emphasize dividend analysis if applicable"
            )

        if risk_profile.get("max_loss_tolerance"):
            profile_parts.append(
                f"User's maximum acceptable loss: {risk_profile['max_loss_tolerance']:.2f}% - "
                "ensure risk assessment respects this limit"
            )

        sentiment_parts = []
        if sentiment_data:
            score = sentiment_data.get("overall_score", 0)
            label = sentiment_data.get("label", "neutral")
            news_count = sentiment_data.get("news_count", 0)
            fg = sentiment_data.get("fear_greed_index", {})
            sentiment_parts.append(
                f"Current market sentiment for {stock.symbol}: {label.upper()} "
                f"(score: {score:+.2f}, based on {news_count} news articles)"
            )
            if fg:
                sentiment_parts.append(
                    f"CNN Fear & Greed Index: {fg.get('value', 50)} — {fg.get('label', 'Neutral')}"
                )
            headlines = sentiment_data.get("top_headlines", [])[:3]
            if headlines:
                sentiment_parts.append("Recent headlines:")
                for h in headlines:
                    sentiment_parts.append(f"  - [{h.get('sentiment', '').upper()}] {h.get('title', '')}")

        result = base_prompt
        if profile_parts:
            result += "\n\nUSER PROFILE CONTEXT (personalize analysis based on this):\n"
            result += "\n".join(profile_parts)
            result += "\n\nPlease tailor your analysis and recommendations to match the user's risk profile."

        if sentiment_parts:
            result += "\n\nCURRENT MARKET SENTIMENT (incorporate into your analysis):\n"
            result += "\n".join(sentiment_parts)

        return result
```

- [ ] **Step 2: Fetch and pass sentiment in `_process_analysis_with_provider`**

In the same file, find the block that calls `self._enhance_prompt_with_profile` (around line 110–115) and replace it:

```python
            # Get sentiment data
            sentiment_context = None
            try:
                from src.application.use_cases.get_sentiment_use_case import GetSentimentUseCase
                from src.infrastructure.external.sentiment.news_aggregator import NewsAggregator
                from src.infrastructure.cache.redis_cache import cache
                from src.domain.entities.sentiment import SentimentData

                sentiment_use_case = GetSentimentUseCase(cache=cache, aggregator=NewsAggregator())
                sentiment_result = await sentiment_use_case.execute(stock.symbol)
                if isinstance(sentiment_result, SentimentData):
                    sentiment_context = sentiment_result.to_dict()
                else:
                    sentiment_context = sentiment_result
            except Exception as e:
                logger.warning(f"Could not fetch sentiment for {stock.symbol}: {e}")

            # Enhance prompt with risk profile and sentiment
            enhanced_prompt = analysis.prompt
            if risk_profile_context:
                enhanced_prompt = self._enhance_prompt_with_profile(
                    analysis.prompt, risk_profile_context, stock, sentiment_data=sentiment_context
                )
            elif sentiment_context:
                enhanced_prompt = self._enhance_prompt_with_profile(
                    analysis.prompt, {}, stock, sentiment_data=sentiment_context
                )
```

- [ ] **Step 3: Verify the file still imports cleanly**

```bash
cd backend && python -c "from src.application.use_cases.analyze_stock_use_case import AnalyzeStockUseCase; print('OK')"
```

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add backend/src/application/use_cases/analyze_stock_use_case.py
git commit -m "feat: inject sentiment context into LLM analysis prompts"
```

---

## Task 10: Frontend TypeScript Types + Repository

**Files:**
- Create: `frontend/src/domain/entities/Sentiment.ts`
- Create: `frontend/src/infrastructure/repositories/SentimentRepository.ts`

- [ ] **Step 1: Create TypeScript types**

Create `frontend/src/domain/entities/Sentiment.ts`:

```typescript
export type SentimentLabel = 'bearish' | 'neutral' | 'bullish';

export interface NewsHeadline {
  title: string;
  url: string;
  sentiment: SentimentLabel;
  score: number;
  source: string;
  published_at: string;
}

export interface FearGreedIndex {
  value: number;
  label: string;
}

export interface SentimentData {
  symbol: string;
  overall_score: number;
  label: SentimentLabel;
  news_count: number;
  sources: string[];
  fear_greed_index: FearGreedIndex;
  top_headlines: NewsHeadline[];
  updated_at: string;
}
```

- [ ] **Step 2: Create the repository**

Create `frontend/src/infrastructure/repositories/SentimentRepository.ts`:

```typescript
import { ApiClient } from '../clients/ApiClient';
import { SentimentData } from '../../domain/entities/Sentiment';

export class SentimentRepository {
  constructor(private apiClient: ApiClient) {}

  async getSentiment(symbol: string): Promise<SentimentData> {
    const response = await this.apiClient.get<SentimentData>(
      `/sentiment/${symbol.toUpperCase()}`
    );
    return response.data;
  }
}
```

- [ ] **Step 3: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | head -20
```

Expected: No errors related to the new files

- [ ] **Step 4: Commit**

```bash
git add frontend/src/domain/entities/Sentiment.ts frontend/src/infrastructure/repositories/SentimentRepository.ts
git commit -m "feat: add Sentiment TypeScript types and repository"
```

---

## Task 11: SentimentGauge Component

**Files:**
- Create: `frontend/src/presentation/components/sentiment/SentimentGauge.tsx`

- [ ] **Step 1: Create the component**

Create `frontend/src/presentation/components/sentiment/SentimentGauge.tsx`:

```typescript
import React from 'react';
import { SentimentLabel } from '../../../domain/entities/Sentiment';

interface SentimentGaugeProps {
  score: number; // -1 to +1
  label: SentimentLabel;
  size?: number;
}

const LABEL_CONFIG: Record<SentimentLabel, { color: string; text: string }> = {
  bearish: { color: '#ef4444', text: 'Bearish' },
  neutral: { color: '#f59e0b', text: 'Neutral' },
  bullish: { color: '#22c55e', text: 'Bullish' },
};

export function SentimentGauge({ score, label, size = 120 }: SentimentGaugeProps) {
  const config = LABEL_CONFIG[label];
  // Map -1..+1 to 0..180 degrees for the arc
  const degrees = ((score + 1) / 2) * 180;
  const radius = (size / 2) * 0.8;
  const cx = size / 2;
  const cy = size / 2;

  // Arc path: half circle from left to right
  const toRad = (deg: number) => (deg - 180) * (Math.PI / 180);
  const needleX = cx + radius * Math.cos(toRad(degrees));
  const needleY = cy + radius * Math.sin(toRad(degrees));

  return (
    <div className="flex flex-col items-center gap-1">
      <svg width={size} height={size / 2 + 20} viewBox={`0 0 ${size} ${size / 2 + 20}`}>
        {/* Background arc */}
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
          fill="none"
          stroke="#374151"
          strokeWidth="10"
          strokeLinecap="round"
        />
        {/* Colored arc up to score */}
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${needleX} ${needleY}`}
          fill="none"
          stroke={config.color}
          strokeWidth="10"
          strokeLinecap="round"
        />
        {/* Needle dot */}
        <circle cx={needleX} cy={needleY} r="5" fill={config.color} />
        {/* Score text */}
        <text
          x={cx}
          y={cy + 16}
          textAnchor="middle"
          className="text-sm font-bold"
          fill={config.color}
          fontSize="14"
          fontWeight="bold"
        >
          {score >= 0 ? '+' : ''}{score.toFixed(2)}
        </text>
      </svg>
      <span
        className="text-xs font-semibold uppercase tracking-wider px-2 py-0.5 rounded"
        style={{ color: config.color, backgroundColor: `${config.color}20` }}
      >
        {config.text}
      </span>
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | grep "SentimentGauge"
```

Expected: No output (no errors)

- [ ] **Step 3: Commit**

```bash
git add frontend/src/presentation/components/sentiment/SentimentGauge.tsx
git commit -m "feat: add SentimentGauge arc visualization component"
```

---

## Task 12: FearGreedWidget + NewsHeadlines Components

**Files:**
- Create: `frontend/src/presentation/components/sentiment/FearGreedWidget.tsx`
- Create: `frontend/src/presentation/components/sentiment/NewsHeadlines.tsx`

- [ ] **Step 1: Create FearGreedWidget**

Create `frontend/src/presentation/components/sentiment/FearGreedWidget.tsx`:

```typescript
import React from 'react';
import { FearGreedIndex } from '../../../domain/entities/Sentiment';

interface FearGreedWidgetProps {
  data: FearGreedIndex;
}

function getColor(value: number): string {
  if (value <= 25) return '#ef4444';  // Extreme Fear
  if (value <= 45) return '#f97316';  // Fear
  if (value <= 55) return '#f59e0b';  // Neutral
  if (value <= 75) return '#84cc16';  // Greed
  return '#22c55e';                   // Extreme Greed
}

export function FearGreedWidget({ data }: FearGreedWidgetProps) {
  const color = getColor(data.value);
  const pct = data.value;

  return (
    <div className="bg-gray-800 rounded-lg p-4 flex flex-col gap-2">
      <div className="text-xs text-gray-400 uppercase tracking-wide">Fear & Greed</div>
      <div className="flex items-center gap-3">
        <div
          className="text-3xl font-bold"
          style={{ color }}
        >
          {data.value}
        </div>
        <div>
          <div className="text-sm font-medium" style={{ color }}>{data.label}</div>
          <div className="w-24 h-2 bg-gray-700 rounded-full mt-1">
            <div
              className="h-2 rounded-full transition-all"
              style={{ width: `${pct}%`, backgroundColor: color }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Create NewsHeadlines**

Create `frontend/src/presentation/components/sentiment/NewsHeadlines.tsx`:

```typescript
import React from 'react';
import { NewsHeadline, SentimentLabel } from '../../../domain/entities/Sentiment';

interface NewsHeadlinesProps {
  headlines: NewsHeadline[];
}

const BADGE_STYLE: Record<SentimentLabel, string> = {
  bullish: 'bg-green-900 text-green-300',
  bearish: 'bg-red-900 text-red-300',
  neutral: 'bg-yellow-900 text-yellow-300',
};

export function NewsHeadlines({ headlines }: NewsHeadlinesProps) {
  if (headlines.length === 0) {
    return (
      <div className="text-sm text-gray-500 py-2">No recent news available.</div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {headlines.map((h, i) => (
        <a
          key={i}
          href={h.url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-start gap-2 p-2 rounded hover:bg-gray-700 transition-colors"
        >
          <span
            className={`text-xs font-semibold uppercase px-1.5 py-0.5 rounded shrink-0 mt-0.5 ${BADGE_STYLE[h.sentiment]}`}
          >
            {h.sentiment}
          </span>
          <span className="text-sm text-gray-200 leading-snug line-clamp-2">{h.title}</span>
        </a>
      ))}
    </div>
  );
}
```

- [ ] **Step 3: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | grep -E "FearGreed|NewsHeadlines"
```

Expected: No output

- [ ] **Step 4: Commit**

```bash
git add frontend/src/presentation/components/sentiment/FearGreedWidget.tsx frontend/src/presentation/components/sentiment/NewsHeadlines.tsx
git commit -m "feat: add FearGreedWidget and NewsHeadlines components"
```

---

## Task 13: SentimentSummaryCard (Composite Component)

**Files:**
- Create: `frontend/src/presentation/components/sentiment/SentimentSummaryCard.tsx`

- [ ] **Step 1: Create the composite card**

Create `frontend/src/presentation/components/sentiment/SentimentSummaryCard.tsx`:

```typescript
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { SentimentGauge } from './SentimentGauge';
import { FearGreedWidget } from './FearGreedWidget';
import { NewsHeadlines } from './NewsHeadlines';
import { SentimentData } from '../../../domain/entities/Sentiment';
import { ApiClient } from '../../../infrastructure/clients/ApiClient';
import { SentimentRepository } from '../../../infrastructure/repositories/SentimentRepository';

interface SentimentSummaryCardProps {
  symbol: string;
}

// Follow project pattern: instantiate AuthService + ApiClient (see watchlist.tsx)
import { AuthService } from '../../../infrastructure/services/AuthService';
const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService
);
const sentimentRepo = new SentimentRepository(apiClient);

export function SentimentSummaryCard({ symbol }: SentimentSummaryCardProps) {
  const { data, isLoading, isError } = useQuery<SentimentData>({
    queryKey: ['sentiment', symbol],
    queryFn: () => sentimentRepo.getSentiment(symbol),
    staleTime: 15 * 60 * 1000, // 15 minutes — matches backend cache TTL
    retry: 1,
  });

  if (isLoading) {
    return (
      <div className="bg-gray-800 rounded-xl p-5 animate-pulse">
        <div className="h-4 bg-gray-700 rounded w-1/3 mb-4" />
        <div className="h-24 bg-gray-700 rounded" />
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="bg-gray-800 rounded-xl p-5 text-sm text-gray-500">
        Sentiment data unavailable.
      </div>
    );
  }

  return (
    <div className="bg-gray-800 rounded-xl p-5">
      <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-4">
        Market Sentiment
      </h3>
      <div className="flex flex-col gap-4">
        <div className="flex items-center gap-6">
          <SentimentGauge score={data.overall_score} label={data.label} />
          <FearGreedWidget data={data.fear_greed_index} />
        </div>
        <div>
          <div className="text-xs text-gray-400 mb-2">
            Based on {data.news_count} articles from {data.sources.join(', ')}
          </div>
          <NewsHeadlines headlines={data.top_headlines} />
        </div>
        <div className="text-xs text-gray-600">
          Updated {new Date(data.updated_at).toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | grep "SentimentSummaryCard"
```

Expected: No output

- [ ] **Step 3: Commit**

```bash
git add frontend/src/presentation/components/sentiment/SentimentSummaryCard.tsx
git commit -m "feat: add SentimentSummaryCard composite component"
```

---

## Task 14: Wire SentimentSummaryCard into Stock Detail Page

**Files:**
- Modify: `frontend/src/presentation/pages/stocks/[symbol].tsx`

- [ ] **Step 1: Read the current stock detail page to find the insertion point**

```bash
head -40 frontend/src/presentation/pages/stocks/[symbol].tsx
```

- [ ] **Step 2: Add the import at the top of the file**

In `frontend/src/presentation/pages/stocks/[symbol].tsx`, add this import after the existing imports:

```typescript
import { SentimentSummaryCard } from '../components/sentiment/SentimentSummaryCard';
```

- [ ] **Step 3: Add the component in the JSX**

Find the section after the stock price/chart area in the JSX (look for the closing `</div>` of the price section) and add:

```tsx
{/* Market Sentiment */}
<div className="mt-6">
  <SentimentSummaryCard symbol={symbol} />
</div>
```

Where `symbol` is the route parameter already available in that component (typically from `router.query.symbol` or `useRouter()`).

- [ ] **Step 4: Verify TypeScript compiles**

```bash
cd frontend && npx tsc --noEmit 2>&1 | head -20
```

Expected: No new errors

- [ ] **Step 5: Commit**

```bash
git add "frontend/src/presentation/pages/stocks/[symbol].tsx"
git commit -m "feat: add SentimentSummaryCard to stock detail page"
```

---

## Task 15: End-to-End Verification

- [ ] **Step 1: Start backend (ensure Redis is running)**

```bash
cd backend && uvicorn src.main:app --reload --port 8000
```

- [ ] **Step 2: Test sentiment endpoint**

```bash
curl -s http://localhost:8000/api/v1/sentiment/AAPL | python3 -m json.tool
```

Expected output (structure):
```json
{
  "symbol": "AAPL",
  "overall_score": 0.15,
  "label": "neutral",
  "news_count": 8,
  "sources": ["yahoo", "finnhub"],
  "fear_greed_index": { "value": 42, "label": "Fear" },
  "top_headlines": [...],
  "updated_at": "..."
}
```

- [ ] **Step 3: Test second call hits cache (should be faster)**

```bash
time curl -s http://localhost:8000/api/v1/sentiment/AAPL > /dev/null
```

Expected: Second call completes in <100ms (cache hit)

- [ ] **Step 4: Create an analysis and verify sentiment appears in result**

Via the frontend or:
```bash
curl -s -X POST http://localhost:8000/api/v1/analysis \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"AAPL","analysis_type":"comprehensive","provider":"gemini"}' \
  | python3 -m json.tool | grep -i sentiment
```

Expected: The analysis result or prompt references "market sentiment"

- [ ] **Step 5: Start frontend and verify stock page**

```bash
cd frontend && npm run dev
```

Navigate to `http://localhost:3000/stocks/AAPL` — the **Market Sentiment** card should appear below the price section with gauge, fear/greed widget, and news headlines.

- [ ] **Step 6: Run all backend tests**

```bash
cd backend && python -m pytest tests/unit/ -v
```

Expected: All tests PASS

- [ ] **Step 7: Final commit**

```bash
git add -A
git commit -m "feat: Phase 1 complete — sentiment analysis fully integrated"
```
