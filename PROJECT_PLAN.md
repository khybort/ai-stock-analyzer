# AI Stock Analyzer - Detaylı Proje Planı

## 📋 Genel Bakış

Bu dokümantasyon, AI Stock Analyzer projesinin detaylı planını ve implementasyon adımlarını içerir.

## 🎯 Proje Hedefleri

1. **Clean Architecture** ile modüler ve sürdürülebilir kod yapısı
2. **Gerçek zamanlı** stock verisi ve analiz
3. **LLM destekli** akıllı analiz ve öneriler
4. **Yüksek performans** (CAP teoremine uygun)
5. **Ölçeklenebilir** yapı (Kubernetes)
6. **Async işlemler** (Kafka)
7. **Kullanıcı dostu** dashboard ve widget sistemi

## 🏛️ Mimari Tasarım

### Clean Architecture Katmanları

#### 1. Domain Layer (En İç Katman)
**Sorumluluklar:**
- Business logic
- Entity tanımları
- Value objects
- Domain events
- Repository interfaces

**Entity'ler:**
- `User`: Kullanıcı bilgileri, roller
- `Stock`: Hisse senedi bilgileri
- `StockPrice`: Fiyat verileri (timestamp, price, volume)
- `Analysis`: Analiz sonuçları
- `Schedule`: Zamanlanmış görevler
- `Recommendation`: Öneriler
- `Widget`: Dashboard widget'ları
- `Notification`: Bildirimler

**Value Objects:**
- `Email`, `Password`, `Symbol`, `Price`, `TimeRange`

**Domain Services:**
- `StockAnalysisService`: Analiz mantığı
- `RecommendationService`: Öneri algoritması

#### 2. Application Layer
**Sorumluluklar:**
- Use case implementasyonları
- Command/Query handlers (CQRS pattern)
- DTOs
- Application services

**Use Cases:**
- `FetchStockDataUseCase`
- `AnalyzeStockUseCase`
- `CreateScheduleUseCase`
- `GetRecommendationsUseCase`
- `CreateWidgetUseCase`
- `AuthenticateUserUseCase`
- `RegisterUserUseCase`

#### 3. Infrastructure Layer
**Sorumluluklar:**
- Database implementasyonları
- External API clients
- Message queue handlers
- Cache implementasyonu
- Scheduler setup

**Bileşenler:**
- `PostgreSQLRepository`: Database operations
- `RedisCache`: Cache operations
- `YahooFinanceClient`: Stock data fetching
- `LLMClient`: OpenAI/Anthropic integration
- `KafkaProducer/Consumer`: Message handling
- `CeleryScheduler`: Task scheduling

#### 4. Presentation Layer
**Sorumluluklar:**
- REST API endpoints
- WebSocket handlers
- Request/Response models
- Middleware (auth, logging, error handling)

**Endpoints:**
- `/api/v1/auth/*`: Authentication
- `/api/v1/stocks/*`: Stock operations
- `/api/v1/analysis/*`: Analysis operations
- `/api/v1/schedules/*`: Schedule management
- `/api/v1/dashboard/*`: Dashboard data
- `/api/v1/widgets/*`: Widget operations
- `/ws`: WebSocket connection

## 🔄 Data Flow

### Stock Data Fetching Flow
1. User requests stock data → API endpoint
2. Check Redis cache → If exists, return
3. If not, fetch from Yahoo Finance → Store in cache
4. Publish event to Kafka → Update subscribers
5. Return data to user

### Analysis Flow
1. User triggers analysis → API endpoint
2. Fetch stock data (cached or fresh)
3. Send to LLM service with prompt
4. Process LLM response
5. Store analysis result in DB
6. Publish completion event to Kafka
7. Send real-time update via WebSocket
8. Return analysis to user

### Scheduled Analysis Flow
1. User creates schedule → API endpoint
2. Create Celery periodic task
3. Task executes at scheduled time
4. Perform analysis (same as above)
5. Store results
6. Send notification (optional)
7. Update dashboard widgets

## 🗄️ Database Schema

### PostgreSQL Tables

```sql
-- Users & Auth
users (id, email, password_hash, role, created_at, updated_at)
user_sessions (id, user_id, token, expires_at, created_at)
roles (id, name, permissions)

-- Stocks
stocks (id, symbol, name, exchange, sector, industry, created_at)
stock_prices (id, stock_id, price, volume, timestamp, created_at)
stock_metadata (id, stock_id, market_cap, pe_ratio, dividend_yield, ...)

-- Analysis
analyses (id, stock_id, user_id, analysis_type, prompt, result, confidence, created_at)
analysis_metrics (id, analysis_id, metric_name, value, created_at)

-- Schedules
schedules (id, user_id, stock_id, frequency, next_run, last_run, status, created_at)
schedule_results (id, schedule_id, analysis_id, executed_at, status)

-- Recommendations
recommendations (id, stock_id, user_id, recommendation_type, score, reasoning, created_at)

-- Widgets
widgets (id, user_id, widget_type, config, position, created_at)
widget_data (id, widget_id, data, updated_at)

-- Notifications
notifications (id, user_id, type, message, read, created_at)
```

### Redis Structure

```
stock:{symbol}:price → Latest price (TTL: 1 min)
stock:{symbol}:data → Full stock data (TTL: 5 min)
analysis:{analysis_id} → Analysis result (TTL: 1 hour)
user:{user_id}:sessions → Active sessions
cache:recommendations:{user_id} → User recommendations (TTL: 30 min)
```

## 🔐 Authentication & Authorization

### JWT Token Structure
- **Access Token**: Short-lived (15 min), contains user_id, role, permissions
- **Refresh Token**: Long-lived (7 days), stored in DB, used to refresh access token

