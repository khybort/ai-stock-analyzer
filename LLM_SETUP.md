# LLM Model Setup Guide

## 🎯 Özellikler

1. **Kendi LLM Modelimiz (Local)**: LLaMA/Ollama ile kendi modelimizi eğitip güncelleyebiliriz
2. **Kullanıcı API Key'leri**: Kullanıcılar kendi OpenAI, Claude, Gemini key'lerini ekleyebilir
3. **Multi-Provider Support**: Analiz sırasında provider seçimi yapılabilir

## 🚀 Local LLM Setup (Ollama)

### 1. Ollama Kurulumu

```bash
# Docker ile (önerilen)
docker-compose -f docker-compose.ollama.yml up -d

# Veya direkt kurulum
curl -fsSL https://ollama.com/install.sh | sh
```

### 2. Model İndirme

```bash
# LLaMA 2 (7B) - Önerilen başlangıç
ollama pull llama2

# LLaMA 2 (13B) - Daha güçlü
ollama pull llama2:13b

# LLaMA 3 (en yeni)
ollama pull llama3

# Mistral (alternatif)
ollama pull mistral
```

### 3. Model Test

```bash
# Model'in çalıştığını test et
curl http://localhost:11434/api/generate -d '{
  "model": "llama2",
  "prompt": "Why is the sky blue?",
  "stream": false
}'
```

## 📝 Kullanıcı API Key Yönetimi

### API Endpoints

#### 1. API Key Ekleme

```bash
POST /api/v1/api-keys
{
  "provider": "openai",  # local, openai, anthropic, gemini
  "api_key": "sk-...",
  "model_name": "gpt-4"  # optional
}
```

#### 2. API Key'leri Listeleme

```bash
GET /api/v1/api-keys
```

#### 3. API Key Güncelleme

```bash
PUT /api/v1/api-keys/{key_id}
{
  "api_key": "new-key",
  "is_active": true
}
```

#### 4. API Key Silme

```bash
DELETE /api/v1/api-keys/{key_id}
```

## 🔧 Analiz Yaparken Provider Seçimi

### Analiz Oluştururken

```bash
POST /api/v1/analysis
{
  "stock_id": 1,
  "analysis_type": "comprehensive",
  "provider": "local",  # local, openai, anthropic, gemini
  "model_name": "llama2",  # optional
  "custom_prompt": "..."  # optional
}
```

### Provider Öncelik Sırası

1. **Belirtilen provider**: Request'te belirtilen provider kullanılır
2. **Kullanıcı API key**: Kullanıcının kayıtlı API key'i varsa kullanılır
3. **Default**: Sistem default'u (config'den)

## 🏗️ Kendi Modelimizi Eğitme

### 1. Model Oluşturma

```python
from src.infrastructure.external.model_manager import ModelManager

# Model entry oluştur
model = await model_manager.create_model(
    name="stock-analyzer-v1",
    model_type=ModelType.LLAMA2,
    version="1.0.0",
    model_path="/models/stock-analyzer-v1",
    training_data_path="/data/training/stock-analysis.jsonl"
)
```

### 2. Model Eğitimi

```python
# Training başlat
await model_manager.start_training(
    model_id=model.id,
    training_config={
        "epochs": 10,
        "learning_rate": 0.0001,
        "batch_size": 4,
    }
)
```

### 3. Model Deployment

```python
# Model hazır olduğunda deploy et
model.mark_ready()
await model_manager.deploy_model(model.id)
```

## 📊 Model Versiyonlama

Model güncellemeleri için yeni versiyon oluşturulabilir:

```python
# Yeni versiyon oluştur
new_model = await model_manager.update_model(
    model_id=old_model.id,
    new_version="1.1.0",
    new_model_path="/models/stock-analyzer-v1.1"
)
```

## 🔐 Güvenlik

- API key'ler **encrypted** olarak saklanır (Fernet encryption)
- Her kullanıcı sadece kendi key'lerini görebilir
- Key'ler database'de encrypted format'ta tutulur

## 🐳 Docker Compose

Ollama'yı docker-compose ile çalıştırmak için:

```bash
docker-compose -f docker-compose.ollama.yml up -d
```

## 📈 Performans

- **Local LLM**: Daha yavaş ama ücretsiz, gizlilik korunur
- **Cloud LLM**: Daha hızlı ama maliyetli, API key gerekli

## 🎯 Önerilen Kullanım

1. **Development**: Local LLM (Ollama) kullan
2. **Production**: 
   - Free users: Local LLM
   - Premium users: Kendi API key'leri ile cloud LLM

## 🔄 Model Güncelleme Süreci

1. Yeni training data hazırla
2. Model entry oluştur
3. Training başlat
4. Model hazır olunca deploy et
5. Eski model'i archive et

