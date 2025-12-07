# AI Stock Analyzer

Comprehensive real-time stock analysis platform with AI-powered insights, built with Clean Architecture principles.

## 🚀 Features

- **Real-time Stock Data**: Live stock prices and updates via WebSocket
- **AI-Powered Analysis**: Multi-provider LLM support (OpenAI, Anthropic, Gemini, Local/Ollama)
- **Automated Scheduling**: Create and manage automated stock analyses
- **Dashboard & Widgets**: Customizable dashboard with real-time widgets
- **Recommendations**: AI-generated stock recommendations
- **Monitoring**: Loki-based log aggregation and monitoring dashboard (Admin-only)
- **GraphQL API**: Complete GraphQL API alongside REST API (20+ queries, 15+ mutations, 3 subscriptions)
- **Role-Based Access**: Admin, Premium, and Free user tiers
- **API Key Management**: User-managed LLM API keys with encryption

## 📋 Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL 15+ (SQLAlchemy, Alembic)
- **Cache**: Redis 7+
- **Message Queue**: Apache Kafka
- **Task Scheduler**: Celery
- **Log Aggregation**: Loki + Promtail
- **Architecture**: Clean Architecture (Domain, Application, Infrastructure, Presentation)

### Frontend
- **Framework**: Next.js 13+ (React, TypeScript)
- **Styling**: Tailwind CSS
- **State Management**: Zustand
- **Data Fetching**: React Query (TanStack Query)
- **HTTP Client**: Axios
- **WebSocket**: Socket.IO Client
- **Architecture**: Clean Architecture

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Orchestration**: Kubernetes
- **Reverse Proxy**: Nginx
- **CI/CD**: GitHub Actions

## 🏗️ Architecture

This project follows **Clean Architecture** principles:

```
backend/
├── src/
│   ├── domain/          # Business logic, entities, value objects
│   ├── application/     # Use cases, DTOs
│   ├── infrastructure/  # External services, repositories, clients
│   └── presentation/    # API endpoints, middleware

frontend/
├── src/
│   ├── domain/          # Entities, interfaces
│   ├── application/    # Use cases, stores
│   ├── infrastructure/  # Repositories, clients, services
│   └── presentation/    # Pages, components, layouts
```

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- Node.js 20+ (for local frontend development)

### 1. Clone Repository

```bash
git clone <repository-url>
cd ai-stock-analyzer
```

### 2. Environment Setup

```bash
# Backend
cd backend
cp .env.example .env
# Edit .env and add your API keys (OpenAI, Anthropic, Gemini - optional)

# Frontend
cd ../frontend
cp .env.example .env.local
# Edit .env.local if needed
```

### 3. Start Services

```bash
# From project root
docker-compose up -d
```

This will start:
- PostgreSQL (port 5432)
- Redis (port 6379)
- Kafka (port 9092)
- Backend API (port 8000)
- Celery Worker
- Celery Beat (Scheduler)
- Ollama (Local LLM, port 11434)
- Loki (Log aggregation, port 3100)
- Promtail (Log shipper)
- Frontend (port 3000)
- Nginx (port 80)

### 4. Database Migrations

```bash
docker exec -it stock-analyzer-api alembic upgrade head
```

### 5. Access Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **GraphQL Playground**: http://localhost:8000/graphql
- **Loki**: http://localhost:3100

## 📚 Documentation

- [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md) - Complete implementation guide
- [GRAPHQL_GUIDE.md](./GRAPHQL_GUIDE.md) - GraphQL API usage guide
- [MONITORING_GUIDE.md](./MONITORING_GUIDE.md) - Loki and monitoring dashboard guide
- [PROJECT_PLAN.md](./PROJECT_PLAN.md) - Project planning and requirements
- [TODO.md](./TODO.md) - Current TODO list

## 🔐 Authentication

1. Register a new account at `/register`
2. Login at `/login`
3. Access token is automatically managed
4. Admin users can access `/admin` and `/monitoring` pages

## 🎯 Key Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/refresh` - Refresh token
- `GET /api/v1/auth/me` - Get current user

### Stocks
- `GET /api/v1/stocks/search?q={query}` - Search stocks
- `GET /api/v1/stocks/{symbol}` - Get stock details
- `GET /api/v1/stocks/{symbol}/detail` - Get comprehensive stock detail
- `GET /api/v1/stocks/{symbol}/price` - Get current price
- `GET /api/v1/stocks/{symbol}/history` - Get price history

### Analysis
- `POST /api/v1/analysis` - Create analysis
- `GET /api/v1/analysis` - List user analyses
- `GET /api/v1/analysis/{id}` - Get analysis details

### Monitoring (Admin Only)
- `GET /api/v1/monitoring/logs` - Get logs
- `GET /api/v1/monitoring/logs/errors` - Get error logs
- `GET /api/v1/monitoring/logs/alerts` - Get alert logs
- `GET /api/v1/monitoring/logs/query` - Custom LogQL query
- `GET /api/v1/monitoring/stats` - Get log statistics

### GraphQL API
All REST endpoints are also available via GraphQL at `/graphql`:
- **Queries**: `me`, `searchStocks`, `stock`, `stockDetail`, `analyses`, `schedules`, `widgets`, `recommendations`, `dashboardSummary`, `apiKeys`, `users` (admin), `logs` (admin)
- **Mutations**: `register`, `login`, `createAnalysis`, `createSchedule`, `createWidget`, `createApiKey`, etc.
- **Subscriptions**: `stockPriceUpdates`, `analysisUpdates`, `dashboardUpdates`

See [GRAPHQL_GUIDE.md](./GRAPHQL_GUIDE.md) for detailed examples.

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/unit/ -v
pytest tests/integration/ -v

# Frontend tests (when implemented)
cd frontend
npm test
```

## 🔧 Development

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## 📊 Project Status

- **Backend**: ~99% Complete ✅
- **Frontend**: ~85% Complete ✅
- **GraphQL API**: ~80% Complete ✅ (Backend complete, Frontend integration pending)
- **Overall**: ~93% Complete ✅

See [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md) for detailed status.

## 🤝 Contributing

1. Follow Clean Architecture principles
2. Write tests for new features
3. Update documentation
4. Follow code style (black, isort, flake8 for Python; ESLint, Prettier for TypeScript)

## 📝 License

[Add your license here]

## 🙏 Acknowledgments

- Yahoo Finance for free stock data
- OpenAI, Anthropic, Google for LLM APIs
- Ollama for local LLM support
