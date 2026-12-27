
# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food discovery and ordering assistant. It allows users to discover restaurants, explore menus, manage carts and place orders using a conversational AI interface.

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL (Neon) |
| AI Model | Google Gemini |
| AI Tool Integration | Model Context Protocol (MCP) |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |

## 3. Architecture Diagram

```mermaid
flowchart TD
    U[User] --> F[React Frontend - Vercel]
    F --> A[FastAPI Backend - Render]
    A --> DB[(Neon PostgreSQL)]
    A --> AG[Gemini AI Agent]
    AG --> MCP[MCP Tool Server]
    MCP --> A
    MCP --> DB
```

## 4. Main Components

### Frontend
- User registration and login.
- Restaurant and dish discovery.
- Cart and checkout interface.
- Order history and tracking.
- Conversational AI assistant.

### Backend
- Authentication and user session validation.
- Restaurant and menu APIs.
- Cart management.
- Order preview, confirmation and cancellation.
- Order tracking and history.

### AI Agent
The Gemini-powered agent understands natural-language requests and uses MCP tools to interact with application functionality.

The agent can:
- Search restaurants and menus.
- Add dishes to the cart.
- View cart contents.
- Preview orders.
- Place orders after explicit customer approval.
- Track and cancel eligible orders.

## 5. Database Design

The PostgreSQL database stores application data, including:

- Users
- Restaurants
- Dishes
- Cart items
- Orders
- Order items
- Order confirmations

User-specific operations are associated with authenticated user identities.

## 6. Order Workflow

1. User searches for food or restaurants.
2. User adds dishes to the cart.
3. User requests an order preview.
4. Backend validates the cart and creates an order confirmation.
5. User explicitly approves the order.
6. Backend validates the confirmation and creates the order.
7. User can view order history and track its status.

## 7. Security

- Authenticated API requests use bearer tokens.
- User-specific cart and order operations are restricted to the authenticated user.
- Order placement requires explicit customer approval.
- Order confirmations are validated before order creation.
- AI-generated actions use backend application APIs.

## 8. Deployment

- Frontend: Vercel
- Backend: Render
- Database: Neon PostgreSQL

Environment variables and credentials are configured separately and should never be committed to the repository.

## 9. Design Trade-offs

- React provides a responsive and interactive user experience.
- FastAPI provides lightweight asynchronous API functionality.
- Gemini enables natural-language interaction.
- MCP provides a structured interface between the AI agent and application tools.
- PostgreSQL provides persistent relational data storage.
