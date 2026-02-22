import httpx
import uuid
import json

order_data = {
    "customer_id": str(uuid.uuid4()),
    "items": [{"product_id": "test-prod", "quantity": 1, "price": 100.0}],
    "total_amount": 100.0,
    "idempotency_key": f"demo-v4-{uuid.uuid4()}"
}

with httpx.Client() as client:
    response = client.post("http://localhost:8000/orders", json=order_data)
    print(json.dumps(response.json(), indent=2))
