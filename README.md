# LoanCompare

A Slovenian bank loan comparison tool that calculates amortization schedules across 7 banks and recommends the cheapest option.

## Project Structure

```
LoadAdvisorFix/
├── api/                        # FastAPI backend (optional — for live scraping)
│   ├── app/
│   │   ├── main.py             # API endpoints
│   │   ├── models.py           # Pydantic data models
│   │   ├── scrapers.py         # Per-bank scrapers with fallback data
│   │   └── services.py         # Comparison engine & recommendation logic
│   └── requirements.txt
└── frontend/                   # Flask server-rendered UI
    ├── app.py                  # Routes, bank data, loan math
    ├── requirements.txt
    └── templates/
        ├── layout.html         # Base template (nav, footer, Tailwind CDN)
        ├── home.html           # Calculator form + bank partner cards
        ├── compare.html        # Side-by-side comparison with bar chart
        ├── recommend.html      # Single best-pick recommendation
        └── 404.html            # Error page
```

## Quick Start

### Frontend (Flask)

```bash
cd LoadAdvisorFix/frontend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
python app.py
```

Opens at **http://localhost:3000**

### Backend API (FastAPI) — Optional

The frontend runs standalone with hardcoded bank rates. The backend provides live scraping and a REST API.

```bash
cd LoadAdvisorFix/api
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs at **http://localhost:8000/docs**

## How It Works

### Loan Math

Monthly payments use the standard annuity formula:

```
P = A × r(1+r)^N / ((1+r)^N − 1)
```

Where `A` = principal, `r` = monthly nominal rate, `N` = term in months.

### Banks

| Bank | Nominal Rate | Effective Rate |
|------|-------------|----------------|
| Nova KBM | 3.79% | 3.89% |
| BKS Bank | 5.69% | 5.85% |
| Intesa Sanpaolo | 5.69% | 5.85% |
| Gorenjska Banka | 5.79% | 5.96% |
| Deželna Banka | 6.09% | 6.27% |
| Addiko Bank | 6.29% | 6.49% |
| Hranilnica LON | 6.59% | 6.80% |

### Pages

- **`/`** — Home page with loan calculator (amount slider €1k–€100k, term 6–360 months, loan type selector) and market overview stats
- **`/compare?amount=20000&termMonths=60&loanType=consumer`** — Side-by-side comparison with bar chart, ranked by total cost
- **`/recommend?amount=20000&termMonths=60&loanType=consumer`** — Single best-pick recommendation with reasoning and alternatives

### Parameters

| Parameter | Min | Max | Default |
|-----------|-----|-----|---------|
| `amount` | €1,000 | €100,000 | €20,000 |
| `termMonths` | 6 | 360 | 60 |
| `loanType` | `consumer`, `mortgage`, `car`, `student` | — | `consumer` |

## Tech Stack

- **Frontend:** Python 3.12+, Flask 3.0, Jinja2, Tailwind CSS (CDN)
- **Backend (optional):** Python 3.12+, FastAPI 0.110, Pydantic 2.6, httpx 0.27
- **Styling:** Tailwind CSS via CDN, Plus Jakarta Sans + Space Mono fonts
- **Charts:** Pure CSS bar charts (no JS charting library)

## License

MIT
