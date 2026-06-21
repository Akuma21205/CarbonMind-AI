# CarbonMind AI 🌿

**AI-powered personal carbon footprint coach for India.**  
Track your CO₂ emissions, get personalized AI recommendations, and build eco-friendly habits — all powered by Gemini 2.5 Flash and LangGraph multi-agent orchestration.

🚀 **Live Deployment Links:**
- **Web App:** [https://carbonmind-ai-3a574.web.app](https://carbonmind-ai-3a574.web.app)
- **API Docs:** [https://carbonmind-backend-219058451521.us-central1.run.app/docs](https://carbonmind-backend-219058451521.us-central1.run.app/docs)

📖 **Deep Dive:** Check out the [Full Detailed Project Summary](PROJECT_SUMMARY.md) for a comprehensive breakdown of the challenge, solution, and evaluation metrics.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│  React + Vite Frontend (TypeScript)                     │
│  Firebase Auth → Google Sign-In                         │
└─────────────────┬───────────────────────────────────────┘
                  │ HTTPS / REST + SSE
┌─────────────────▼───────────────────────────────────────┐
│  FastAPI Backend (Python 3.12)                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │  LangGraph Multi-Agent Orchestrator              │   │
│  │  ├── Profile Agent    (Gemini function calling)  │   │
│  │  ├── Planner Agent   (Gemini function calling)   │   │
│  │  ├── Insight Agent   (Gemini streaming)          │   │
│  │  └── Simulation Agent (Gemini function calling)  │   │
│  └──────────────────────────────────────────────────┘   │
│  SQLite (async SQLAlchemy) + Firebase Admin SDK         │
│  India MoEFCC 2023 emission factors (local JSON)        │
└─────────────────────────────────────────────────────────┘
```

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔢 **Carbon Calculator** | Deterministic math using India MoEFCC 2023 emission factors across 5 domains: transport, energy, food, shopping, waste |
| 🤖 **AI Profile Agent** | Gemini 2.5 Flash interprets raw numbers and generates a structured `CarbonProfile` via function calling |
| 🗺️ **Goal Planner** | AI generates a personalized 4-week CO₂ reduction action plan with INR savings estimates |
| 💬 **AI Chat Coach** | Real-time SSE-streamed coaching with conversation memory and profile context |
| 📸 **Vision Upload** | Upload electricity bills or fuel receipts — Gemini Vision extracts usage data automatically |
| 🗺️ **Commute Map** | Google Maps Distance Matrix API computes route distances for transport logging |
| 🔥 **Streaks & Badges** | Gamified engagement with 5 milestone badges and daily logging streak tracking |
| 🎯 **Simulation** | What-if scenario analysis to project CO₂/INR savings before committing to changes |

---

## 🛠️ Tech Stack

### Backend
- **FastAPI** 0.115+ with async lifespan
- **SQLAlchemy 2.0** (async) + **aiosqlite** (SQLite)
- **Firebase Admin SDK** — JWT token verification
- **LangGraph 0.2+** — multi-agent state machine
- **Google GenAI SDK** — Gemini 2.5 Flash (function calling + streaming)
- **slowapi** — Rate limiting on AI endpoints
- **Pydantic v2** — Schema validation + OpenAPI generation
- **structlog** — Structured request/response logging

### Frontend
- **React 18** + **TypeScript**
- **Vite** — fast build tooling
- **Firebase SDK** — Google Sign-In (client-side)
- **Recharts** — CO₂ trend charts
- **Lucide React** — icons

---

## 🚀 Getting Started

### Prerequisites
- Python 3.12+
- Node.js 20+
- A Google Firebase project (for auth)
- A Google Gemini API key

### 1. Clone & set up environment variables

**Backend** — copy and fill `.env`:
```bash
cd backend
cp .env.example .env
```

`.env` variables:
```
GEMINI_API_KEY=your_gemini_api_key_here
DATABASE_URL=sqlite+aiosqlite:///./carbonmind.db
SECRET_KEY=generate-a-long-random-string-here
FIREBASE_CREDENTIALS_PATH=your-firebase-adminsdk.json
GOOGLE_MAPS_API_KEY=your_google_maps_key_here
ALLOWED_ORIGINS=http://localhost:5173
DEBUG=false
```

**Frontend** — copy and fill `.env`:
```bash
cd frontend
cp .env.example .env
```

`.env` variables:
```
VITE_API_BASE_URL=http://localhost:8000
VITE_FIREBASE_API_KEY=...
VITE_FIREBASE_AUTH_DOMAIN=...
VITE_FIREBASE_PROJECT_ID=...
VITE_FIREBASE_APP_ID=...
```

### 2. Run the Backend

```bash
cd backend

# Option A — with uv (recommended)
uv sync
uv run uvicorn app.main:app --reload --port 8000

# Option B — with pip
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API will be live at `http://localhost:8000`.  
OpenAPI docs: `http://localhost:8000/docs`

### 3. Run the Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend at `http://localhost:5173`.

### 4. Run Tests

```bash
cd backend
pytest tests/ -v
```

---

## 📡 API Reference

### Auth
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/sync` | Sync Firebase user to local DB |
| `GET` | `/api/auth/me` | Get current user profile |

### Carbon
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/carbon/calculate` | Calculate CO₂ footprint (runs Profile Agent) |
| `GET` | `/api/carbon/history` | Get last N carbon logs |

### Goals
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/goals/create` | Generate 4-week action plan (Planner Agent) |
| `GET` | `/api/goals/active` | Get current active goal |
| `POST` | `/api/goals/{id}/toggle/{action_id}` | Mark action complete/incomplete |
| `DELETE` | `/api/goals/{id}` | Deactivate a goal |

### Chat
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/chat/message` | Stream AI coaching response (SSE) |

### Simulation
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/simulation/run` | What-if scenario analysis |

### Vision
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/vision/parse-document` | Extract usage data from bill/receipt image |

### Maps
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/maps/distance` | Compute commute distance via Google Maps |

### Health
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check |

---

## 🔒 Security

- **Authentication**: Firebase ID tokens verified server-side via Firebase Admin SDK on every protected request
- **Authorization**: Every data-access query is scoped to `current_user.id` — no cross-user data leakage possible
- **Rate Limiting**: AI endpoints (`/calculate`, `/chat`, `/goals/create`, `/simulation`) are rate-limited via slowapi
- **CORS**: `ALLOWED_ORIGINS` is configurable via environment variable (not wildcarded in production)
- **Input Validation**: All inputs validated with Pydantic v2 before reaching business logic
- **File Upload**: Content-type and size validated before Gemini Vision processing

---

## 📊 Emission Factors

All calculations use the **India MoEFCC 2023** dataset stored at `emission_factors/india_moefcc_2023.json`, covering:
- **Transport**: 15+ modes (car, metro, bus, flights, bicycle, etc.)
- **Energy**: India national grid (0.716 kg CO₂e/kWh) + state-wise factors + cooking fuels
- **Food**: 20+ food items (Our World in Data / Poore & Nemecek 2018)
- **Shopping**: Fast fashion, electronics, delivery packaging
- **Waste**: Landfill, recycling, composting factors

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run only calculator tests (no external dependencies)
pytest tests/test_carbon_calculator.py -v

# Run schema validation tests
pytest tests/test_schemas.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=term-missing
```

---

## 📁 Project Structure

```
promptwar-ch3/
├── backend/
│   ├── app/
│   │   ├── agents/          # Gemini-powered LangGraph agents
│   │   │   ├── profile_agent.py
│   │   │   ├── planner_agent.py
│   │   │   ├── insight_agent.py
│   │   │   └── simulation_agent.py
│   │   ├── api/             # FastAPI route handlers
│   │   │   ├── routes_auth.py
│   │   │   ├── routes_carbon.py
│   │   │   ├── routes_chat.py
│   │   │   ├── routes_goals.py
│   │   │   ├── routes_simulation.py
│   │   │   ├── routes_streaks.py
│   │   │   └── routes_vision.py
│   │   ├── core/            # Config, logging, middleware, security
│   │   ├── db/              # SQLAlchemy async models
│   │   ├── models/          # Pydantic schemas
│   │   ├── orchestrator/    # LangGraph state machine
│   │   └── services/        # Carbon calculator, Maps service
│   ├── tests/               # Pytest test suite
│   └── requirements.txt
├── emission_factors/
│   └── india_moefcc_2023.json   # 600+ emission factors
└── frontend/
    ├── src/
    │   ├── components/      # Reusable UI components
    │   ├── contexts/        # React Context (Auth)
    │   ├── pages/           # Route-level page components
    │   └── services/        # API client
    └── package.json
```

---

## 📄 License

© 2024 CarbonMind AI. All rights reserved.
