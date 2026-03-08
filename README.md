# 📈 MarketLens

> **Real-Time Event-to-Price Causal Engine** — Built for Webathon 4.0

A sophisticated market anomaly detection system that identifies statistical price anomalies and generates grounded causal narratives using a **Gemini-powered Hybrid NLP pipeline**.

---

## 🚀 Setup

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **PostgreSQL 15+**
- **Google AI API Key** ([Get one here](https://aistudio.google.com/apikey))

### 1. Clone & Navigate

```bash
git clone https://github.com/your-repo/marketlens.git
cd MarketLens
```

### 2. Backend Setup

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv

# Activate venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY
```

### 3. Database Setup

**Option A: Docker (Recommended)**

```bash
docker run -d --name marketlens_db \
  -e POSTGRES_USER=Cool \
  -e POSTGRES_PASSWORD=Jayanth \
  -e POSTGRES_DB=marketlens \
  -p 5432:5432 \
  -v marketlens_data:/var/lib/postgresql \
  postgres
```

**Option B: Local PostgreSQL**

```bash
# Create PostgreSQL database
createdb marketlens

# Or using psql:
psql -U postgres -c "CREATE DATABASE marketlens;"
```

### 4. Frontend Setup

```bash
cd ../frontend
npm install
```

---

## ▶️ Run

### Quick Start (Both Servers)

**Windows (PowerShell):**

```powershell
.\run_all.ps1
```

**Linux/Mac (Bash):**

```bash
chmod +x run_all.sh
./run_all.sh
```

### Manual Start

**Backend** (Terminal 1):

```bash
cd backend
venv\Scripts\activate      # Windows
source venv/bin/activate   # Linux/Mac
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend** (Terminal 2):

```bash
cd frontend
npm run dev
```

### Access Points

| Service | URL |
|---------|-----|
| 🖥️ Dashboard | <http://localhost:5173> |
| 📡 API Docs | <http://localhost:8000/docs> |
| 🔌 WebSocket | ws://localhost:8000/ws/alerts |
| ❤️ Health Check | <http://localhost:8000/health> |

---

## 🛠️ Tech Stack

### Why Gemini Flash-Lite?

We chose **Gemini 2.0 Flash-Lite** for our NLP pipeline because:

1. **Speed**: Sub-200ms latency — critical for real-time market alerts
2. **Cost-Effective**: Optimized for high-throughput scenarios (60-second polling across 50+ tickers)
3. **Structured Output**: Excellent at generating consistent JSON narratives with causal reasoning
4. **Context Window**: 1M tokens allows ingesting full corporate filings + historical context
5. **Grounding**: Native ability to distinguish correlation vs. causation in financial events

### Why Regex + Gemini Hybrid?

Our pipeline uses a **two-stage architecture**:

| Stage       | Engine              | Purpose                                                |
| ----------- | ------------------- | ------------------------------------------------------ |
| **Stage 1** | Regex Extraction    | Deterministic entity extraction (ORG, MONEY, PERCENT)  |
| **Stage 2** | Gemini Flash        | Generative causal narrative synthesis                  |

**Benefits:**

- **Reliability**: Regex provides consistent, reproducible entity extraction
- **Creativity**: Gemini generates human-readable causal explanations
- **Fallback**: If Gemini API fails, we still have extracted entities for basic alerts
- **Cost**: Entity extraction offloaded to local regex = fewer Gemini tokens consumed

### Full Stack Summary

| Layer        | Technology         | Rationale                           |
| ------------ | ------------------ | ----------------------------------- |
| **Frontend** | React 18 + Vite    | Fast HMR, modern tooling            |
| **Charts**   | D3.js v7           | Professional candlestick rendering  |
| **Styling**  | Tailwind CSS       | Rapid dark-theme prototyping        |
| **Backend**  | FastAPI            | Async-first, auto-docs, type hints  |
| **Database** | PostgreSQL + asyncpg | ACID compliance, async performance |
| **NLP**      | Regex + Gemini     | Hybrid deterministic + generative   |
| **Market Data** | yfinance | Free, reliable NSE/BSE data |
| **Scraping** | httpx + BeautifulSoup4 | Async corporate filings extraction |
| **Real-Time** | WebSockets | Sub-second alert delivery |

---

## 📄 License

MIT License — Built with ❤️ for Webathon 4.0
