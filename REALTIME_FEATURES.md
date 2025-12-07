# Real-time Features Documentation

## 🚀 Real-time Stock Data Analytics

### Özellikler

1. **Periyodik Stock Price Updates**
   - Her 1 dakikada bir tracked stock'ların fiyatları güncellenir
   - Yahoo Finance API'den gerçek zamanlı veri çekilir
   - Cache'lenir (1 dakika TTL)
   - Kafka'ya event publish edilir
   - WebSocket ile tüm bağlı kullanıcılara broadcast edilir

2. **Real-time Dashboard**
   - Kullanıcı dashboard'a girdiğinde en güncel veriler gösterilir
   - WebSocket stream ile sürekli güncellemeler alınır
   - Widget'lar otomatik refresh edilir
   - Analizler, recommendation'lar, schedule'lar real-time gösterilir

3. **Widget Real-time Updates**
   - Her widget type için özel data aggregation
   - Stock price widget'ları: Her 1 dakikada güncellenir
   - Analysis summary: Yeni analiz tamamlandığında güncellenir
   - Recommendations: Yeni recommendation oluşturulduğunda güncellenir

## 📡 Real-time Data Flow

### Stock Price Update Flow
```
Yahoo Finance API
    ↓
RealTimeStockService (periyodik fetch)
    ↓
Database (stock_prices table)
    ↓
Redis Cache (1 min TTL)
    ↓
Kafka Event (stock-updates topic)
    ↓
WebSocket Broadcast (tüm kullanıcılar)
```

### Analysis Completion Flow
```
Analysis Completed
    ↓
Kafka Event (analysis-completed)
    ↓
Recommendation Engine (otomatik recommendation oluştur)
    ↓
WebSocket Notification (kullanıcıya)
    ↓
Dashboard Widget Update
```

### Dashboard Real-time Stream
```
User connects to /dashboard/realtime/stream
    ↓
Initial data sent (latest analyses, recommendations, widgets)
    ↓
Background updates every 30 seconds
    ↓
Stock price updates (real-time via WebSocket)
    ↓
Analysis completion notifications
    ↓
Recommendation updates
```

## 🔌 API Endpoints

### Real-time Dashboard
```bash
# Get current dashboard data
GET /api/v1/dashboard/realtime

# WebSocket stream for continuous updates
WS /api/v1/dashboard/realtime/stream?token={jwt}
```

### WebSocket Message Types

#### Client → Server
```json
{
  "type": "subscribe",
  "symbols": ["AAPL", "TSLA"]
}
```

#### Server → Client
```json
// Stock update
{
  "type": "stock_update",
  "symbol": "AAPL",
  "data": {
    "price": 150.25,
    "volume": 1000000,
    "timestamp": "2024-01-01T12:00:00Z"
  }
}

// Analysis complete
{
  "type": "analysis_complete",
  "analysis_id": 123,
  "result": {...}
}

// Dashboard update
{
  "type": "dashboard_update",
  "data": {
    "latest_analyses": [...],
    "latest_recommendations": [...],
    "widgets": {...},
    "watched_stocks": [...]
  }
}

// Notification
{
  "type": "notification",
  "notification_type": "analysis_complete",
  "message": "Your analysis for AAPL is ready"
}
```

## 🎯 Kullanım Senaryoları

### Senaryo 1: Dashboard'a Giriş
1. Kullanıcı dashboard'a girer
2. `GET /api/v1/dashboard/realtime` çağrılır
3. En güncel veriler döner:
   - Latest 5 analyses
   - Top 5 recommendations
   - Active schedules
   - Widget data (real-time)
   - Watched stocks with prices

### Senaryo 2: Real-time Stream
1. Kullanıcı WebSocket bağlantısı açar
2. Initial dashboard data gönderilir
3. Her 30 saniyede bir güncelleme gönderilir
4. Stock price değişiklikleri anında gönderilir
5. Yeni analiz/recommendation oluşturulduğunda bildirim gönderilir

### Senaryo 3: Widget Updates
1. Widget'lar kendi refresh interval'larına göre güncellenir
2. Stock price widget: 1 dakika
3. Analysis summary: Yeni analiz olduğunda
4. Recommendations: Yeni recommendation olduğunda
5. Market trends: 5 dakika

## 🔄 Automatic Recommendation Generation

Analiz tamamlandığında otomatik olarak:
1. Recommendation engine çalışır
2. Analysis result'ı analiz eder
3. Stock price ve historical data kullanır
4. Recommendation type belirlenir (BUY/SELL/HOLD)
5. Score ve reasoning hesaplanır
6. Database'e kaydedilir
7. WebSocket ile kullanıcıya bildirilir
8. Dashboard widget'ları güncellenir

## 📊 Performance

- **Cache Strategy**: 
  - Stock prices: 1 min
  - Dashboard data: 30 sec
  - Widget data: Widget type'a göre (1-5 min)

- **Update Frequency**:
  - Stock prices: 1 minute
  - Dashboard refresh: 30 seconds
  - WebSocket heartbeat: 30 seconds

## 🎨 Frontend Integration

### React Hook Example
```typescript
function useRealtimeDashboard() {
  const [data, setData] = useState(null);
  const ws = useRef<WebSocket | null>(null);
  
  useEffect(() => {
    // Connect to WebSocket
    ws.current = new WebSocket(
      `ws://localhost:8000/api/v1/dashboard/realtime/stream?token=${token}`
    );
    
    ws.current.onmessage = (event) => {
      const message = JSON.parse(event.data);
      
      if (message.type === 'dashboard_update') {
        setData(message.data);
      } else if (message.type === 'stock_update') {
        // Update specific stock price
        updateStockPrice(message.symbol, message.data);
      }
    };
    
    return () => {
      ws.current?.close();
    };
  }, []);
  
  return data;
}
```

## 🔍 Monitoring

- Real-time service logları
- WebSocket connection count
- Update frequency metrics
- Cache hit/miss rates
- Kafka lag monitoring

