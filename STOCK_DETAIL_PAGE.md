# Stock Detail Page - Tasarım ve Implementasyon

## 🎯 Özellikler

Kullanıcı bir hisse arattığında, o hissenin **tüm bilgilerini aynı sayfada** görebilir:

1. **Real-time Stock Data**
   - Güncel fiyat (anlık güncellenir)
   - 24 saatlik değişim (fiyat ve yüzde)
   - Volume, High, Low, Open, Close
   - Historical price chart

2. **Latest Analysis**
   - En güncel analiz sonuçları
   - Confidence score
   - Analysis type
   - Tam analiz detayları

3. **Latest Recommendation**
   - En güncel öneri
   - Recommendation type (BUY/SELL/HOLD)
   - Score (0-100)
   - Reasoning (neden bu öneri)

4. **History**
   - Tüm analizler listesi
   - Tüm recommendation'lar listesi
   - Historical price data

## 📡 API Endpoints

### GET Stock Detail
```bash
GET /api/v1/stocks/{symbol}/detail

Query Parameters:
- include_analysis: bool (default: true)
- include_recommendation: bool (default: true)
- include_history: bool (default: true)
- history_period: str (1d, 5d, 1mo, 3mo, 6mo, 1y)

Response:
{
  "stock": {...},
  "current_price": {...},
  "price_change_24h": -2.5,
  "price_change_percent_24h": -1.5,
  "latest_analysis": {...},
  "latest_recommendation": {...},
  "all_analyses": [...],
  "all_recommendations": [...],
  "historical_prices": [...],
  "market_data": {...},
  "updated_at": "2024-01-01T12:00:00Z"
}
```

### WebSocket Stream
```bash
WS /api/v1/stocks/{symbol}/detail/stream?token={jwt}

Message Types:
- price_update: Real-time price updates
- analysis_update: New analysis completed
- recommendation_update: New recommendation generated
```

## 🎨 Frontend Sayfa Tasarımı

### Layout Structure

```
Stock Detail Page
├── Header
│   ├── Stock Symbol & Name
│   ├── Exchange Badge
│   └── Sector/Industry Tags
├── Real-time Price Section
│   ├── Current Price (Large, Bold)
│   ├── 24h Change (Green/Red indicator)
│   ├── Volume, High, Low
│   └── Real-time indicator (pulsing dot)
├── Price Chart
│   ├── Historical price line chart
│   ├── Period selector (1d, 5d, 1mo, 3mo, 6mo, 1y)
│   └── Interactive tooltips
├── Latest Analysis Card
│   ├── Analysis Type Badge
│   ├── Confidence Score (Progress bar)
│   ├── Key Findings (Summary)
│   ├── Full Analysis (Expandable)
│   └── "Run New Analysis" Button
├── Latest Recommendation Card
│   ├── Recommendation Type (BUY/SELL/HOLD) - Large Badge
│   ├── Score (0-100) with visual indicator
│   ├── Reasoning (Full text)
│   ├── Confidence Level
│   └── "View All Recommendations" Link
├── Analysis History
│   ├── List of all analyses
│   ├── Filter by type
│   └── Expand to see details
└── Recommendation History
    ├── List of all recommendations
    ├── Sort by score/date
    └── Expand to see details
```

### Component Structure

#### 1. StockDetailPage Component
```typescript
interface StockDetailPageProps {
  symbol: string;
}

export default function StockDetailPage({ symbol }: StockDetailPageProps) {
  const { data, isLoading, error } = useStockDetail(symbol);
  const { messages } = useStockDetailStream(symbol);
  
  // Real-time updates
  useEffect(() => {
    if (messages.type === 'price_update') {
      updatePrice(messages.data);
    } else if (messages.type === 'analysis_update') {
      updateAnalysis(messages.data);
    } else if (messages.type === 'recommendation_update') {
      updateRecommendation(messages.data);
    }
  }, [messages]);
  
  return (
    <div className="stock-detail-page">
      <StockHeader stock={data.stock} />
      <RealTimePriceSection 
        price={data.current_price}
        change24h={data.price_change_24h}
        changePercent24h={data.price_change_percent_24h}
      />
      <PriceChart data={data.historical_prices} />
      <LatestAnalysisCard analysis={data.latest_analysis} />
      <LatestRecommendationCard recommendation={data.latest_recommendation} />
      <AnalysisHistory analyses={data.all_analyses} />
      <RecommendationHistory recommendations={data.all_recommendations} />
    </div>
  );
}
```

