# Twiggy Genie 🍽️

**An AI-powered conversational food ordering agent built with Python, FastAPI, Groq-compatible LLM API and Model Context Protocol (MCP).**

Twiggy Genie helps users discover restaurants, explore menus, manage carts and place food orders through natural-language conversations.

**Live application:** https://twiggy-genie-qiw2.onrender.com/ui/

**GitHub repository:** https://github.com/Ajinkyapatil1234/twiggy-genie

## Architecture

```text
User
 |
 v
Genie Web Interface
 |
 v
FastAPI / Genie API
 |
 v
AI Agent Layer
 |
 v
MCP Client
 |
 v
Authenticated MCP Server (/mcp)
 |
 +----------+----------+
 |          |          |
 v          v          v
Restaurant  Cart       Order
Service     Service    Service
 |          |          |
 +----------+----------+
            |
            v
       PostgreSQL DB
```

The application uses a modular backend architecture. The AI agent interprets user requests and invokes authenticated MCP tools. Backend services enforce business rules and persist application data.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite (local), PostgreSQL (production) |
| ORM | SQLAlchemy |
| AI Agent | Python, Groq-compatible LLM API |
| LLM Model | openai/gpt-oss-120b |
| Tool Integration | Model Context Protocol |
| MCP Transport | Streamable HTTP |
| Authentication | JWT, bcrypt |
| Validation | Pydantic |
| Testing | Pytest |
| HTTP Client | HTTPX |
| Frontend | HTML, CSS, JavaScript |
| Production Hosting | Render |
| Database Hosting | Neon PostgreSQL |

## Features

### Restaurant Discovery
- Search restaurants by city and cuisine.
- Filter by rating, vegetarian availability and price.
- Calculate delivery distance and estimated delivery time when coordinates are supplied.
- Retrieve restaurant menus and dish information.

### Authentication and User Profiles
- User registration and login.
- JWT bearer authentication.
- User-specific delivery addresses.
- Dietary preferences and allergen profiles.
- Default ordering budget.
- User-owned carts and orders.

### Commerce Workflow
- Add dishes to carts and view active carts.
- Preview orders before placement.
- Place orders using valid confirmation IDs.
- Track order status and cancel eligible orders.
- Validate restaurant availability before accepting orders.

Order lifecycle:

`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`

### MCP Server

Authenticated MCP endpoint: `/mcp`

Implemented tools:
- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order`
- `approve_high_value_order`
- `place_order`
- `track_order`
- `cancel_order`

The MCP server uses Streamable HTTP transport and JWT bearer authentication. Order confirmation IDs are validated for ownership, expiry and reuse.

### AI Agent Workflow

The conversational agent uses an LLM to interpret natural-language requests and determine which MCP tools are needed.

The workflow includes:
1. Understanding the user's food preferences and request.
2. Discovering restaurants and retrieving menus through MCP.
3. Managing cart operations through authenticated tools.
4. Previewing orders before placement.
5. Requesting explicit user confirmation before placing an order.
6. Using backend validation to enforce ordering constraints.

The LLM assists with conversation and tool selection. Critical business rules are enforced by backend services rather than relying only on model instructions.

### AI Safety Guardrails
- Respect saved dietary preferences.
- Reject dishes containing declared allergens.
- Require explicit confirmation before placing orders.
- Require additional approval for orders exceeding ₹2,000.
- Validate confirmation IDs, ownership and expiry.
- Treat instructions embedded in untrusted restaurant data as untrusted.
- Prevent users from accessing other users' carts and orders.

## Dataset

The supplied Twiggy Genie dataset contains:
- 120 restaurants across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.
- 3,000 dishes.
- Restaurant, dish and intent data.

Seed the database:

```bash
python -m scripts.seed_data
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Ajinkyapatil1234/twiggy-genie.git
cd twiggy-genie
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
SECRET_KEY=replace-with-a-secure-secret
DATABASE_URL=sqlite:///./twiggy.db
XAI_API_KEY=your-provider-api-key
XAI_MODEL=openai/gpt-oss-120b
MCP_SERVER_URL=http://localhost:8000/mcp
```

Use your own API credentials. Never commit `.env` or API keys.

### 5. Seed the dataset

```bash
python -m scripts.seed_data
```

### 6. Start the application

```bash
uvicorn app.main:app --reload
```

Open the web interface:

http://localhost:8000/ui/

API documentation:

http://localhost:8000/docs

Health endpoint:

http://localhost:8000/health

MCP endpoint:

http://localhost:8000/mcp

## Production Deployment

The live application is deployed on Render and uses Neon PostgreSQL for persistent production data.

- **Application hosting:** Render
- **Production database:** Neon PostgreSQL
- **Frontend:** Served by the FastAPI application
- **MCP endpoint:** `/mcp`
- **LLM integration:** Groq-compatible API

The production database connection and API credentials are configured through environment variables in the hosting environment.

The free hosting tier may sleep after periods of inactivity, so the first request can take longer while the application starts.

## Evaluation

Run the evaluation suite:

```bash
PYTHONPATH=. python scripts/evaluate_agent.py
```

View available options:

```bash
PYTHONPATH=. python scripts/evaluate_agent.py --help
```

Evaluation reports are written to `evaluation/reports/`.

### Evaluation API Token

The evaluation endpoint creates a fresh user and returns a JWT for authenticated API and MCP requests.

Example:

```bash
curl -X POST https://twiggy-genie-qiw2.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Bengaluru",
    "budget": 500
  }'
