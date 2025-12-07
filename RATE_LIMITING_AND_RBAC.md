# Rate Limiting & Role-Based Access Control

## 🎯 Rate Limiting (Per Provider)

### Özellikler

LLM provider bazlı rate limiting sistemi implement edildi. Her provider için farklı limitler ve kullanıcı bazlı limitler mevcut.

### Provider Limitleri

```python
PROVIDER_LIMITS = {
    LLMProvider.OPENAI: 100,      # Saatte 100 request (global)
    LLMProvider.ANTHROPIC: 50,     # Saatte 50 request (global)
    LLMProvider.GEMINI: 60,        # Saatte 60 request (global)
    LLMProvider.LOCAL: 1000,       # Saatte 1000 request (global)
}

USER_LIMITS = {
    LLMProvider.OPENAI: 50,         # Kullanıcı başına saatte 50
    LLMProvider.ANTHROPIC: 30,      # Kullanıcı başına saatte 30
    LLMProvider.GEMINI: 40,         # Kullanıcı başına saatte 40
    LLMProvider.LOCAL: 500,         # Kullanıcı başına saatte 500
}
```

### Kullanım

#### Use Case'de Otomatik Kontrol

```python
# AnalyzeStockUseCase içinde otomatik kontrol
if provider:
    await LLMRateLimiter.check_rate_limit(user_id, provider)
```

#### API Endpoint'inde Manuel Kontrol

```python
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter

# Early feedback için
if provider:
    await LLMRateLimiter.check_rate_limit(user_id, provider, increment=False)
```

### Rate Limit Status API

```python
# Kullanıcının rate limit durumunu öğren
status = await LLMRateLimiter.get_rate_limit_status(user_id, provider)

# Response:
{
    "provider": "openai",
    "provider_limit": 100,
    "provider_used": 45,
    "provider_remaining": 55,
    "user_limit": 50,
    "user_used": 25,
    "user_remaining": 25,
    "reset_at": "2024-01-01T13:00:00Z"
}
```

### Admin Endpoints

```bash
# Rate limit durumunu görüntüle
GET /api/v1/admin/rate-limits/{provider}?user_id={user_id}

# Rate limit'leri sıfırla
POST /api/v1/admin/rate-limits/reset?provider={provider}&user_id={user_id}
```

## 🔐 Role-Based Access Control (RBAC)

### User Roles

```python
class UserRole(str, Enum):
    ADMIN = "admin"      # Tüm yetkilere sahip
    PREMIUM = "premium"  # Premium özelliklere erişim
    FREE = "free"        # Temel özelliklere erişim
```

### Kullanım

#### Dependency Injection ile

```python
from src.presentation.middleware.role_based_auth import (
    require_admin,
    require_premium,
    require_role,
)

# Admin only endpoint
@router.get("/admin/users")
async def list_users(
    current_user: dict = Depends(require_admin),
):
    ...

# Premium or Admin
@router.get("/premium/features")
async def premium_features(
    current_user: dict = Depends(require_premium),
):
    ...

# Custom role requirement
@router.get("/custom")
async def custom_endpoint(
    current_user: dict = Depends(require_role([UserRole.PREMIUM, UserRole.ADMIN])),
):
    ...
```

#### Class-based Role Checker

```python
from src.presentation.middleware.role_based_auth import RoleChecker

admin_checker = RoleChecker([UserRole.ADMIN])

@router.get("/admin/stats")
async def admin_stats(
    current_user: dict = Depends(admin_checker),
):
    ...
```

### Admin Endpoints

Tüm admin endpoint'leri `/api/v1/admin` prefix'i altında:

#### User Management
```bash
# List all users
GET /api/v1/admin/users?limit=50&offset=0

# Update user role
PATCH /api/v1/admin/users/{user_id}/role
Body: { "new_role": "premium" }
```

#### Rate Limit Management
```bash
# Get rate limit status
GET /api/v1/admin/rate-limits/{provider}?user_id={user_id}

# Reset rate limits
POST /api/v1/admin/rate-limits/reset?provider={provider}&user_id={user_id}
```

#### System Statistics
```bash
# Get system stats
GET /api/v1/admin/stats

# Response:
{
    "total_users": 150,
    "total_analyses": 1250,
    "rate_limits": {
        "openai": {
            "limit": 100,
            "used": 45,
            "remaining": 55
        },
        ...
    }
}
```

#### Analysis Management
```bash
# List all analyses
GET /api/v1/admin/analyses?limit=100&offset=0
```

## 🔒 Security Features

### Rate Limiting Security

1. **Dual Limits**: Hem global hem kullanıcı bazlı limitler
2. **Provider Isolation**: Her provider için ayrı limitler
3. **Time-based Reset**: Saatlik reset (Redis TTL)
4. **Early Feedback**: Request işlenmeden önce kontrol

### RBAC Security

1. **JWT Token Validation**: Her request'te token doğrulama
2. **Role Verification**: Token'dan role bilgisi alınır
3. **Permission Checks**: Endpoint seviyesinde kontrol
4. **Audit Logging**: Yetkisiz erişim denemeleri loglanır

## 📊 Monitoring

### Rate Limit Metrics

- Provider bazlı kullanım oranları
- Kullanıcı bazlı kullanım istatistikleri
- Rate limit aşım sayıları
- Reset işlemleri

### RBAC Metrics

- Role bazlı endpoint erişimleri
- Yetkisiz erişim denemeleri
- Admin işlemleri

## 🎯 Best Practices

### Rate Limiting

1. **Limit Tuning**: Provider limitlerini API limitlerine göre ayarlayın
2. **User Education**: Kullanıcılara limitler hakkında bilgi verin
3. **Graceful Degradation**: Limit aşıldığında alternatif provider önerin
4. **Monitoring**: Rate limit aşımlarını izleyin ve uyarın

### RBAC

1. **Least Privilege**: Kullanıcılara minimum gerekli yetkileri verin
2. **Role Hierarchy**: Admin > Premium > Free hiyerarşisi
3. **Audit Trail**: Tüm admin işlemlerini loglayın
4. **Regular Review**: Kullanıcı rolleri düzenli kontrol edin

## 🔄 Integration Examples

### Analysis Endpoint with Rate Limiting

```python
@router.post("/analysis")
async def create_analysis(
    request: CreateAnalysisRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    provider = LLMProvider(request.provider)
    
    # Rate limit check
    try:
        await LLMRateLimiter.check_rate_limit(
            current_user["user_id"],
            provider,
            increment=False  # Early check
        )
    except HTTPException as e:
        # Return rate limit status in error
        status = await LLMRateLimiter.get_rate_limit_status(
            current_user["user_id"],
            provider
        )
        raise HTTPException(
            status_code=429,
            detail={
                "message": "Rate limit exceeded",
                "status": status
            }
        )
    
    # Proceed with analysis...
```

### Premium Feature with RBAC

```python
@router.get("/premium/advanced-analysis")
async def advanced_analysis(
    stock_id: int,
    current_user: dict = Depends(require_premium),
    db: AsyncSession = Depends(get_db),
):
    # Only premium and admin users can access
    ...
```

## 📝 Configuration

### Environment Variables

```bash
# Rate limiting (optional overrides)
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_PER_HOUR=1000

# Provider-specific limits are in code
# Can be moved to config if needed
```

### Code Configuration

Rate limit değerleri `LLMRateLimiter` class'ında tanımlı. Production'da environment variable'lara taşınabilir:

```python
PROVIDER_LIMITS = {
    LLMProvider.OPENAI: int(os.getenv("OPENAI_RATE_LIMIT", "100")),
    ...
}
```