#### 2. RealTimePriceSection Component
```typescript
interface RealTimePriceSectionProps {
  price: StockPriceResponse;
  change24h: Decimal;
  changePercent24h: Decimal;
}

export function RealTimePriceSection({ price, change24h, changePercent24h }) {
  const isPositive = change24h >= 0;
  
  return (
    <div className="price-section">
      <div className="current-price">
        <span className="price-value">${price.price}</span>
        <span className={`change ${isPositive ? 'positive' : 'negative'}`}>
          {isPositive ? '+' : ''}{change24h} ({changePercent24h}%)
        </span>
        <span className="realtime-indicator">● Live</span>
      </div>
      <div className="price-details">
        <div>Volume: {price.volume.toLocaleString()}</div>
        <div>High: ${price.high_price}</div>
        <div>Low: ${price.low_price}</div>
        <div>Open: ${price.open_price}</div>
      </div>
    </div>
  );
}
```

#### 3. LatestAnalysisCard Component
```typescript
interface LatestAnalysisCardProps {
  analysis: AnalysisResponse | null;
}

export function LatestAnalysisCard({ analysis }) {
  if (!analysis) {
    return (
      <Card>
        <h3>No Analysis Yet</h3>
        <Button onClick={triggerAnalysis}>Run Analysis</Button>
      </Card>
    );
  }
  
  return (
    <Card>
      <div className="analysis-header">
        <Badge type={analysis.analysis_type} />
        <ConfidenceBar value={analysis.confidence * 100} />
      </div>
      <AnalysisSummary result={analysis.result} />
      <ExpandableSection>
        <FullAnalysis result={analysis.result} />
      </ExpandableSection>
      <Button onClick={runNewAnalysis}>Run New Analysis</Button>
    </Card>
  );
}
```

#### 4. LatestRecommendationCard Component
```typescript
interface LatestRecommendationCardProps {
  recommendation: RecommendationResponse | null;
}

export function LatestRecommendationCard({ recommendation }) {
  if (!recommendation) {
    return (
      <Card>
        <h3>No Recommendation Yet</h3>
        <p>Run an analysis to get a recommendation</p>
      </Card>
    );
  }
  
  const recommendationColors = {
    'strong_buy': 'green',
    'buy': 'light-green',
    'hold': 'yellow',
    'sell': 'orange',
    'strong_sell': 'red',
  };
  
  return (
    <Card className={`recommendation-${recommendation.recommendation_type}`}>
      <div className="recommendation-header">
        <Badge 
          type={recommendation.recommendation_type}
          color={recommendationColors[recommendation.recommendation_type]}
          size="large"
        />
        <ScoreIndicator score={recommendation.score} />
      </div>
      <div className="reasoning">
        <h4>Reasoning:</h4>
        <p>{recommendation.reasoning}</p>
      </div>
      <div className="confidence">
        Confidence: {(recommendation.confidence * 100).toFixed(1)}%
      </div>
    </Card>
  );
}
```

#### 5. PriceChart Component
```typescript
interface PriceChartProps {
  data: HistoricalPrice[];
  period: string;
  onPeriodChange: (period: string) => void;
}

export function PriceChart({ data, period, onPeriodChange }) {
  return (
    <Card>
      <div className="chart-header">
        <h3>Price History</h3>
        <PeriodSelector 
          value={period}
          onChange={onPeriodChange}
          options={['1d', '5d', '1mo', '3mo', '6mo', '1y']}
        />
      </div>
      <LineChart data={data} />
    </Card>
  );
}
```

### Real-time Updates

