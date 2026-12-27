# Twiggy Genie – System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food discovery and ordering application built around a conversational AI agent.

It enables users to discover restaurants, explore menus, manage shopping carts, preview orders, complete checkout, and track order status through natural-language interactions.

The system combines:

- FastAPI backend
- Conversational AI agent
- Groq-compatible LLM integration
- Model Context Protocol (MCP)
- SQLAlchemy ORM
- Neon PostgreSQL for production persistence

The architecture separates AI reasoning from application business logic. The LLM assists with understanding requests and selecting tools, while backend services enforce authorization, validation and transaction rules.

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
| MCP Transport | Streamable HTTP |
| ORM | SQLAlchemy |
| Database | PostgreSQL (Neon) |
| Local Database | SQLite |
| Authentication | JWT Bearer Tokens, bcrypt |
| Validation | Pydantic |
| Testing | Pytest |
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

### Agent and Business Logic Boundary

The LLM is responsible for interpreting requests, conversational responses and tool selection.

The application backend remains responsible for:
- Authentication and authorization.
- Dietary and allergen enforcement.
- Cart validation.
- Order confirmation.
- High-value order approval.
- Order creation and status validation.

This prevents the model from becoming the sole authority for critical business operations.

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

The MCP layer separates AI reasoning from application business logic. The agent requests operations through tools, while backend services enforce validation and authorization.

### Tool Execution Flow

```text
User Request
     |
     v
AI Agent
     |
     v
LLM Tool Selection
     |
     v
MCP Client
     |
     v
Authenticated MCP Server
     |
     v
Tool Handler
     |
     v
Application Service
     |
     v
Database Operation
     |
     v
Tool Result
     |
     v
AI Agent Response
```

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
- Evaluation token generation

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

### Logical Entity Relationships

```text
          +----------------+
          |      User      |
          +----------------+
             |          |
             |          |
             v          v
       +-----------+  +----------------+
       | User      |  | Conversation   |
       | Profile   |  +----------------+
       +-----------+          |
                              v
                       +--------------+
                       | Message      |
                       +--------------+

       +-----------+       +-----------+
       | Restaurant|------>|   Dish    |
       +-----------+       +-----------+
             |
             |
             v
       +-----------+
       |   Cart    |
       +-----------+
             |
             v
       +-----------+
       | Cart Item |
       +-----------+

          +----------------+
          | Order           |
          +----------------+
             |          |
             v          v
       +-----------+  +----------------+
       | Order     |  | Order          |
       | Item      |  | Confirmation  |
       +-----------+  +----------------+
```

This diagram represents the logical data domains and their relationships, not an exact physical foreign-key diagram.

### Dataset

The seeded dataset contains:

- 120 restaurants
- 3,000 dishes
- 6 supported cities: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.

Production data is stored in Neon PostgreSQL independently of the Render application instance.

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

### Order Confirmation Workflow

```text
Customer Cart
     |
     v
Order Preview
     |
     v
Backend Validation
     |
     v
Confirmation ID Generated
     |
     v
Customer Confirmation
     |
     v
High-Value Order?
     |
     +---- Yes ----> Additional Approval
     |                       |
     |                       v
     +----------------> Order Placement
                              |
                              v
                        Order Created
```

The backend validates confirmation ownership, expiry and cart snapshot before order placement. Additional approval is required for orders exceeding ₹2,000.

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

The production database connection is maintained independently of the application instance.

## 11. Design Principles and Trade-offs

### Separation of AI and Business Logic

The LLM provides conversational intelligence and tool selection. Backend services enforce critical rules.

**Trade-off:** More validation logic must be implemented in the backend, but the application does not depend on model instructions alone for transaction safety.

### MCP-Based Tool Integration

MCP provides a structured interface between the agent and application capabilities.

**Trade-off:** It introduces an additional client-server interaction layer, but provides a consistent tool interface and clearer separation of responsibilities.

### PostgreSQL for Production

SQLite supports straightforward local development, while Neon PostgreSQL provides persistent production storage.

**Trade-off:** Production requires external database connectivity and configuration, but application data is not dependent on the lifetime of a hosting instance.

### Bounded Agent Execution

The agent uses an iteration limit to prevent uncontrolled tool loops.

**Trade-off:** Some complex multi-step conversations may require additional user interaction, but execution remains bounded and predictable.

### Explicit Transaction Confirmation

Order placement requires a confirmation workflow, with additional approval for high-value orders.

**Trade-off:** Checkout may require an extra interaction, but reduces accidental or unauthorized order placement.

## 12. Future Improvements

Potential areas for further development include:

- Improved conversational response formatting.
- More comprehensive automated integration testing.
- Improved agent handling of multi-step requests.
- Restaurant-side operational dashboard.
- Delivery status integration.
- Expanded monitoring and observability.
- Runtime prompt-injection resistance testing.