### RBAC Roles
- **Admin**: Full access
- **Premium User**: Unlimited analyses, advanced features
- **Free User**: Limited analyses per day, basic features

### Permissions
- `stocks:read`, `stocks:write`
- `analysis:create`, `analysis:read`
- `schedule:create`, `schedule:manage`
- `dashboard:read`, `dashboard:write`
- `widgets:create`, `widgets:manage`

## 📊 Kafka Topics

- `stock-updates`: Stock price updates
- `analysis-requests`: Analysis job requests
- `analysis-completed`: Completed analysis events
- `schedule-triggers`: Schedule execution triggers
- `notifications`: User notifications
- `recommendations`: Recommendation updates

## 🔄 CAP Teoremi Uygulaması

### Consistency
- **Eventual Consistency**: Kafka events ile eventual consistency
- **Strong Consistency**: Critical operations için (auth, payments)

### Availability
- **High Availability**: 
  - Multiple API replicas
  - Redis cluster
  - Database read replicas
  - Kafka partitions

### Partition Tolerance
- **Network Partitions**: 
  - Kafka ile message durability
  - Redis cluster ile distributed cache
  - Database replication

## 🚀 Deployment Strategy

### Kubernetes Components

1. **API Service**: FastAPI application
   - Deployment (3+ replicas)
   - Service (LoadBalancer/Ingress)
   - HPA (CPU/Memory based)
   - ConfigMap, Secrets

2. **Worker Service**: Celery workers
   - Deployment (2+ replicas)
   - Separate from API for scaling

3. **Kafka**: 
   - StatefulSet (3 brokers)
   - Zookeeper (if needed)

4. **PostgreSQL**:
   - StatefulSet
   - PersistentVolume
   - Backup strategy

5. **Redis**:
   - StatefulSet (cluster mode)
   - Sentinel for HA

6. **Frontend**:
   - Deployment
   - Service
   - Ingress

### Scaling Strategy
- **Horizontal Scaling**: HPA based on CPU/Memory
- **Vertical Scaling**: Resource limits per pod
- **Auto-scaling**: Based on queue depth (Kafka lag)

## 📈 Performance Optimizations

1. **Caching Strategy**:
   - Stock prices: 1 min TTL
   - Stock data: 5 min TTL
   - Analysis results: 1 hour TTL
   - Recommendations: 30 min TTL

2. **Database**:
   - Indexes on frequently queried columns
   - Connection pooling
   - Read replicas for read-heavy operations

3. **API**:
   - Response compression
   - Pagination
   - Rate limiting per user

4. **LLM**:
   - Batch processing
   - Response caching
   - Token optimization

## 🧪 Testing Strategy

1. **Unit Tests**: Domain & Application layers
2. **Integration Tests**: API endpoints, Database, Kafka
3. **E2E Tests**: Critical user flows
4. **Load Tests**: Performance under load
5. **Security Tests**: Auth, authorization, input validation

## 📝 API Endpoints (Örnek)

### Authentication
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`

### Stocks
- `GET /api/v1/stocks/search?q={query}`
- `GET /api/v1/stocks/{symbol}`
- `GET /api/v1/stocks/{symbol}/price`
- `GET /api/v1/stocks/{symbol}/history?from={date}&to={date}`

### Analysis
- `POST /api/v1/analysis`
- `GET /api/v1/analysis/{id}`
- `GET /api/v1/analysis?stock_id={id}&limit={n}`

### Schedules
- `POST /api/v1/schedules`
- `GET /api/v1/schedules`
- `GET /api/v1/schedules/{id}`
- `PUT /api/v1/schedules/{id}`
- `DELETE /api/v1/schedules/{id}`

### Dashboard
- `GET /api/v1/dashboard/summary`
- `GET /api/v1/dashboard/recommendations`
- `GET /api/v1/dashboard/stats`

### Widgets
- `GET /api/v1/widgets`
- `POST /api/v1/widgets`
- `PUT /api/v1/widgets/{id}`
- `DELETE /api/v1/widgets/{id}`

### WebSocket
- `WS /ws?token={jwt}`: Real-time updates

## 🔔 Notification System

- **Email**: Scheduled analysis results
- **In-app**: Real-time notifications
- **WebSocket**: Live updates

## 📊 Monitoring & Logging

- **Logging**: Structured logging (JSON format)
- **Metrics**: Prometheus metrics
- **Tracing**: Distributed tracing (optional)
- **Health Checks**: `/health`, `/ready` endpoints
- **Alerting**: Critical errors, high latency

## 🔒 Security Checklist

- [ ] JWT token validation
- [ ] Password hashing (bcrypt)
- [ ] Rate limiting
- [ ] Input validation
- [ ] SQL injection prevention
- [ ] XSS prevention
- [ ] CORS configuration
- [ ] HTTPS enforcement
- [ ] Secrets management (Kubernetes Secrets)
- [ ] API key rotation

## 📅 Development Timeline (Tahmini)

1. **Week 1-2**: Domain & Application layers
2. **Week 3-4**: Infrastructure setup (DB, Cache, Kafka)
3. **Week 5-6**: API endpoints & Auth
4. **Week 7-8**: LLM integration & Analysis service
5. **Week 9-10**: Scheduler & Widgets
6. **Week 11-12**: Frontend development
7. **Week 13-14**: Kubernetes deployment
8. **Week 15-16**: Testing & Optimization

## 🎯 Success Metrics

- **Performance**: < 200ms API response time (p95)
- **Availability**: 99.9% uptime
- **Scalability**: Handle 10k+ concurrent users
- **Accuracy**: LLM analysis confidence > 80%

