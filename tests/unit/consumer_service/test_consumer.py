import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.services.order_processor import OrderProcessor
from src.models import OrderStatus
import uuid

@pytest.fixture
def order_processor():
    return OrderProcessor(max_retries=1)

@pytest.mark.asyncio
@patch("src.services.order_processor.async_session")
@patch("src.services.order_processor.process_order_logic", new_callable=AsyncMock)
async def test_handle_event_success(mock_logic, mock_session_factory, order_processor):
    # Mock session
    mock_session = AsyncMock()
    mock_session_factory.return_value.__aenter__.return_value = mock_session
    
    # Mock order in DB
    order_id = str(uuid.uuid4())
    mock_order = MagicMock()
    mock_order.id = order_id
    mock_order.status = OrderStatus.PENDING
    
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = mock_order
    mock_session.execute.return_value = result_mock

    event_data = {
        "payload": {
            "order_id": order_id
        }
    }

    success = await order_processor.handle_event(event_data)

    assert success is True
    assert mock_logic.called
    # Check status updates
    assert mock_order.status == OrderStatus.COMPLETED