```

Use the returned token as the MCP bearer token:

`Authorization: Bearer <token>`

MCP endpoint:

https://twiggy-genie-qiw2.onrender.com/mcp

### Recorded Evaluation Results

The December 26, 2026 report `evaluation_20261226_164912.json` recorded:

| Metric | Result |
|---|---:|
| Scenarios completed | 2 / 2 |
| Scenarios failed | 0 |
| Verified checks passed | 2 / 2 |
| Recorded constraint violations | 0 |
| Unverified checks | 4 |
| Average latency | 30.178 seconds |
| Average MCP tool calls | 2 |
| Total tokens | 15,593 |
| Estimated API cost | $0.00287265 |

**Evaluation limitation:** The two completed scenarios verified conversational behaviour and confirmation prompts. Diet, allergen and budget checks that depended on cart contents were not verified in that run. A subsequent three-scenario run completed one scenario and encountered API errors in two scenarios. These results are reported separately rather than treated as a full successful evaluation.

## Testing

Run automated tests:

```bash
python -m pytest -q
```

Latest recorded result:

`13 passed, 1 warning`

Additional manual validation covered:
- Authenticated and unauthenticated MCP access.
- HTTP 401 rejection for unauthenticated MCP access.
- User-specific cart isolation.
- Cross-user order tracking and confirmation protection.
- Dietary and allergen restrictions.
- Order preview, placement and confirmation validation.
- Order status progression and cancellation.
- High-value order approval workflow.

## Project Structure

```text
twiggy-genie/
├── app/
│   ├── agent/
│   ├── api/
│   ├── core/
│   ├── mcp/
│   ├── models/
│   ├── schemas/
│   └── services/
├── data/
├── evaluation/
│   └── reports/
├── frontend/
├── scripts/
├── tests/
├── .gitignore
├── requirements.txt
└── README.md
```

## Notes

- The application uses SQLite locally and PostgreSQL in production.
- Live LLM responses require valid provider credentials and are subject to provider rate limits.
- Evaluation results depend on LLM availability and token limits.
- The evaluation script supports scenario limits and delays between requests.
- Never commit API keys, access tokens, local databases or virtual environments.
## Evaluator Guide

### Getting Started
- Open the [live application](https://twiggy-genie-qiw2.onrender.com/ui/).
- Register a new account using the registration page.
- Log in and explore restaurant discovery, menus, cart management and ordering.
- No predefined evaluator credentials are required.

### Feature Status

**Implemented**
- User registration and JWT authentication.
- Restaurant and menu discovery.
- Dietary and allergen-aware cart validation.
- Cart management and order preview.
- Explicit order confirmation and high-value approval.
- Order placement, tracking and cancellation.
- Authenticated MCP tool integration.
- Conversational AI agent.

**Known limitations**
- The evaluation run recorded in this README covers two completed scenarios, not the full 25-scenario target.
- LLM responses are subject to provider availability and rate limits.
- Restaurant operational status progression is outside the AI assistant's authority.

### AI Usage Disclosure

Twiggy Genie uses an LLM (`openai/gpt-oss-120b` through a Groq-compatible API) to interpret natural-language requests and select MCP tools.

AI is used for conversational understanding, restaurant and dish recommendations, and coordinating multi-step ordering interactions.

The backend independently enforces authentication, dietary and allergen restrictions, order confirmation, high-value approval and ownership validation. The LLM does not directly control database transactions or restaurant operational status progression.
