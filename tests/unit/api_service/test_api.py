import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.routes import get_db
from unittest.mock import AsyncMock, patch
import uuid

client = TestClient(app)

@pytest.fixture
def mock_db():
    return AsyncMock()

@pytest.fixture
def mock_publisher():
    with patch("src.routes.publisher", new_callable=AsyncMock) as mock:
        yield mock

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

@patch("src.routes.get_db")
@patch("src.routes.publisher")
def test_create_order(mock_pub, mock_db_dep):
    # Setup mock DB
    mock_session = AsyncMock()
    mock_db_dep.return_value = mock_session
    
    # Mock selecting order (idempotency check) returns None
    result_mock = AsyncMock()
    result_mock.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = result_mock

    order_data = {
        "customer_id": str(uuid.uuid4()),
        "items": [
            {"product_id": "prod-1", "quantity": 1, "price": 10.0}
        ],
        "total_amount": 10.0,
        "idempotency_key": "unique-123"
    }

    app.dependency_overrides[get_db] = lambda: mock_session

    response = client.post("/orders", json=order_data)

    assert response.status_code == 201
    assert "order_id" in response.json()
    assert response.json()["status"] == "PENDING"
    
    # Verify DB calls
    assert mock_session.add.called
    assert mock_session.commit.called
    
    # Verify Publisher call
    assert mock_pub.publish_order_created.called

    app.dependency_overrides.clear()
