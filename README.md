# Twiggy Genie

**An AI-powered food discovery and ordering assistant**  
Built for the **India AI Open – AI Engineer Build Challenge**.

Twiggy Genie helps customers discover restaurants, find dishes that match their preferences, manage a cart, preview an order, and interact with a conversational AI assistant. The assistant uses Google Gemini and Model Context Protocol (MCP) tools to work with the commerce API.

## Highlights

- Conversational food discovery with follow-up questions and multi-turn context.
- Restaurant and menu search with city, cuisine, dietary, price, preparation-time, and allergen filters.
- Customer accounts and profiles, including saved delivery details, dietary preferences, and allergens.
- Per-customer carts, order previews, checkout, and order lifecycle tracking.
- MCP tools for restaurant search, menu retrieval, cart operations, and order management.
- Order placement guarded by an explicit customer-approval check, with an additional confirmation step for orders above ₹2,000.
- Evaluation scripts for sample customer intents, automated checks, tool-call counts, token usage, latency, and estimated API cost.

## Milestones

### M1 — Authentication and customer profiles
- Customer registration and login.
- Authenticated customer profiles.
- Saved city, delivery address, dietary preferences, and allergies.
- Customer-specific carts and order history.

### M2 — Commerce backend
- FastAPI-based commerce API.
- Restaurant and dish search with filters.
- Menu retrieval and cart management.
- Order preview, checkout, and order lifecycle tracking.
- Estimated delivery time based on preparation time and approximate travel distance.
- Restaurant availability validation.

### M3 — MCP server
- Eight MCP commerce tools.
- Authenticated API requests.
- Restaurant search and menu retrieval.
- Cart operations and order management.
- Confirmation validation before order placement.

### M4 — Genie AI agent
- Gemini-powered conversational assistant.
- Natural-language food discovery and clarification.
- Multi-turn conversation context.
- MCP tool integration.
- Order preview before placement.
- Explicit customer confirmation before ordering.

### M5 — Safety and guardrails
- Dietary preference and Jain-food catalogue restrictions.
- Allergen exclusion filters.
- Budget-aware dish selection and order checks.
- Additional confirmation for orders exceeding ₹2,000.
- Prompt-injection protection for untrusted restaurant data.
- Delivery-address validation.

### M6 — Evaluation
- Evaluation against 40 sample customer intents.
- Task-success and automated constraint checks.
- MCP tool-call metrics, token usage, and response latency.
- Configurable estimated API-cost reporting.

## Technology stack

| Area | Technology |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL (Neon), SQLAlchemy |
| AI model | Google Gemini |
| Tool integration | Model Context Protocol (MCP) |
| Authentication | Bearer-token authentication |
| Evaluation | Python |

## Dataset

The project includes a local catalogue containing:

- 120 restaurants.
- 3,000 dishes (25 dishes per restaurant).
- Six Indian cities: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune.
- 40 sample customer intents for evaluation.

The local restaurant and dish catalogue is used as supplied by the competition project. Do not run data-import or reset scripts against an existing evaluation database unless you intentionally want to recreate its contents.

## Project structure

```text
twiggy-genie/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   ├── mcp/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── main.py
│   │   ├── models.py
│   │   └── database.py
│   ├── data/
│   │   └── raw/
│   ├── scripts/
│   │   └── evaluate.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── package.json
└── README.md
```

## Prerequisites

- Python 3.10 or later.
- Node.js and npm.
- A Google Gemini API key.
- Git, if cloning the repository.

## Setup and run (Windows PowerShell)

### 1. Clone the repository

```powershell
git clone https://github.com/SwarajPadar/twiggy-genie.git
cd twiggy-genie
```

### 2. Configure and start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and add your own Gemini API key and any other required local secrets. Keep `.env` private; never commit it or paste its contents into issue reports.

Start the backend from the `backend` directory:

```powershell
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000` and the interactive API documentation is at `http://127.0.0.1:8000/docs`.

### 3. Start the frontend

Open a second PowerShell terminal from the project root:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

## Run the 40-intent evaluator

Start the backend first. Then open a PowerShell terminal in the `backend` directory and run:

```powershell
$env:PYTHONPATH = (Get-Location).Path
.\.venv\Scripts\python.exe -u .\scripts\evaluate.py 2>&1 | Tee-Object -FilePath .\evaluation_40_results.txt
```

The evaluator uses the configured evaluation account and executes the intents in `scripts/evaluate.py`. The output is saved to `backend/evaluation_40_results.txt` so individual test results and the final summary can be reviewed. Evaluation calls use the configured Gemini API key and may consume API quota.

## Recorded evaluation result

The following is the **previous completed 40-intent run**, recorded on 27 December 2026. A subsequent rerun was started, but its final aggregate results were not yet available when this README was prepared.

| Metric | Recorded result |
|---|---:|
| Intents completed | 40 / 40 |
| Test execution errors | 0 |
| Scored task successes | 36 / 39 (92.31%) |
| Automated checks passed | 59 / 62 (95.16%) |
| Automated checks failed | 3 |
| Constraint checks | 38 |
| Constraint violations | 0 |
| Average MCP tool calls | 2.62 |
| Average response latency | 41.06 seconds |
| Total tokens reported | 774,886 |

**How to interpret these results:** one of the 40 completed intents was not included in the scored-task denominator. The three failed automated checks are distinct from constraint violations; the run recorded zero violations across its 38 constraint checks. Dietary suitability also requires manual review and is not proven solely by a passing automated score.

**API-cost note:** the evaluator's displayed cost is only an estimate based on configured per-token rates. In the recorded run, the configured Gemini input and output rates were both set to `0`, so the displayed `$0` is not evidence that the provider made no billable usage. Check the provider account's usage and billing data for actual charges.

## Important limitations

- Jain-friendly and allergen information comes from catalogue metadata. It is not independent verification of ingredients, kitchen practices, or cross-contact. Customers should confirm critical dietary requirements directly with the restaurant.
- Delivery-time estimates are approximate and are not live traffic or courier-tracking guarantees.
- Multi-turn chat context is currently sent by the frontend with each request (up to the configured recent-message limit); it is not a durable server-side conversation record.
- The current order-approval flow is an MVP guardrail. Part of the conversational approval check relies on client-supplied chat history, so it is not equivalent to a tamper-proof, server-managed approval state. A production deployment should store pending previews and approval state server-side and bind approval to the exact order contents.
- The evaluation is a development benchmark over the supplied sample intents, not a guarantee of production reliability.

## Security notes

- Store API keys and signing secrets only in local environment files or a secrets manager.
- Never commit `.env`, access tokens, or other credentials.
- Use a unique, strong signing secret outside local development.
- Do not treat restaurant descriptions or other external catalogue text as trusted instructions for the AI agent.

## Repository

[GitHub — SwarajPadar/twiggy-genie](https://github.com/SwarajPadar/twiggy-genie)
