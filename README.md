# AI Smart Tax Planner & Optimizer

A full-stack, beginner-friendly Indian Income Tax planning web application built with **React.js + Tailwind CSS + Recharts** on the frontend and **Python FastAPI + SQLAlchemy + SQLite + ReportLab** on the backend.

> **Current Tax Year Ready:** Configured for **FY 2026-27 (AY 2027-28)** under the **Income-tax Act, 2025** (effective 1 April 2026), as well as **FY 2025-26 (AY 2026-27)** and **FY 2024-25 (AY 2025-26)**. All tax slabs, rebates, surcharge brackets, deduction caps, and HRA metro city lists live in [`backend/app/tax_rules.json`](backend/app/tax_rules.json) so they can be updated cleanly whenever legislation changes.

---

## Features

- **User Authentication & Security**: Registration, login/logout, `bcrypt` password hashing, `PyJWT` bearer tokens, strict Pydantic input validation, auto-masked PAN storage (`XXXXXX234F` — never stores full PAN/Aadhaar/bank details), and backend-only AI API keys.
- **Dashboard**: Interactive KPI cards (Annual Income, Estimated Tax Liability, Regime Savings, Selected Regime), Recharts **Old vs New Comparison Bar Chart**, **Income Composition Donut Chart**, top recommendations, and calculation history.
- **Income Tax Calculator**: Multi-section form covering Annual Salary, Basic/DA, HRA (Rule 2A with FY-specific 8-city metro expansion for FY 2026-27), Other Allowances, Employer NPS u/s 80CCD(2), Professional Tax, Business Income, Rental/House Property (Sec 24(b)), Interest Income, Other Income, and Chapter VI-A Deductions (`80C`, `80CCD(1B)`, `80D`, `80E`, `80G`, `80TTA/80TTB`).
- **Old vs New Tax Regime Comparison**: Side-by-side computation, winner recommendation & plain-English explanation, **break-even additional deduction** calculator, income sensitivity Area Chart (`₹6L`–`₹50L`), Section 87A rebate + exact **marginal relief**, surcharge + exact **marginal relief**, and slab-wise breakdowns.
- **Tax Optimization & Recommendations**: Ranked action cards with estimated ₹ tax savings, utilization progress bars, and clear badges separating **Works in Both Regimes** vs **Old Regime Only** deductions.
- **AI Tax Assistant (TaxPilot AI)**: Grounded chat interface supporting Google **Gemini** (`GEMINI_API_KEY`), **OpenAI-compatible** APIs (`OPENAI_API_KEY`), and an automatic **built-in rule-based advisory fallback** when no external key is set. Includes persistent chat history and disclaimers.
- **Tax Reports (PDF Export)**: One-click **ReportLab** PDF generation featuring a comparison bar chart, summary table, deduction eligibility table, slab breakdown, personalized recommendations, and printable browser view.
- **Profile & Settings**: Taxpayer details, age-bracket detection (`<60`, `60–79`, `80+`), HRA metro status, Light/Dark mode, default FY/regime preferences, and official tax rules reference viewer.

---

## Project Structure

```text
AI-SMART-TAX-PLANNER/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI REST API endpoints
│   │   ├── config.py          # Environment config (backend-only secrets)
│   │   ├── database.py        # SQLAlchemy + SQLite setup
│   │   ├── models.py          # Database tables (users, profiles, income, deductions, calculations, reports, chat)
│   │   ├── schemas.py         # Pydantic v2 validation schemas
│   │   ├── security.py        # bcrypt hashing & JWT auth dependencies
│   │   ├── tax_rules.json     # Configurable Indian income tax rules (FY 2024-25 to 2026-27)
│   │   ├── tax_engine.py      # Tax calculation, HRA Rule 2A, marginal relief, break-even & recommendations
│   │   ├── ai_assistant.py    # Gemini / OpenAI / built-in context-aware AI assistant
│   │   ├── pdf_report.py      # Executive ReportLab PDF generator with charts
│   │   └── seed.py            # Idempotent demo taxpayer seeding
│   ├── tests/
│   │   ├── test_tax_engine.py # Unit tests for slabs, rebates, marginal relief, HRA, NPS, 80TTB
│   │   └── test_api.py        # End-to-end FastAPI API integration tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/        # Layout, Sidebar, Theme toggle, shared UI primitives
│   │   ├── context/           # AuthContext, ThemeContext
│   │   ├── lib/               # API client, INR formatters
│   │   └── pages/             # Home, Auth, Dashboard, Calculator, Comparison, Optimization, Assistant, Reports, Profile, Settings
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── .env.example
├── start.ps1                  # One-command Windows launcher
└── README.md
```

---

## Demo Account

A sample Indian salaried taxpayer account is automatically seeded on first backend startup (`ENABLE_DEMO_USER=true`):

- **Email:** `demo@smarttax.in`
- **Password:** `Demo@2026!`
- **Profile:** Aarav Sharma · Age 31 · Bengaluru (50% HRA Metro in FY 2026-27)

You can click **"Try Demo Account"** directly on the Login page.

---

## Verified Indian Tax Provisions (Summary)

