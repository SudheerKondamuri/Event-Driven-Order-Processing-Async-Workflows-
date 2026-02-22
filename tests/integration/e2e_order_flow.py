import pytest
import httpx
import asyncio
import uuid
import time

API_URL = "http://api-service:8000"

@pytest.mark.asyncio
async def test_e2e_order_flow():
    """
    Test the full flow:
    1. Post order to API
    2. Poll database (via another API or direct DB check) 
       to see if status changes to COMPLETED.
    
    Note: Since we don't have a GET /orders/{id} endpoint yet, 
    we might need to add one or check DB directly.
    I'll assume we can add a simple GET endpoint for testing.
    """
    
    # 1. Create Order
    idempotency_key = f"e2e-test-{uuid.uuid4()}"
    order_data = {
        "customer_id": str(uuid.uuid4()),
        "items": [{"product_id": "test-prod", "quantity": 1, "price": 100.0}],
        "total_amount": 100.0,
        "idempotency_key": idempotency_key
    }
    
    async with httpx.AsyncClient() as client:
        # Wait for API to be ready
        for _ in range(10):
            try:
                res = await client.get(f"{API_URL}/health")
                if res.status_code == 200:
                    break
            except:
                pass
            await asyncio.sleep(2)

        response = await client.post(f"{API_URL}/orders", json=order_data)
        assert response.status_code == 201
        order_id = response.json()["order_id"]
        
        # 2. Poll for status change (Needs GET endpoint in API)
        # For now, I'll add a GET endpoint to routes.py
        
        max_attempts = 15
        for i in range(max_attempts):
            await asyncio.sleep(2)
            status_res = await client.get(f"{API_URL}/orders/{order_id}")
            if status_res.status_code == 200:
                data = status_res.json()
                if data["status"] == "COMPLETED":
                    print(f"Order completed successfully in attempt {i}")
                    return
                elif data["status"] == "FAILED":
                    pytest.fail("Order processing failed")
        
        pytest.fail("Order processing timed out")
