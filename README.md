
# Twiggy Genie 🍽️

**An AI-powered conversational food ordering agent built with Python, FastAPI and Model Context Protocol (MCP).**

Twiggy Genie helps users discover restaurants, explore menus, manage carts and place food orders through natural-language conversations.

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
         SQLite DB
```

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| AI Agent | Python, Groq-compatible LLM API |
| Tool Integration | Model Context Protocol |
| MCP Transport | Streamable HTTP |
| Authentication | JWT, bcrypt |
| Validation | Pydantic |
| Testing | Pytest |
| HTTP Client | HTTPX |
| Frontend | HTML, CSS, JavaScript |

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

### AI Safety Guardrails
- Respect saved dietary preferences.
- Reject dishes containing declared allergens.
- Require explicit confirmation before placing orders.
- Require additional approval for orders exceeding ₹2,000.
- Validate confirmation IDs, ownership and expiry.
- Treat instructions embedded in untrusted restaurant data as untrusted.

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
git clone <your-repository-url>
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
GEMINI_API_KEY=
GEMINI_MODEL=
XAI_API_KEY=your-provider-api-key
XAI_MODEL=openai/gpt-oss-120b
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

## Evaluation

Run the evaluation suite:

```bash
python -m scripts.evaluate_agent
```

View available options:

```bash
python -m scripts.evaluate_agent --help
```

Evaluation reports are written to `evaluation/reports/`.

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

- The application uses SQLite by default.
- Live LLM responses require valid provider credentials and are subject to provider rate limits.
- Evaluation results depend on LLM availability and token limits.
- Never commit API keys, access tokens, local databases or virtual environments.
