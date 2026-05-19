# CI/CD Pipeline Guide

## 🚀 Overview

Proje için tam otomatik CI/CD pipeline kuruldu. Her push ve pull request'te otomatik olarak test, lint, security scan ve build işlemleri yapılır.

## 📋 Workflows

### 1. CI Pipeline (`.github/workflows/ci.yml`)

**Trigger:** Her push ve pull request

**Jobs:**
1. **Lint & Code Quality**
   - Black (code formatter) - Format kontrolü
   - isort (import sorter) - Import sıralama kontrolü
   - Flake8 (linter) - Code quality kontrolü
   - MyPy (type checker) - Type checking

2. **Test**
   - PostgreSQL service (test database)
   - Redis service (test cache)
   - Unit tests (pytest)
   - Integration tests (pytest with markers)
   - Coverage reporting (Codecov)

3. **Security Scan**
   - Bandit (security linter)
   - Safety (dependency vulnerability check)

4. **Build**
   - Docker image build
   - Multi-platform support (amd64, arm64)
   - Image push (sadece main branch'te)

### 2. CD Pipeline (`.github/workflows/cd.yml`)

**Trigger:** Main branch'e push

**Jobs:**
1. **Deploy Staging**
   - Kubernetes config setup
   - Apply Kubernetes manifests
   - Update deployment image
   - Rollout status check

2. **Deploy Production**
   - Staging başarılı olduktan sonra çalışır
   - Production Kubernetes config setup
   - Apply Kubernetes manifests
   - Update deployment image
   - Rollout status check
   - Smoke tests

### 3. Docker Build (`.github/workflows/docker-build.yml`)

**Trigger:** Push to main/develop, tags, pull requests

**Features:**
- Multi-platform build (linux/amd64, linux/arm64)
- Automatic tagging (branch, PR, semver, SHA, latest)
- Cache optimization (GitHub Actions cache)
- Push to Docker Hub

### 4. Nightly Tests (`.github/workflows/nightly-tests.yml`)

**Trigger:** Her gece 02:00 UTC (veya manuel)

**Features:**
- Full test suite
- Coverage reports
- Artifact upload
- Codecov upload

## 🔧 Setup

### 1. GitHub Secrets

Repository Settings → Secrets and variables → Actions → New repository secret

**Gerekli Secrets:**
```
DOCKER_USERNAME=your-dockerhub-username
DOCKER_PASSWORD=your-dockerhub-password
KUBECONFIG_STAGING=<base64-encoded-kubeconfig>
KUBECONFIG_PRODUCTION=<base64-encoded-kubeconfig>
```

**KUBECONFIG Base64 Encoding:**
```bash
cat ~/.kube/config | base64 -w 0
```

### 2. Environment Variables

Workflow'larda kullanılan environment variable'lar:

```yaml
env:
  PYTHON_VERSION: '3.11'
  KUBERNETES_VERSION: '1.28'
  REGISTRY: docker.io
  IMAGE_NAME: ai-stock-analyzer
```

### 3. Kubernetes Setup

Staging ve Production için ayrı Kubernetes cluster'ları veya namespace'ler gerekli.

**Staging Namespace:**
```bash
kubectl create namespace staging
```

**Production Namespace:**
```bash
kubectl create namespace production
```

## 📊 Pipeline Flow

### Pull Request Flow

```
PR Created
    ↓
CI Pipeline Triggered
    ↓
┌─────────────────────────┐
│ 1. Lint & Code Quality  │
│    - Black              │
│    - isort              │
│    - Flake8             │
│    - MyPy               │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│ 2. Tests                │
│    - Unit tests         │
│    - Integration tests  │
│    - Coverage           │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│ 3. Security Scan        │
│    - Bandit             │
│    - Safety             │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│ 4. Docker Build         │
│    - Build image        │
│    - (No push)          │
└─────────────────────────┘
    ↓
PR Ready for Review
```

### Main Branch Flow

```
Push to Main
    ↓
CI Pipeline (same as PR)
    ↓
All Checks Pass
    ↓
┌─────────────────────────┐
│ Docker Build & Push     │
│    - Build image        │
│    - Push to registry  │
│    - Tag: latest, SHA   │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│ Deploy to Staging       │
│    - Apply manifests    │
│    - Update image       │
│    - Rollout            │
└─────────────────────────┘
    ↓
Staging Success
    ↓
┌─────────────────────────┐
│ Deploy to Production    │
│    - Apply manifests    │
│    - Update image       │
│    - Rollout            │
│    - Smoke tests        │
└─────────────────────────┘
    ↓
Production Deployed
```

## 🐳 Dockerfile Optimization

### Multi-Stage Build

```dockerfile
# Stage 1: Builder
FROM python:3.11-slim as builder
# Install build dependencies
# Install Python packages

# Stage 2: Runtime
FROM python:3.11-slim
# Copy only runtime dependencies
# Copy application code
# Non-root user
# Health check
```

### Security Improvements

- ✅ Non-root user (appuser)
- ✅ Minimal base image (slim)
- ✅ Health check
- ✅ Multi-stage build (smaller image)
- ✅ No unnecessary packages

### Image Size Optimization

- Build dependencies sadece builder stage'de
- Runtime dependencies minimal
- Layer caching optimization
- .dockerignore kullanımı

## 📈 Monitoring

### GitHub Actions

- Workflow run history
- Test results
- Coverage reports
- Build artifacts

### Codecov

- Coverage trends
- Coverage reports
- PR coverage comments

### Docker Hub

- Image tags
- Build history
- Vulnerability scans

## 🔍 Troubleshooting

### Test Failures

**Problem:** Tests fail in CI but pass locally

**Solutions:**
- Check environment variables
- Verify service health checks (PostgreSQL, Redis)
- Check test database setup
- Review test isolation

### Build Failures

**Problem:** Docker build fails

**Solutions:**
- Check Dockerfile syntax
- Verify dependencies
- Check build context
- Review build logs

### Deployment Failures

**Problem:** Kubernetes deployment fails

**Solutions:**
- Verify KUBECONFIG secrets
- Check namespace exists
- Review pod logs
- Verify image pull permissions

### Security Scan Failures

**Problem:** Bandit or Safety finds issues

**Solutions:**
- Review security findings
- Fix high/critical issues
- Update dependencies
- Add exceptions if needed (documented)

## 🎯 Best Practices

1. **Always run tests locally before pushing**
   ```bash
   pytest tests/ -v
   ```

2. **Check linting before committing**
   ```bash
   black src tests
   isort src tests
   flake8 src tests
   ```

3. **Review security scan results**
   - Fix critical issues immediately
   - Document medium/low issues
   - Keep dependencies updated

4. **Monitor deployment status**
   - Check staging first
   - Verify smoke tests
   - Monitor production metrics

5. **Use feature branches**
   - Create PR for review
   - Let CI run automatically
   - Merge after approval

## 📝 Workflow Customization

### Adding New Jobs

```yaml
new-job:
  name: New Job
  runs-on: ubuntu-latest
  needs: [previous-job]
  steps:
    - name: Step 1
      run: echo "Hello"
```

### Modifying Triggers

```yaml
on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM
```

### Environment-Specific Deployments

```yaml
deploy:
  environment: production
  steps:
    - name: Deploy
      run: ...
```

## 🔗 Related Documentation

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Kubernetes Deployment Guide](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)

