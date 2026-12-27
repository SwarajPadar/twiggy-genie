# Twiggy Genie

**AI-powered food discovery and ordering assistant**

Built for the India AI Open – AI Engineer Build Challenge.

Twiggy Genie helps customers discover restaurants, find dishes matching their dietary preferences, manage carts, preview orders, and interact with an AI-powered food ordering assistant.

## Features

### M1 – Authentication and Customer Profiles
- Customer registration and login.
- Authenticated customer profiles.
- Saved city, delivery address, dietary preferences and allergies.
- Customer-specific carts and order history.

### M2 – Commerce Backend
- FastAPI-based commerce API.
- Restaurant and dish search with filters.
- Menu retrieval and cart management.
- Order preview and checkout.
- Order lifecycle tracking.
- Estimated delivery time using preparation time and approximate travel distance.
- Restaurant availability validation.

### M3 – MCP Server
- Eight MCP commerce tools.
- Authenticated API requests.
- Restaurant search and menu retrieval.
- Cart operations and order management.
- Confirmation validation before placing orders.

### M4 – Genie AI Agent
- Gemini-powered conversational assistant.
- Natural-language food discovery.
- Multi-turn conversations and clarification.
- MCP tool integration.
- Order preview before placement.
- Explicit customer confirmation before ordering.

### M5 – Safety and Guardrails
- Dietary preference and Jain-food restrictions.
- Allergen exclusion filters.
- Budget enforcement.
- Additional confirmation for orders exceeding ₹2,000.
- Prompt-injection protection for restaurant data.
- Delivery address validation.
- External restaurant data treated as untrusted information.

### M6 – Evaluation
- End-to-end evaluation using sample customer intents.
- Task success and automated constraint checks.
- MCP tool-call metrics.
- Token usage and response latency.
- Estimated API cost reporting.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| AI Model | Google Gemini |
| Tool Integration | Model Context Protocol (MCP) |
| Authentication | Bearer-token authentication |
| Evaluation | Python |

## Dataset

- 120 restaurants.
- 3,000 dishes.
- 25 dishes per restaurant.
- Six Indian cities: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.
- 40 sample customer intents.

## Project Structure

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
│   ├── scripts/
│   │   └── evaluate.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── package.json
└── README.md