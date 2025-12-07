# Deployment Guide

## 🚀 Deployment Flow

### 1. Pre-Deployment Checklist

- [ ] All tests passing
- [ ] Code review completed
- [ ] Environment variables configured
- [ ] Database migrations ready
- [ ] SSL certificates obtained (production)
- [ ] Domain configured
- [ ] DNS records set up

### 2. Deployment Environments

#### Staging Environment
- **Purpose**: Pre-production testing
- **URL**: `staging.yourdomain.com`
- **Database**: Separate staging database
- **Auto-deploy**: On merge to `develop` branch

#### Production Environment
- **Purpose**: Live application
- **URL**: `yourdomain.com`
- **Database**: Production database with backups
- **Auto-deploy**: On merge to `main` branch (after staging)

### 3. Deployment Steps

#### Automated Deployment (CI/CD)

1. **Push to Main Branch**
   ```
   git push origin main
   ```

2. **CI Pipeline Runs**
   - Lint & Code Quality checks
   - Unit & Integration tests
   - Security scans
   - Docker image build

3. **CD Pipeline Runs**
   - Deploy to Staging
   - Run smoke tests
   - Deploy to Production (if staging successful)

#### Manual Deployment

```bash
# 1. Build Docker images
docker-compose build

# 2. Run database migrations
docker-compose run backend alembic upgrade head

# 3. Start services
docker-compose up -d

# 4. Check health
curl http://localhost/health
```

### 4. Nginx Configuration

#### Development
```nginx
# nginx/nginx.conf
# Basic reverse proxy setup
```

#### Production
```nginx
# SSL/TLS configuration
# Rate limiting
# Caching
# Security headers
```

### 5. SSL/TLS Setup

#### Using Let's Encrypt

```bash
# Install certbot
apt-get install certbot python3-certbot-nginx

# Obtain certificate
certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Auto-renewal
certbot renew --dry-run
```

#### Manual SSL Setup

1. Obtain SSL certificates
2. Place in `nginx/ssl/` directory
3. Update `nginx.conf` with SSL configuration
4. Restart nginx

### 6. Database Migrations

```bash
# Staging
docker-compose -f docker-compose.staging.yml run backend alembic upgrade head

# Production
docker-compose -f docker-compose.prod.yml run backend alembic upgrade head
```

### 7. Health Checks

#### Application Health
```bash
curl http://yourdomain.com/health
```

#### Service Health
```bash
# Backend
curl http://yourdomain.com/api/v1/health

# Frontend
curl http://yourdomain.com/

# Database
docker-compose exec postgres pg_isready
```

### 8. Rollback Strategy

#### Automatic Rollback
- Kubernetes: Automatic rollback on health check failure
- Docker Compose: Manual rollback

#### Manual Rollback

```bash
# 1. Stop current deployment
docker-compose down

# 2. Checkout previous version
git checkout <previous-commit>

# 3. Rebuild and deploy
docker-compose build
docker-compose up -d
```

### 9. Blue-Green Deployment

#### Setup
1. Deploy new version to "green" environment
2. Run smoke tests
3. Switch traffic from "blue" to "green"
4. Monitor for issues
5. Keep "blue" as backup

#### Implementation
```yaml
# Kubernetes deployment with blue-green strategy
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend-blue
spec:
  replicas: 3
  # ... blue deployment config
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend-green
spec:
  replicas: 3
  # ... green deployment config
```

### 10. Canary Deployment

#### Setup
1. Deploy new version to small percentage of traffic
2. Monitor metrics
3. Gradually increase traffic
4. Full rollout if successful

### 11. Monitoring

#### Application Metrics
- Response times
- Error rates
- Request rates
- Resource usage

#### Infrastructure Metrics
- CPU usage
- Memory usage
- Disk I/O
- Network I/O

#### Alerts
- High error rate
- Slow response times
- Resource exhaustion
- Service downtime

### 12. Post-Deployment

#### Verification
- [ ] Health checks passing
- [ ] Smoke tests passing
- [ ] Key features working
- [ ] Performance acceptable
- [ ] No errors in logs

#### Monitoring
- Watch error logs
- Monitor performance metrics
- Check user feedback
- Verify database connections

### 13. Troubleshooting

#### Common Issues

**Issue**: Service not starting
- Check logs: `docker-compose logs <service>`
- Verify environment variables
- Check dependencies

**Issue**: Database connection failed
- Verify DATABASE_URL
- Check network connectivity
- Verify database is running

**Issue**: Nginx 502 Bad Gateway
- Check backend health
- Verify nginx configuration
- Check service dependencies

**Issue**: SSL certificate errors
- Verify certificate validity
- Check certificate paths
- Verify nginx SSL configuration

### 14. Backup Strategy

#### Database Backups
```bash
# Automated daily backups
docker-compose exec postgres pg_dump -U user stock_analyzer > backup_$(date +%Y%m%d).sql
```

#### Configuration Backups
- Version control (Git)
- Encrypted secrets storage
- Regular backup verification

### 15. Scaling

#### Horizontal Scaling
- Add more backend instances
- Load balancer configuration
- Database read replicas

#### Vertical Scaling
- Increase resource limits
- Optimize application code
- Database query optimization

## 📋 Deployment Checklist

### Pre-Deployment
- [ ] Code reviewed and approved
- [ ] Tests passing
- [ ] Documentation updated
- [ ] Environment variables set
- [ ] Database migrations tested

### Deployment
- [ ] Build successful
- [ ] Images pushed to registry
- [ ] Services deployed
- [ ] Health checks passing
- [ ] Smoke tests passing

### Post-Deployment
- [ ] Monitoring active
- [ ] Alerts configured
- [ ] Backup verified
- [ ] Documentation updated
- [ ] Team notified

## 🔗 Related Documentation

- [CI/CD Guide](./CI_CD_GUIDE.md)
- [Nginx Configuration](./nginx/nginx.conf)
- [Docker Compose](./docker-compose.yml)
- [Kubernetes Manifests](./k8s/)

