# 📰 Newslytic — AI-Powered Personalised News Summariser

> Real-time news aggregation · AI summarisation · Multilingual · Text-to-speech · Personalised feeds

---

## Architecture

```
News APIs / RSS Feeds
        ↓
News Fetching Service  (services/news_fetcher.py)
        ↓
Text Preprocessing     (utils/preprocessing.py)
        ↓
Duplicate Detection    (utils/embeddings.py)
        ↓
News Categorisation    (services/classifier.py)
        ↓
AI Summarisation       (services/summarizer.py)
        ↓
Personalisation Engine (services/recommendation.py)
        ↓
FastAPI Backend        (app.py)
        ↓
React Frontend         (frontend/src/)
```

---

## Project Structure

```
newslytic/
├── backend/
│   ├── app.py                  # FastAPI entry point
│   ├── config.py               # Pydantic settings
│   ├── database.py             # MongoDB (Motor) connection
│   ├── celery_worker.py        # Background pipeline
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── .env.example
│   ├── services/
│   │   ├── news_fetcher.py     # NewsAPI + GNews + RSS
│   │   ├── summarizer.py       # BART summarisation
│   │   ├── classifier.py       # Zero-shot categorisation
│   │   ├── recommendation.py   # Content-based ranking
│   │   ├── translator.py       # MarianMT translation
│   │   └── tts.py              # gTTS audio generation
│   ├── models/
│   │   └── article.py          # Pydantic models
│   ├── routes/
│   │   ├── news_routes.py
│   │   ├── user_routes.py
│   │   └── audio_routes.py
│   └── utils/
│       ├── preprocessing.py    # NLP pipeline
│       └── embeddings.py       # Sentence embeddings
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── api/client.ts       # All API calls
│   │   ├── hooks/useAuth.ts
│   │   ├── components/
│   │   │   └── NewsCard.tsx
│   │   └── pages/
│   │       ├── Login.tsx
│   │       ├── Dashboard.tsx
│   │       ├── ArticleDetail.tsx
│   │       └── Settings.tsx
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── Dockerfile
│
└── docker-compose.yml
```

---

## Quick Start — Docker (Recommended)

### Prerequisites
- Docker & Docker Compose installed
- Free API keys from [NewsAPI](https://newsapi.org/register) and [GNews](https://gnews.io)

### 1. Configure environment
```bash
cd backend
cp .env.example .env
# Edit .env and add your NEWSAPI_KEY and GNEWS_API_KEY
```

### 2. Start all services
```bash
# From the project root
docker-compose up --build
```

### 3. Access the app
| Service  | URL |
|----------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

## Quick Start — Local Development

### Backend

#### Prerequisites
- Python 3.11+
- MongoDB running locally (`mongod`)
- Redis running locally (`redis-server`)

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set MONGODB_URL=mongodb://localhost:27017
#              set REDIS_URL=redis://localhost:6379/0
#              add your NEWSAPI_KEY and GNEWS_API_KEY

# Start the API server
uvicorn app:app --reload --port 8000
```

#### Start the Celery Worker (news pipeline)
```bash
# In a separate terminal (with venv activated)
cd backend
celery -A celery_worker worker --loglevel=info
```

#### Start Celery Beat (30-min scheduler)
```bash
# In a third terminal
cd backend
celery -A celery_worker beat --loglevel=info
```

#### Trigger an immediate news fetch (optional)
```bash
cd backend
python -c "
import asyncio
from celery_worker import _async_fetch_and_process
asyncio.run(_async_fetch_and_process())
print('Done!')
"
```

---

### Frontend

```bash
cd frontend
cp .env.example .env          # VITE_API_URL=http://localhost:8000

npm install
npm run dev
```

Frontend runs at **http://localhost:5173**

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/user/register` | Create account |
| POST | `/user/login` | Get JWT token |
| GET | `/user/me` | Current user profile |
| POST | `/user/preferences` | Update categories/language |
| GET | `/news/feed/{user_id}` | Personalised news feed |
| GET | `/news/{article_id}` | Single article detail |
| POST | `/news/translate` | Translate summary |
| POST | `/audio/generate` | Generate MP3 audio |
| GET | `/audio/{audio_id}` | Stream audio file |
| GET | `/health` | Health check |

Full interactive docs: **http://localhost:8000/docs**

---

## AI Pipeline Details

| Stage | Model | Notes |
|-------|-------|-------|
| Embeddings | `all-MiniLM-L6-v2` | 384-dim vectors, L2-normalised |
| Duplicate detection | Cosine similarity ≥ 0.85 | Compared against last 500 articles |
| Categorisation | `facebook/bart-large-mnli` | Zero-shot; swap for fine-tuned DistilBERT |
| Summarisation | `facebook/bart-large-cnn` | ~120-word abstractive summaries |
| Translation | `Helsinki-NLP/opus-mt-en-*` | 5 languages supported |
| TTS | `gTTS` | MP3 output via Google TTS |

---

## Supported Languages

| Code | Language |
|------|----------|
| `en` | English |
| `ta` | Tamil |
| `hi` | Hindi |
| `ar` | Arabic |
| `fr` | French |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGODB_URL` | `mongodb://localhost:27017` | MongoDB connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis URL |
| `NEWSAPI_KEY` | — | newsapi.org API key |
| `GNEWS_API_KEY` | — | gnews.io API key |
| `SECRET_KEY` | `change-me` | JWT signing secret |
| `DUPLICATE_THRESHOLD` | `0.85` | Semantic similarity cutoff |
| `SUMMARIZER_MODEL` | `facebook/bart-large-cnn` | HuggingFace model ID |

---

## Tech Stack

**Backend:** Python · FastAPI · Uvicorn · Motor (async MongoDB) · Celery · Redis  
**AI/NLP:** HuggingFace Transformers · Sentence-Transformers · NLTK · scikit-learn · gTTS  
**Frontend:** React 18 · TypeScript · Vite · Tailwind CSS · React Router  
**Database:** MongoDB  
**Infra:** Docker · Docker Compose · Nginx
