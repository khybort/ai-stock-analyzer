#!/bin/bash

# AI Stock Analyzer - Startup Script
echo "🚀 AI Stock Analyzer Projesi Başlatılıyor..."
echo ""

# 1. Docker kontrolü
echo "📦 Docker kontrol ediliyor..."
if ! docker ps > /dev/null 2>&1; then
    echo "❌ Docker çalışmıyor! Lütfen Docker Desktop'ı başlatın."
    exit 1
fi
echo "✅ Docker hazır"
echo ""

# 2. Docker Compose servislerini başlat
echo "🐳 Docker Compose servisleri başlatılıyor..."
docker-compose up -d

# Servislerin hazır olmasını bekle
echo "⏳ Servislerin hazır olması bekleniyor (10 saniye)..."
sleep 10

# 3. Servis durumunu kontrol et
echo ""
echo "📊 Servis Durumu:"
docker-compose ps

# 4. Backend .env dosyası kontrolü
echo ""
echo "🔧 Backend environment dosyası kontrol ediliyor..."
if [ ! -f "backend/.env" ]; then
    echo "⚠️  backend/.env dosyası bulunamadı. Varsayılan ayarlar kullanılacak."
    echo "   İsterseniz backend/.env dosyası oluşturup API key'lerinizi ekleyebilirsiniz."
else
    echo "✅ backend/.env dosyası mevcut"
fi

# 5. Frontend .env.local dosyası kontrolü
echo ""
echo "🔧 Frontend environment dosyası kontrol ediliyor..."
if [ ! -f "frontend/.env.local" ]; then
    echo "⚠️  frontend/.env.local dosyası bulunamadı."
    echo "   Varsayılan ayarlar kullanılacak (https://localhost — Caddy üzerinden)"
    echo "   İsterseniz frontend/.env.local dosyası oluşturup NEXT_PUBLIC_API_URL ayarlayabilirsiniz."
else
    echo "✅ frontend/.env.local dosyası mevcut"
fi

# 6. Database migration kontrolü
echo ""
echo "🗄️  Database migration kontrol ediliyor..."
if docker ps | grep -q "stock-analyzer-api"; then
    echo "   API container çalışıyor, migration'lar çalıştırılıyor..."
    docker exec stock-analyzer-api alembic upgrade head 2>/dev/null || echo "   ⚠️  Migration çalıştırılamadı (container henüz hazır olmayabilir)"
else
    echo "   ⚠️  API container çalışmıyor. Local development için migration'ları manuel çalıştırın:"
    echo "      cd backend && alembic upgrade head"
fi

echo ""
echo "✅ Servisler başlatıldı!"
echo ""
echo "📝 Sonraki Adımlar:"
echo ""
echo "1. Backend'i başlatmak için (local development):"
echo "   cd backend"
echo "   python -m venv venv"
echo "   source venv/bin/activate  # Windows: venv\\Scripts\\activate"
echo "   pip install -r requirements.txt"
echo "   uvicorn src.main:app --reload"
echo ""
echo "2. Frontend'i başlatmak için:"
echo "   cd frontend"
echo "   npm install"
echo "   npm run dev"
echo ""
echo "3. Servisler (hepsi Caddy reverse proxy arkasında — sadece :80 ve :443 host'a açık):"
echo "   - Uygulama:    https://localhost"
echo "   - Backend API: https://localhost/api/v1"
echo "   - GraphQL:     https://localhost/api/v1/graphql"
echo "   - API Docs:    https://localhost/docs"
echo ""
echo "   İlk kurulumda TLS uyarısını gidermek için: make caddy-trust"
echo ""
echo "   PostgreSQL / Redis / Kafka / Ollama portları host'a açık DEĞİL (port çakışmaları engellenir)."
echo "   Direkt erişim gerekirse:"
echo "     docker compose exec postgres psql -U user stock_analyzer"
echo "     docker compose exec redis redis-cli"
echo ""
echo "4. Servisleri durdurmak için:"
echo "   docker-compose down"
echo ""

