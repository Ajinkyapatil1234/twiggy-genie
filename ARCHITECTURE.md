
# Twiggy Genie – System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food discovery and ordering application built around a conversational AI agent.

It enables users to discover restaurants, explore menus, manage shopping carts, preview orders, complete checkout, and track order status through natural-language interactions.

The system combines a FastAPI backend, an AI agent, Model Context Protocol (MCP) tools, a Groq-compatible LLM integration, and a PostgreSQL database.

## 2. High-Level Architecture

```text
                     Customer
                        |
                        v
              Web Dashboard (Frontend)
                        |
                        v
                  FastAPI Backend
                        |
              +---------+----------+
              |                    |
              v                    v
        AI Agent Layer        REST API Services
              |
              v
           Groq LLM
              |
              v
          MCP Client
              |
              v
          MCP Server
              |
              v
          9 MCP Tools
              |
              v
       Application Services
              |
              v
        Neon PostgreSQL
```

The frontend communicates with the FastAPI backend through REST APIs. Conversational requests are processed by the AI agent, which uses MCP tools to interact with application capabilities.

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| AI Agent | Groq-compatible LLM API |
| LLM Model | openai/gpt-oss-120b |
| Tool Integration | Model Context Protocol (MCP) |
| ORM | SQLAlchemy |
| Database | PostgreSQL (Neon) |
| Local Database | SQLite |
| Authentication | JWT Bearer Tokens |
| Hosting | Render |

## 4. AI Agent Architecture

The AI agent acts as the conversational interface between the user and the application.

### Request Flow

1. The user sends a natural-language message through the dashboard.
2. The backend authenticates the user and retrieves conversation context.
3. User preferences, including dietary requirements and allergens, are incorporated into the agent's system prompt.
4. The agent sends the conversation and available tool definitions to the Groq-compatible LLM.
5. The LLM determines whether an application tool is required.
6. The agent executes requested tools through the MCP client.
7. Tool results are returned to the LLM for further reasoning.
8. The final response is returned to the dashboard and saved in conversation history.

Tool execution is bounded by an iteration limit to prevent unbounded agent loops.

## 5. MCP Architecture

Twiggy Genie uses Model Context Protocol to expose application functionality through structured tools.

The MCP client communicates with the MCP server using Streamable HTTP and authenticated requests.

### Available MCP Tools

| Tool | Responsibility |
|---|---|
| search_restaurants | Discover restaurants using search criteria |
| get_menu | Retrieve restaurant menus |
| add_to_cart | Add selected dishes to the cart |
| view_cart | Retrieve the current cart |
| preview_order | Validate and preview an order |
| approve_high_value_order | Handle additional approval for high-value orders |
| place_order | Create an order after confirmation |
| track_order | Retrieve order information and status |
| cancel_order | Cancel an eligible order |

The MCP layer separates AI reasoning from application business logic. The agent requests operations through tools, while the backend services enforce validation and authorization.

## 6. Backend and Service Architecture

The FastAPI backend provides two primary interaction paths.

### REST API Layer

The REST API handles:

- User registration and authentication
- User profile management
- Restaurant and menu access
- Cart operations
- Order preview and placement
- Order tracking
- Conversational agent requests

### Application Service Layer

Business logic is maintained in application services rather than relying on the LLM to enforce business rules.

Services handle:

- Restaurant discovery
- Menu retrieval
- Cart management
- Dietary and allergen validation
- Order confirmation
- High-value order approval
- Order placement and tracking
- Cancellation workflows

## 7. Database Architecture

SQLAlchemy is used as the ORM layer.

The application supports SQLite for local development and PostgreSQL for production.

Neon PostgreSQL is used as the production database.

### Main Data Domains

- Users and user profiles
- Restaurants and dishes
- Shopping carts and cart items
- Conversations and messages
- Order confirmations
- Orders and order details

The seeded dataset contains:

- 120 restaurants
- 3,000 dishes
- 6 supported cities: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune

The production database stores application data independently of the Render application instance.

## 8. Authentication and Security

Security controls are enforced at the backend and service layers.

Implemented controls include:

- JWT-based authentication.
- Authenticated MCP requests using bearer tokens.
- User ownership validation for carts and orders.
- Access restrictions preventing users from accessing other users' order data.
- Dietary preference validation.
- Allergen validation before cart and order operations.
- Restaurant availability checks.
- Explicit confirmation before order placement.
- Additional approval for orders exceeding ₹2,000.
- Expiring order confirmation identifiers.
- Cart snapshot validation to prevent unauthorized changes after order preview.

The LLM is not treated as the security boundary. Application services remain responsible for enforcing business rules.

## 9. Order Lifecycle and Operational Boundaries

The order lifecycle follows these states:

```text
PLACED
   |
   v
ACCEPTED
   |
   v
PREPARING
   |
   v
OUT_FOR_DELIVERY
   |
   v
DELIVERED
```

Orders may also be cancelled through the supported cancellation workflow.

### Separation of Responsibilities

**Customer**
- Discovers restaurants and dishes.
- Manages the shopping cart.
- Reviews the order.
- Explicitly confirms order placement.
- Tracks order progress.

**AI Assistant**
- Understands natural-language requests.
- Recommends restaurants and dishes.
- Executes authorized MCP operations.
- Assists with checkout and order tracking.

**Restaurant Operations**
- Control order acceptance.
- Manage food preparation.
- Control dispatch and delivery progression.

The AI assistant does not independently advance operational order statuses. This separation preserves business authority and prevents the AI agent from overriding restaurant operations.

## 10. Production Deployment Architecture

The production environment uses:

| Component | Deployment |
|---|---|
| Application hosting | Render |
| Database | Neon PostgreSQL |
| AI inference | Groq-compatible API |
| MCP endpoint | FastAPI application on Render |
| Frontend | Dashboard served by FastAPI |

Environment variables configure:

- Database connection
- Authentication secret
- AI provider credentials
- AI model selection
- MCP server endpoint

The MCP endpoint is configurable so that local development and production can use different server URLs.

## 11. Design Principles

Twiggy Genie follows these architectural principles:

1. Separation of AI reasoning and business logic.
2. Structured tool execution through MCP.
3. Backend-enforced authentication and authorization.
4. Explicit user confirmation for important transactions.
5. Independent persistence of production data.
6. User-specific data isolation.
7. Clear separation between AI assistance and restaurant operational authority.
8. Bounded agent execution to reduce uncontrolled tool loops.

## 12. Future Improvements

Potential areas for further development include:

- Improved conversational response formatting.
- More comprehensive automated integration testing.
- Improved agent handling of multi-step requests.
- Restaurant-side operational dashboard.
- Delivery status integration.
- Expanded monitoring and observability.
