# FinGuard: Real-Time Anti-Money Laundering (AML) & Transaction Fraud Graph Analyzer

FinGuard is a state-of-the-art, production-ready full-stack banking compliance platform. It leverages a hybrid AI anomaly detection pipeline (Isolation Forest + PyTorch Autoencoder Neural Network), an extensible real-time AML rules engine, and network-based graph forensics (NetworkX + Cytoscape.js) to monitor and flag complex transactional threats like structuring (smurfing), circular loops, layering, and dormant account activations.

---

## 🛠️ Tech Stack

- **Frontend:** HTML5, CSS3 (Glassmorphism Dark Theme), Vanilla JavaScript, Chart.js, Cytoscape.js
- **Backend:** FastAPI (Python), Asyncio, Uvicorn, Motor (Async MongoDB Driver)
- **Database:** MongoDB (User accounts, transactions ledger, compliance alerts)
- **Caching:** Redis (Graph centrality calculation caching, user risk caches)
- **AI/ML:** PyTorch (Autoencoder Neural Network), Scikit-Learn (Isolation Forest), MinMaxScaler
- **Graph Forensic Math:** NetworkX (PageRank, Degree/Betweenness/Closeness Centrality, Cycle search)
- **Reports:** ReportLab (SAR PDF generation), CSV exports

---

## 📂 Codebase Directory Structure

```text
FinGuard/
├── app/
│   ├── auth/                   # JWT & Role-Based Access Control guards
│   ├── graph/                  # NetworkX topological calculations
│   ├── ml/                     # PyTorch & Sklearn models, training & scoring
│   ├── models/                 # MongoDB schemas and Pydantic validators
│   ├── routes/                 # API controllers (Auth, Tx, Alerts, Graph, ML, Reports)
│   ├── rules/                  # AML Heuristics (smurfing, rapid velocity, dormant)
│   ├── utils/                  # WebSockets, ReportLab PDF, and CSV exports
│   ├── config.py               # Pydantic global settings
│   ├── database.py             # MongoDB Motor & Redis clients
│   └── main.py                 # FastAPI orchestrator & WebSockets routes
├── frontend/                   # Client static dashboard files
│   ├── css/                    # Custom CSS (Glassmorphic dark design)
│   ├── js/                     # API client, Cytoscape logic, Chart updates
│   └── index.html              # Main dashboard view
├── requirements.txt            # Python dependencies
├── Dockerfile                  # API multi-stage container
├── docker-compose.yml          # Container orchestration (FastAPI + Mongo + Redis)
├── seed.py                     # Synthetic data generator & seeder
└── README.md                   # Installation & User Manual
```

---

## 🚀 Installation & Local Execution

### Prerequisites
- Python 3.10+ or Python 3.11
- MongoDB (Running locally on default port `27017` or remote URI)
- Redis (Optional, running locally on default port `6379`)

### Steps

1. **Clone & Navigate:**
   ```bash
   cd FinGuard
   ```

2. **Install Python Packages:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables (Optional):**
   Create a `.env` file or export env variables:
   ```bash
   MONGODB_URL=mongodb://localhost:27017
   REDIS_URL=redis://localhost:6379
   JWT_SECRET_KEY=your_super_secret_jwt_key
   ```

4. **Seed the Database & Train ML Models:**
   Generate 10,000 synthetic transaction records, seed accounts, and fit the Isolation Forest and PyTorch Autoencoder:
   ```bash
   python seed.py
   ```

5. **Start the FastAPI Server:**
   ```bash
   python -m uvicorn app.main:app --reload
   ```

6. **Access Portal:**
   Open [http://localhost:8000](http://localhost:8000) in your web browser.

---

## 🐳 Docker Deployment (Fastest Setup)

Make sure Docker and Docker Compose are installed on your machine.

1. **Spin up Services:**
   This command starts the FastAPI app, MongoDB, and Redis containers in an isolated network:
   ```bash
   docker-compose up --build -d
   ```

2. **Execute Seeding & Initial Training:**
   Run the seeding script inside the running FastAPI container to populate MongoDB and fit the models:
   ```bash
   docker exec -it finguard-web python seed.py
   ```

3. **Browse Dashboard:**
   Open [http://localhost:8000](http://localhost:8000).

---

## 🔐 Authentication & Portal Logins

The database seeder configures the following default user logins:

| Username | Password | Role | Capabilities |
| :--- | :--- | :--- | :--- |
| **admin** | `admin123` | **Admin** | Full system operations, ML model retraining, view everything |
| **officer** | `officer123` | **Compliance Officer** | Escalating/Resolving active alerts, exporting PDF/CSV reports, view everything |
| **auditor** | `auditor123` | **Auditor** | Read-only access to dashboard charts, graph analysis, and transaction lists |

---

## 📊 Core AML Rules Engine Heuristics

Every incoming transaction is evaluated on 6 core heuristic filters:
1. **Large Amount Wire:** Amount $\ge \$50,000.00$.
2. **Structuring (Smurfing):** Amount between $\$9,000.00$ and $\$9,999.99$ to bypass the CTR limit.
3. **Velocity Transfer:** Sender makes $> 3$ transfers in a $60$-second window.
4. **Cross-Border:** Sender country differs from receiver country.
5. **Circular Flow Loop:** Completes a directed loop (e.g., $A \to B \to C \to A$) detected by NetworkX.
6. **Dormant Activation:** First transfer on an account after $\ge 30$ days of complete silence.

---

## 🧬 AI Model Pipeline

- **Isolation Forest:** Fits decision boundaries around standard features. Measures feature isolation distance to flag anomalies.
- **Autoencoder Neural Network:** Formulated in PyTorch with a $6 \to 12 \to 3 \to 12 \to 6$ feedforward architecture. Evaluates Mean Squared Reconstruction Error (MSE) to flag atypical flows.
- **Combined Risk Rating:** Merges Isolation Forest and Autoencoder scores with heuristic flags to assign a unified $0-100$ scale.