#### WebSocket Hook
```typescript
function useStockDetailStream(symbol: string) {
  const [messages, setMessages] = useState([]);
  const ws = useRef<WebSocket | null>(null);
  
  useEffect(() => {
    const token = getAuthToken();
    ws.current = new WebSocket(
      `ws://localhost:8000/api/v1/stocks/${symbol}/detail/stream?token=${token}`
    );
    
    ws.current.onmessage = (event) => {
      const message = JSON.parse(event.data);
      setMessages(prev => [...prev, message]);
      
      // Update UI based on message type
      if (message.type === 'price_update') {
        // Update price in real-time
        updatePriceDisplay(message.data);
      }
    };
    
    return () => {
      ws.current?.close();
    };
  }, [symbol]);
  
  return { messages };
}
```

### User Flow

1. **User searches for stock** → `/stocks/search?q=AAPL`
2. **User clicks on stock** → `/stocks/AAPL/detail`
3. **Page loads** → GET `/api/v1/stocks/AAPL/detail`
4. **WebSocket connects** → Real-time updates start
5. **Price updates** → UI updates automatically
6. **New analysis** → Analysis card updates
7. **New recommendation** → Recommendation card updates

### Actions Available

- **Run Analysis**: Trigger new analysis with selected provider
- **View All Analyses**: Expand to see analysis history
- **View All Recommendations**: Expand to see recommendation history
- **Change Chart Period**: Update historical data period
- **Add to Watchlist**: Add stock to user's watchlist

## 🎯 API Response Example

```json
{
  "stock": {
    "id": 1,
    "symbol": "AAPL",
    "name": "Apple Inc.",
    "exchange": "NASDAQ",
    "sector": "Technology",
    "industry": "Consumer Electronics"
  },
  "current_price": {
    "stock_id": 1,
    "price": 150.25,
    "volume": 50000000,
    "timestamp": "2024-01-01T12:00:00Z",
    "open_price": 149.50,
    "high_price": 151.00,
    "low_price": 149.00,
    "close_price": 150.25
  },
  "price_change_24h": -2.50,
  "price_change_percent_24h": -1.64,
  "latest_analysis": {
    "id": 123,
    "stock_id": 1,
    "user_id": 1,
    "analysis_type": "comprehensive",
    "status": "completed",
    "result": {
      "technical": {...},
      "fundamental": {...},
      "sentiment": {...},
      "overall_score": 75,
      "recommendation": "buy"
    },
    "confidence": 0.85,
    "created_at": "2024-01-01T10:00:00Z",
    "completed_at": "2024-01-01T10:05:00Z"
  },
  "latest_recommendation": {
    "id": 456,
    "stock_id": 1,
    "recommendation_type": "buy",
    "score": 75.5,
    "reasoning": "Strong fundamentals, positive sentiment, uptrend...",
    "confidence": 0.85,
    "created_at": "2024-01-01T10:05:00Z"
  },
  "all_analyses": [...],
  "all_recommendations": [...],
  "historical_prices": [
    {
      "timestamp": "2024-01-01T09:00:00Z",
      "price": 149.50,
      "volume": 45000000
    },
    ...
  ],
  "market_data": {
    "volume": 50000000,
    "market_cap": null,
    "pe_ratio": null
  },
  "updated_at": "2024-01-01T12:00:00Z"
}
```

## 🔄 Real-time Update Flow

```
User on Stock Detail Page
    ↓
WebSocket connected
    ↓
Initial data loaded
    ↓
Real-time updates:
- Price changes (every 1 min)
- New analysis completed → Analysis card updates
- New recommendation → Recommendation card updates
    ↓
UI updates automatically
```

## 🎨 UI/UX Best Practices

1. **Visual Indicators**
   - Green/Red for price changes
   - Pulsing dot for "Live" indicator
   - Loading states for async operations
   - Skeleton loaders while fetching

2. **Responsive Design**
   - Mobile-friendly layout
   - Collapsible sections
   - Touch-friendly buttons

3. **Performance**
   - Lazy load historical data
   - Virtual scrolling for long lists
   - Debounce chart updates

4. **Accessibility**
   - ARIA labels
   - Keyboard navigation
   - Screen reader support