| Feature | FY 2026-27 (AY 2027-28) | FY 2025-26 (AY 2026-27) | FY 2024-25 (AY 2025-26) |
| :--- | :--- | :--- | :--- |
| **New Regime Std. Deduction** | ₹75,000 | ₹75,000 | ₹75,000 |
| **New Regime 87A Zero-Tax Limit** | ₹12,00,000 taxable (₹12.75L salaried) | ₹12,00,000 taxable (₹12.75L salaried) | ₹7,00,000 taxable (₹7.75L salaried) |
| **New Regime Employer NPS (80CCD(2))** | Up to 14% of Basic+DA (all sectors) | Up to 14% of Basic+DA (all sectors) | Up to 14% of Basic+DA |
| **Old Regime Std. Deduction** | ₹50,000 | ₹50,000 | ₹50,000 |
| **Old Regime 87A Rebate** | Up to ₹12,500 (taxable ≤ ₹5L) | Up to ₹12,500 (taxable ≤ ₹5L) | Up to ₹12,500 (taxable ≤ ₹5L) |
| **HRA 50% Metro Cities (Old)** | 8 cities (incl. Bengaluru, Hyderabad, Pune, Ahmedabad) | 4 cities (Delhi, Mumbai, Kolkata, Chennai) | 4 cities (Delhi, Mumbai, Kolkata, Chennai) |
| **Health & Education Cess** | 4% | 4% | 4% |

Sources: [Income Tax Department of India](https://www.incometaxindia.gov.in), [e-Filing Portal](https://www.incometax.gov.in), Finance Acts 2024–2026, and Income-tax Act, 2025.

---

## Local Setup & Running Instructions

### Option A: Quick Start (Windows PowerShell)

If this project environment has already set up `backend\.venv` and `frontend\node_modules`:

```powershell
.\start.ps1
```

Or run the two servers in separate terminals (see below).

### Option B: Manual Setup

#### 1. Backend (FastAPI + SQLite)

```powershell
cd backend

# Create virtual environment (if not already present)
python -m venv .venv

# Install dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Configure environment variables (optional — defaults work out of the box)
Copy-Item .env.example .env

# Run the backend server
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend URL: `http://127.0.0.1:8000`
Interactive API Docs (Swagger): `http://127.0.0.1:8000/docs`

> **Note:** On this Windows machine, Python 3.14 is available at `C:\ProgramData\anaconda3\python.exe`, and the backend virtual environment is already configured in `backend\.venv`.

#### 2. Frontend (React + Vite + Tailwind CSS + Recharts)

```powershell
cd frontend

# Install dependencies (use npm.cmd if PowerShell blocks npm.ps1)
npm.cmd install

# Optional environment overrides
Copy-Item .env.example .env

# Start development server
npm.cmd run dev
```

Frontend URL: `http://localhost:5173` (or `http://127.0.0.1:5173`)

> **Note:** Portable Node.js LTS (`v26.15.1`) is installed at `%LOCALAPPDATA%\Programs\nodejs`. If `npm` is not yet on your global PATH, prepend it in your PowerShell session:
> ```powershell
> $env:PATH = "$env:LOCALAPPDATA\Programs\nodejs;$env:PATH"
> ```

### Enabling Live AI (Optional)

By default, the AI Tax Assistant runs a **built-in context-aware rule-based TaxPilot engine** with zero API keys required. To switch to live LLM responses, add either key inside `backend/.env` and restart the backend:

```env
GEMINI_API_KEY=your_gemini_api_key_here
# OR
OPENAI_API_KEY=your_openai_api_key_here
```

---

## Running Tests

### Backend Tests (pytest)

```powershell
cd backend
$env:PYTHONPATH = "."
.\.venv\Scripts\pytest.exe -v
```

### Frontend Production Build Check

```powershell
cd frontend
$env:PATH = "$env:LOCALAPPDATA\Programs\nodejs;$env:PATH"
npm.cmd run build
```

---

## Deploy on Vercel

This repository is pre-configured for single-project **Vercel** deployment (`vercel.json` + `api/index.py` + root `requirements.txt`):

1. Push your changes to GitHub (`https://github.com/tbalaji343/AI-SMART-TAX-PLANNER`).
2. Go to [vercel.com/new](https://vercel.com/new) and import `tbalaji343/AI-SMART-TAX-PLANNER`.
3. Keep the detected **Root Directory** as `.` (Vercel reads `vercel.json` automatically to build `frontend/dist` and route `/api/*` to `api/index.py`).
4. Add Environment Variables in **Vercel Project Settings → Environment Variables**:
   - `JWT_SECRET_KEY`: a strong random string (at least 32 characters) — **recommended** so login tokens remain valid across serverless cold starts.
   - `ENABLE_DEMO_USER`: `true` (seeds `demo@smarttax.in` / `Demo@2026!`)
   - `GEMINI_API_KEY` *(optional)* or `OPENAI_API_KEY` *(optional)* for live LLM responses.
5. Click **Deploy**.

> **Storage Note:** On Vercel, SQLite runs inside ephemeral `/tmp/smarttax_data` (ideal for demos and instant deployment). PDF downloads automatically regenerate if a cold start occurs. For persistent multi-user production storage, connect a hosted PostgreSQL database (such as Neon or Supabase) and set `DATABASE_URL` in Vercel Environment Variables.

---

## Security Notes

- Passwords are hashed using **bcrypt** (`rounds=12`).
- Sessions use **HS256 JWT** access tokens with configurable expiry.
- AI provider API keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`) are read exclusively by the FastAPI backend and **never** sent to the browser.
- Full PAN values entered in Profile are automatically masked (`XXXXXX` + last 4 chars) before saving to SQLite.
- PDF download paths are sanitized and confined to `backend/data/reports/`.

---

## Disclaimer

This application is designed for **educational and tax-planning estimation purposes only**. Special-rate incomes (e.g., equity capital gains under Sections 111A/112/112A, virtual digital assets, lottery winnings) are excluded from the slab calculator. Always verify final tax computations with a qualified Chartered Accountant or the official Income Tax Department portal (`https://www.incometax.gov.in`) before filing your Income Tax Return (ITR).
