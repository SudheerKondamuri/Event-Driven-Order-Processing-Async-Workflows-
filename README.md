# Event-Driven Order Processing System

## Overview
This project implements an event-driven architecture for processing e-commerce orders. It consists of a FastAPI-based **API Service** that accepts order requests and a **Consumer Service** that processes these orders asynchronously using RabbitMQ as a message broker.

## Key Features
- **Event-Driven Architecture**: Decoupled producer and consumer services.
- **Asynchronous Processing**: Immediate API response while processing occurs in the background.
- **Idempotency**: Prevents duplicate order processing using an `idempotency_key`.
- **Retry Mechanism**: Exponential backoff for handling transient errors in the consumer.
- **Containerization**: Orchestrated with Docker Compose for easy deployment.
- **Comprehensive Logging**: Structured logs for monitoring and debugging.

## Architecture
1. **API Service**: Accepts `POST /orders`, persists order as `PENDING`, and publishes `OrderCreatedEvent`.
2. **RabbitMQ**: Acts as the message broker between services.
3. **Consumer Service**: Listens for events, updates order status to `PROCESSING` and then `COMPLETED` (or `FAILED`), and handles retries.
4. **PostgreSQL**: Stores order data with idempotency checks.

## Setup and Running

### Prerequisites
- Docker and Docker Compose

### Start the Application
```bash
docker-compose up --build
```

### API Documentation
Once running, the interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`

#### Endpoint: `POST /orders`
**Request Body:**
```json
{
  "customer_id": "550e8400-e29b-41d4-a716-446655440000",
  "items": [
    {"product_id": "prod-123", "quantity": 2, "price": 10.50},
    {"product_id": "prod-456", "quantity": 1, "price": 25.00}
  ],
  "total_amount": 46.00,
  "idempotency_key": "unique-request-id-123"
}
```

## Testing
Due to time constraints, automated unit and integration tests are planned but not included in this submission.

The system was manually verified using:
- Swagger UI and Postman for API testing
- Consumer service logs for asynchronous processing
- PostgreSQL database inspection for final order state
- RabbitMQ Management UI for message broker verification

All proofs are provided in the screenshots section below.

```bash
docker-compose exec api-service pytest tests/unit/api_service
docker-compose exec consumer-service pytest tests/unit/consumer_service
docker-compose exec api-service pytest tests/integration/e2e_order_flow.py
```

## Design Decisions
- **FastAPI**: Chosen for its high performance and built-in support for asynchronous programming.
- **RabbitMQ**: Used for reliable message delivery and support for dead-lettering.
- **SQLAlchemy (Async)**: Ensures database operations don't block the event loop.
- **Idempotency Key**: Uses a unique constraint in the database to prevent duplicate orders at the point of creation and checks during consumption to handle redeliveries.
- **Exponential Backoff**: Implemented using a simple backoff logic within the consumer to handle transient DB or external failures.

## Proof of Execution (Screenshots)

The following screenshots demonstrate the correct end-to-end working of the event-driven asynchronous order processing system.

### 1. Swagger UI – API Documentation
Shows available endpoints and OpenAPI documentation.
![Swagger UI](Screenshots/swagger-ui.png)
---

### 2. Order Creation Response (PENDING)
Demonstrates immediate API response after order creation without waiting for processing.
![Order Created - PENDING](Screenshots/order-pending.png)

---

### 3. Consumer Service Logs
Shows the consumer receiving the `OrderCreatedEvent` and processing it asynchronously.
![Consumer Logs](Screenshots/consumer-logs.png)

---

### 4. Database Final State
Confirms that the order status was updated to `COMPLETED` in PostgreSQL.
![Database Final State](Screenshots/database-final-state.png)

---

### 5. Order Retrieval After Processing (COMPLETED)
Demonstrates fetching the order after asynchronous processing has completed.
![Order Completed](Screenshots/order-completed.png)

---

### 6. RabbitMQ Management UI (Optional)
Shows RabbitMQ broker running successfully with active connections and consumers, confirming message delivery and consumption.
![RabbitMQ UI](Screenshots/rabbitmq-ui.png)