# AI Audit System

An AI-powered multi-scanner security audit system with a web UI. It combines **LangChain agents**, **Semgrep static analysis**, **pattern-based invariant detection**, and a **RAG knowledge base** to find security vulnerabilities in code.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Web UI (React)                        │
│   Dashboard │ Submit Audit │ Report │ Knowledge │ Review  │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP / WebSocket
┌────────────────────────▼────────────────────────────────┐
│                  FastAPI Backend                          │
│                                                          │
│  ┌─────────────────────────────────────────────────┐    │
│  │              Scanner Engine                      │    │
│  │  Planner → [Invariant | ProjectType | LLM |     │    │
│  │             MultiAgent | RAG] → Dedup →          │    │
│  │             Validator → Enhancer → Report        │    │
│  └─────────────────────────────────────────────────┘    │
│                                                          │
│  ┌─────────────────────────────────────────────────┐    │
│  │              Feedback System                     │    │
│  │  Knowledge Base │ Benchmark Engine │ Review Svc  │    │
│  └─────────────────────────────────────────────────┘    │
│                                                          │
│  SQLite (audit.db) │ Semgrep Rules                       │
└─────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.10+ | [python.org](https://python.org) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| npm | 8+ | bundled with Node.js |

### 1. Clone & Enter Project

```bash
git clone <repo-url>
cd insight_new
```

### 2. Configure Backend

```bash
cd backend
cp .env.example .env
```

Edit `.env`:

```dotenv
# Required for AI-powered scanners (LLM, Multi-Agent, RAG)
OPENAI_API_KEY=sk-your-openai-key-here

# Or use Anthropic Claude instead
# ANTHROPIC_API_KEY=your-anthropic-key-here

# Which model to use (gpt-4o-mini is cheaper, gpt-4o is more accurate)
PRIMARY_LLM_MODEL=gpt-4o-mini

# Leave other settings as defaults for local development
```

> **Note**: The system works **without** an API key using only the Invariant Scanner and Project Type Scanner (Semgrep). Add an API key to also enable the LLM, Multi-Agent, and RAG scanners.

### 3. Install & Start Backend

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Start the API server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The backend will:
- Automatically create the SQLite database (`backend/audit.db`) on first run
- Seed checklist items for DeFi, NFT, and generic project types
- Print whether LLM support is available

You should see:
```
INFO: Application startup complete.
INFO: Starting AI Audit System...
INFO: Database initialized. LLM available: True
```

API docs available at: **http://localhost:8000/docs**

### 4. Install & Start Frontend

Open a **new terminal**:

```bash
cd frontend-app

# Copy environment config
cp .env.example .env

# Install dependencies
npm install

# Start development server
npm run dev
```

The UI will be available at: **http://localhost:5173**

---

## Usage

### Run Your First Audit

1. Open **http://localhost:5173**
2. Click **New Audit** in the sidebar
3. Enter a local file or directory path (e.g., `/path/to/your/contract.sol`)
4. Select project type (or leave as auto-detect)
5. Click **Start Security Audit**
6. Watch real-time progress — results appear automatically when done

### Supported File Types

| Language | Extensions |
|----------|-----------|
| Solidity | `.sol` |
| Python | `.py` |
| JavaScript | `.js`, `.jsx` |
| TypeScript | `.ts`, `.tsx` |
| Go | `.go` |
| Rust | `.rs` |
| Java | `.java` |

### Scanner Capabilities

| Scanner | Requires LLM | Description |
|---------|-------------|-------------|
| **Invariant Scanner** | No | Pattern-based detection (reentrancy, tx.origin, etc.) |
| **Project Type Scanner** | No | Semgrep rule-based (DeFi/NFT/common rules) |
| **LLM Scanner** | Yes | AI security analysis with Chain-of-Thought |
| **Multi-Agent Scanner** | Yes | 3 AI agents: Attacker/Defender/Logic perspectives |
| **RAG Scanner** | Yes | Knowledge base semantic similarity matching |

---

## Project Structure

```
insight_new/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── main.py             # FastAPI app entry point
│   │   ├── config.py           # Settings (reads .env)
│   │   ├── db.py               # SQLite setup & DB init
│   │   ├── scanner/            # Scanner engine
│   │   │   ├── engine.py       # Orchestrator (main pipeline)
│   │   │   ├── planner/        # Scan strategy planner
│   │   │   ├── scanners/       # 5 scanner implementations
│   │   │   ├── dedup/          # Deduplication
│   │   │   ├── validator/      # 4-stage validator
│   │   │   └── enhancer/       # Report enhancer
│   │   ├── feedback/           # Feedback loop
│   │   │   ├── knowledge/      # Knowledge base
│   │   │   ├── benchmark/      # Metrics engine
│   │   │   └── review/         # Expert review service
│   │   ├── api/v1/             # REST API endpoints
│   │   └── services/           # Business services
│   ├── requirements.txt
│   └── .env.example
│
├── frontend-app/               # React frontend
│   ├── src/
│   │   ├── pages/              # 6 UI pages
│   │   │   ├── Dashboard/      # Audit history & stats
│   │   │   ├── AuditSubmit/    # Submit new audit
│   │   │   ├── AuditProgress/  # Real-time scan progress
│   │   │   ├── AuditReport/    # Results visualization
│   │   │   ├── KnowledgeBase/  # Vulnerability library
│   │   │   ├── Benchmark/      # Metrics dashboard
│   │   │   └── ExpertReview/   # Human annotation desk
│   │   ├── services/api.ts     # API client
│   │   ├── stores/             # Zustand state
│   │   └── hooks/              # WebSocket hook
│   └── .env.example
│
├── rules/                      # Semgrep rules
│   ├── common/                 # Generic rules (reentrancy, injection, etc.)
│   ├── defi/                   # DeFi-specific rules
│   └── nft/                    # NFT-specific rules
│
└── docs/
    ├── AI_Audit_Design_Specification.md
    ├── Feature_Design_Specification.md
    └── Architecture_Specification.md
```

---

## API Reference

Base URL: `http://localhost:8000/api/v1`

Interactive docs: **http://localhost:8000/docs**

### Audit Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/audit/submit` | Submit audit with local path |
| `POST` | `/audit/upload` | Upload and audit a file |
| `GET` | `/audit/list` | List audit tasks |
| `GET` | `/audit/{id}/status` | Get task status |
| `GET` | `/audit/{id}/report` | Get full report |
| `WS` | `/audit/ws/{id}/progress` | Real-time progress WebSocket |

### Knowledge Base

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/knowledge/vulnerabilities` | List all vulnerabilities |
| `POST` | `/knowledge/vulnerabilities` | Add vulnerability |
| `GET` | `/knowledge/search?q=...` | Semantic search |
| `GET` | `/knowledge/checklists/{type}` | Get checklist by type |

### Feedback System

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/benchmark/metrics/trend` | Metric trends |
| `GET` | `/review/tasks` | Review task queue |
| `POST` | `/review/tasks/{id}/annotate` | Submit expert annotation |
| `GET` | `/review/stats` | Review statistics |

### Example: Submit an Audit via curl

```bash
curl -X POST http://localhost:8000/api/v1/audit/submit \
  -H "Content-Type: application/json" \
  -d '{
    "target_path": "/path/to/your/contract.sol",
    "project_type": "defi",
    "scan_depth": "standard"
  }'
```

### Example: Upload a File

```bash
curl -X POST http://localhost:8000/api/v1/audit/upload \
  -F "file=@contract.sol" \
  -F "project_type=defi"
```

---

## Adding Custom Semgrep Rules

Add YAML rule files to the `rules/` directory:

```yaml
# rules/common/my-custom-rule.yaml
rules:
  - id: my-custom-vulnerability
    pattern: |
      $VAR.dangerous_function($INPUT)
    message: "Dangerous function called with user input"
    severity: HIGH
    languages: [python]
    metadata:
      category: injection
```

Rules are automatically picked up on the next scan.

---

## Adding Knowledge to the Knowledge Base

Via the UI: **Knowledge Base** page → **Add Vulnerability**

Via API:

```bash
curl -X POST http://localhost:8000/api/v1/knowledge/vulnerabilities \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Flash Loan Price Manipulation",
    "category": "price_manipulation",
    "severity": "critical",
    "description": "Attacker uses flash loans to manipulate AMM spot price",
    "fix_guidance": "Use TWAP oracle instead of spot price"
  }'
```

Confirmed findings from audits are automatically added to the knowledge base.

---

## Configuration Reference

All settings are in `backend/.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | OpenAI API key (enables LLM scanners) |
| `ANTHROPIC_API_KEY` | — | Anthropic API key (alternative to OpenAI) |
| `PRIMARY_LLM_MODEL` | `gpt-4o-mini` | Model to use for LLM scanning |
| `DATABASE_URL` | `sqlite+aiosqlite:///./audit.db` | Database path |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Allowed frontend origins |
| `SECRET_KEY` | `dev-secret-key` | JWT secret (change in production) |

---

## Troubleshooting

**Backend won't start:**
```bash
# Make sure you're in the backend directory
cd backend
# Check Python version (needs 3.10+)
python3 --version
# Reinstall dependencies
pip install -r requirements.txt
```

**Semgrep rules not working:**
```bash
# Verify semgrep is installed
semgrep --version
# Test a rule manually
semgrep scan --config ../rules/common/ /path/to/file
```

**Frontend can't connect to backend:**
- Make sure backend is running on port 8000
- Check `frontend-app/.env` has `VITE_API_URL=http://localhost:8000/api/v1`
- Check CORS_ORIGINS in `backend/.env` includes `http://localhost:5173`

**LLM scanner not running:**
- Check `OPENAI_API_KEY` is set in `backend/.env`
- The `/health` endpoint shows `"llm_enabled": true/false`
- Without an API key, only Invariant and Project Type scanners run

---

## Building for Production

### Frontend

```bash
cd frontend-app
npm run build
# Static files are in frontend-app/dist/
# Serve with: npx serve dist -p 3000
# Or any static file server (nginx, caddy, etc.)
```

### Backend

```bash
cd backend
# Use multiple workers for production
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Nginx Example (Optional)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # Frontend static files
    location / {
        root /path/to/frontend-app/dist;
        try_files $uri $uri/ /index.html;
    }

    # Backend API + WebSocket
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
    }

    location /api/v1/audit/ws/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```
