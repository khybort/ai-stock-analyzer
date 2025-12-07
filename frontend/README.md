# Frontend - AI Stock Analyzer

Clean Architecture ile tasarlanmış Next.js/React frontend uygulaması.

## 🏗️ Architecture

### Clean Architecture Layers

```
frontend/src/
├── domain/              # Domain Layer (Business Logic)
│   ├── entities/        # Domain entities
│   ├── value-objects/   # Value objects
│   ├── repositories/    # Repository interfaces
│   └── services/        # Domain service interfaces
├── application/          # Application Layer (Use Cases)
│   ├── use-cases/       # Business use cases
│   └── dtos/            # Data Transfer Objects
├── infrastructure/       # Infrastructure Layer (External)
│   ├── clients/         # API clients, WebSocket
│   ├── repositories/    # Repository implementations
│   └── services/        # Service implementations
└── presentation/         # Presentation Layer (UI)
    ├── components/      # React components
    ├── pages/           # Next.js pages
    ├── layouts/         # Layout components
    └── hooks/           # React hooks
```

## 🚀 Getting Started

### Prerequisites

- Node.js 20+
- npm or yarn

### Installation

```bash
cd frontend
npm install
```

### Development

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

### Build

```bash
npm run build
npm start
```

### Testing

```bash
npm test
npm run test:coverage
```

## 📁 Project Structure

### Domain Layer

**Entities:**
- `User.ts` - User entity
- `Stock.ts` - Stock entity
- `Analysis.ts` - Analysis entity
- `Recommendation.ts` - Recommendation entity
- `Widget.ts` - Widget entity
- `Schedule.ts` - Schedule entity
- `ApiKey.ts` - API Key entity

**Repositories (Interfaces):**
- `IAuthRepository.ts`
- `IStockRepository.ts`
- `IAnalysisRepository.ts`

**Services (Interfaces):**
- `IAuthService.ts`
- `IWebSocketService.ts`

### Application Layer

**Use Cases:**
- `auth/LoginUseCase.ts`
- `auth/RegisterUseCase.ts`
- `stock/GetStockDetailUseCase.ts`
- `analysis/CreateAnalysisUseCase.ts`

**DTOs:**
- Request/Response models

### Infrastructure Layer

**Clients:**
- `ApiClient.ts` - Axios-based API client with interceptors
- `WebSocketClient.ts` - Socket.io client

**Services:**
- `AuthService.ts` - LocalStorage-based token management

**Repositories:**
- `AuthRepository.ts` - API-based auth repository
- `StockRepository.ts` - API-based stock repository

### Presentation Layer

**Components:**
- Reusable UI components
- Feature-specific components

**Pages:**
- Next.js pages (routing)

**Hooks:**
- Custom React hooks
- Data fetching hooks

## 🔧 Configuration

### Environment Variables

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

### API Client Setup

```typescript
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL!, authService);
```

## 🎨 Styling

- **Tailwind CSS** - Utility-first CSS framework
- **Custom theme** - Extended Tailwind config
- **Responsive design** - Mobile-first approach

## 📦 State Management

- **Zustand** - Lightweight state management
- **React Query** - Server state management
- **Local Storage** - Client-side persistence

## 🔌 Real-time Updates

WebSocket client ile real-time updates:

```typescript
import { WebSocketClient } from '@/infrastructure/clients/WebSocketClient';

const wsClient = new WebSocketClient(wsUrl, authService);
await wsClient.connect();
wsClient.on('stock_update', (data) => {
  // Handle update
});
```

## 🧪 Testing

- **Jest** - Test runner
- **React Testing Library** - Component testing
- **MSW** - API mocking (optional)

## 🚢 Deployment

### Docker

```bash
docker build -t ai-stock-analyzer-frontend .
docker run -p 3000:3000 ai-stock-analyzer-frontend
```

### Nginx Integration

Frontend, Nginx reverse proxy arkasında çalışır. Nginx configuration `nginx/nginx.conf` dosyasında.

## 📝 Best Practices

1. **Clean Architecture**: Katmanlar arası bağımlılıklar sadece içe doğru
2. **Type Safety**: TypeScript strict mode
3. **Error Handling**: Centralized error handling
4. **Code Splitting**: Next.js automatic code splitting
5. **Performance**: Image optimization, lazy loading

