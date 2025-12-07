# GitHub Actions Workflows

Bu dizin CI/CD pipeline'larını içerir.

## Workflows

### 1. CI Pipeline (`ci.yml`)
Her push ve pull request'te çalışır:
- **Lint & Code Quality**: Black, isort, Flake8, MyPy
- **Tests**: Unit ve integration testler
- **Security Scan**: Bandit ve Safety
- **Build**: Docker image build

### 2. CD Pipeline (`cd.yml`)
Main branch'e push edildiğinde çalışır:
- **Deploy Staging**: Staging environment'a deploy
- **Deploy Production**: Production environment'a deploy (staging'den sonra)

### 3. Docker Build (`docker-build.yml`)
Docker image build ve push işlemleri:
- Multi-platform build (amd64, arm64)
- Tag management
- Cache optimization

### 4. Nightly Tests (`nightly-tests.yml`)
Her gece otomatik çalışır:
- Full test suite
- Coverage reports
- Performance benchmarks

## Secrets Gereksinimleri

GitHub repository'de şu secrets tanımlanmalı:

- `DOCKER_USERNAME`: Docker Hub kullanıcı adı
- `DOCKER_PASSWORD`: Docker Hub şifresi
- `KUBECONFIG_STAGING`: Staging Kubernetes config (base64 encoded)
- `KUBECONFIG_PRODUCTION`: Production Kubernetes config (base64 encoded)

## Environment Variables

Workflow'lar şu environment variable'ları kullanır:

- `PYTHON_VERSION`: Python versiyonu (3.11)
- `KUBERNETES_VERSION`: Kubernetes versiyonu (1.28)
- `REGISTRY`: Docker registry URL
- `IMAGE_NAME`: Docker image adı

## Kullanım

### Manuel Trigger

```bash
# CD pipeline'ı manuel çalıştır
gh workflow run cd.yml
```

### Pull Request'te Test

PR açıldığında otomatik olarak:
1. Lint kontrolleri çalışır
2. Testler çalışır
3. Security scan yapılır
4. Docker image build edilir (push edilmez)

### Main Branch'e Push

Main branch'e push edildiğinde:
1. Tüm CI kontrolleri çalışır
2. Docker image build edilir ve push edilir
3. Staging'e deploy edilir
4. Staging başarılı olursa production'a deploy edilir

## Troubleshooting

### Test Failures
- Database connection issues: PostgreSQL service health check'i kontrol et
- Redis connection issues: Redis service health check'i kontrol et
- Coverage düşük: Yeni testler ekle

### Build Failures
- Docker login issues: Secrets'ları kontrol et
- Image push failures: Registry permissions kontrol et

### Deployment Failures
- Kubernetes config: KUBECONFIG secrets'ları kontrol et
- Image pull errors: Image tag'lerini kontrol et
- Rollout failures: Pod logs'ları kontrol et

