# Frontend Architecture - Clean Architecture

## 🏗️ Clean Architecture Implementation

Frontend, backend ile aynı Clean Architecture prensiplerine uygun olarak tasarlanmıştır.

## 📁 Directory Structure

```
frontend/src/
├── domain/                    # Domain Layer (Business Logic)
│   ├── entities/             # Domain entities
│   │   ├── User.ts
│   │   ├── Stock.ts
│   │   ├── Analysis.ts
│   │   ├── Recommendation.ts
│   │   ├── Widget.ts
│   │   ├── Schedule.ts
│   │   └── ApiKey.ts
│   ├── value-objects/        # Value objects
│   ├── repositories/         # Repository interfaces
│   │   ├── IAuthRepository.ts
│   │   ├── IStockRepository.ts
│   │   └── IAnalysisRepository.ts
│   └── services/             # Domain service interfaces
│       ├── IAuthService.ts
│       └── IWebSocketService.ts
│
├── application/              # Application Layer (Use Cases)
│   ├── use-cases/
│   │   ├── auth/
│   │   │   ├── LoginUseCase.ts
│   │   │   └── RegisterUseCase.ts
│   │   ├── stock/
│   │   │   └── GetStockDetailUseCase.ts
│   │   └── analysis/
│   │       └── CreateAnalysisUseCase.ts
│   └── dtos/                 # Data Transfer Objects
│
├── infrastructure/           # Infrastructure Layer (External)
│   ├── clients/
│   │   ├── ApiClient.ts      # Axios client with interceptors
│   │   └── WebSocketClient.ts # Socket.io client
│   ├── repositories/         # Repository implementations
│   │   ├── AuthRepository.ts
│   │   ├── StockRepository.ts
│   │   └── AnalysisRepository.ts
│   └── services/             # Service implementations
│       ├── AuthService.ts    # LocalStorage token management
│       └── WebSocketService.ts
│
└── presentation/             # Presentation Layer (UI)
    ├── components/           # React components
    │   ├── common/           # Common components
    │   ├── auth/             # Auth components
    │   ├── stock/            # Stock components
    │   ├── analysis/         # Analysis components
    │   └── dashboard/        # Dashboard components
    ├── pages/                # Next.js pages
    │   ├── _app.tsx
    │   ├── index.tsx
    │   ├── login.tsx
    │   ├── dashboard.tsx
    │   └── stocks/[symbol].tsx
    ├── layouts/              # Layout components
    │   ├── MainLayout.tsx
    │   └── AuthLayout.tsx
    ├── hooks/                # React hooks
    │   ├── useAuth.ts
    │   ├── useStock.ts
    │   └── useWebSocket.ts
    └── styles/               # Styles
        └── globals.css
```

## 🔄 Dependency Flow

```
Presentation → Application → Domain
     ↓              ↓
Infrastructure → Domain
```

**Kurallar:**
1. Presentation layer sadece Application ve Infrastructure'a bağımlı
2. Application layer sadece Domain'a bağımlı
3. Infrastructure layer Domain interface'lerini implement eder
4. Domain layer hiçbir yere bağımlı değil

## 📦 Key Components

### Domain Layer

**Entities:**
- Pure TypeScript interfaces
- Business logic içerir
- Framework bağımsız

**Repository Interfaces:**
- Domain tarafından tanımlanır
- Infrastructure tarafından implement edilir

**Service Interfaces:**
- Domain services
- Infrastructure tarafından implement edilir

### Application Layer

**Use Cases:**
- Business use case'leri implement eder
- Repository ve Service interface'lerini kullanır
- Framework bağımsız

**DTOs:**
- Request/Response modelleri
- Validation rules

### Infrastructure Layer

**Clients:**
- API client (Axios)
- WebSocket client (Socket.io)
- External service integrations

**Repositories:**
- API-based implementations
- Domain repository interface'lerini implement eder

**Services:**
- LocalStorage, SessionStorage
- Token management
- Cache management

### Presentation Layer

**Components:**
- React components
- UI logic only
- Use cases'i kullanır

**Pages:**
- Next.js pages
- Routing
- Page-level logic

**Hooks:**
- Custom React hooks
- Data fetching
- State management

## 🔌 API Integration

### ApiClient

```typescript
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL!, authService);

// Automatic token injection
// Automatic token refresh
// Error handling
```

### WebSocket Client

```typescript
import { WebSocketClient } from '@/infrastructure/clients/WebSocketClient';

const wsClient = new WebSocketClient(wsUrl, authService);
await wsClient.connect();
wsClient.on('stock_update', handleUpdate);
```

## 🎨 State Management

### Zustand Stores

```typescript
// stores/authStore.ts
import create from 'zustand';

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  login: (credentials: UserCredentials) => Promise<void>;
  logout: () => Promise<void>;
}
```

### React Query

```typescript
// Server state management
const { data, isLoading } = useQuery({
  queryKey: ['stock', symbol],
  queryFn: () => stockRepository.getBySymbol(symbol),
});
```

## 🚀 Nginx Integration

Nginx reverse proxy:
- Frontend: `http://frontend:3000`
- Backend API: `http://backend:8000`
- WebSocket: `ws://backend:8000`
- Rate limiting
- SSL/TLS support
- Health checks

## 📝 Best Practices

1. **Separation of Concerns**: Her katman kendi sorumluluğuna odaklanır
2. **Dependency Inversion**: Interface'lere bağımlılık, implementasyonlara değil
3. **Type Safety**: TypeScript strict mode
4. **Error Handling**: Centralized error handling
5. **Code Reusability**: Shared components ve hooks

## 🔄 Data Flow Example

### Login Flow

```
1. User enters credentials (Presentation)
   ↓
2. LoginUseCase.execute() (Application)
   ↓
3. AuthRepository.login() (Infrastructure)
   ↓
4. API call via ApiClient (Infrastructure)
   ↓
5. AuthService.storeTokens() (Infrastructure)
   ↓
6. Update auth store (Presentation)
   ↓
7. Redirect to dashboard (Presentation)
```

## 🧪 Testing Strategy

- **Unit Tests**: Domain entities, use cases
- **Integration Tests**: Repository implementations
- **Component Tests**: React components
- **E2E Tests**: Critical user flows

## 📚 Related Documentation

- [Next.js Documentation](https://nextjs.org/docs)
- [React Query Documentation](https://tanstack.com/query)
- [Zustand Documentation](https://github.com/pmndrs/zustand)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)

