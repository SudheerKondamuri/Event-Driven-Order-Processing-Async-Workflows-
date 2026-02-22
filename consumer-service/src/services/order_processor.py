import asyncio
import logging
import random
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.models import Order, OrderStatus
from src.database import async_session
import time

logger = logging.getLogger(__name__)

async def process_order_logic(order_id: str):
    """
    Simulated order processing logic.
    Can fail occasionally to test retry mechanism.
    """
    logger.info(f"Processing order {order_id}...")
    
    # Simulate a time-consuming operation
    await asyncio.sleep(2)
    
    # Randomly fail to demonstrate retries
    if random.random() < 0.2:
        raise Exception("Transient failure during order processing")
    
    logger.info(f"Order {order_id} processed successfully.")

async def update_order_status(order_id: str, status: OrderStatus):
    async with async_session() as session:
        stmt = select(Order).where(Order.id == order_id)
        result = await session.execute(stmt)
        order = result.scalar_one_or_none()
        
        if order:
            order.status = status
            await session.commit()
            logger.info(f"Updated order {order_id} status to {status}")

class OrderProcessor:
    def __init__(self, max_retries=3):
        self.max_retries = max_retries

    async def handle_event(self, event_data: dict):
        payload = event_data.get("payload", {})
        order_id = payload.get("order_id")
        
        if not order_id:
            logger.error("Event payload missing order_id")
            return

        async with async_session() as session:
            stmt = select(Order).where(Order.id == order_id)
            result = await session.execute(stmt)
            order = result.scalar_one_or_none()

            if not order:
                logger.warning(f"Order {order_id} not found in database. Skipping.")
                return

            # Idempotency Check
            if order.status in [OrderStatus.COMPLETED, OrderStatus.FAILED]:
                logger.info(f"Order {order_id} already in terminal state {order.status}. Skipping.")
                return

        # Start Processing
        await update_order_status(order_id, OrderStatus.PROCESSING)

        # Retry Loop
        retries = 0
        while retries <= self.max_retries:
            try:
                await process_order_logic(order_id)
                await update_order_status(order_id, OrderStatus.COMPLETED)
                return True
            except Exception as e:
                retries += 1
                logger.error(f"Error processing order {order_id} (Attempt {retries}/{self.max_retries}): {e}")
                
                if retries <= self.max_retries:
                    # Exponential Backoff
                    wait_time = 2 ** retries
                    logger.info(f"Waiting {wait_time}s before retry...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Max retries reached for order {order_id}. Marking as FAILED.")
                    await update_order_status(order_id, OrderStatus.FAILED)
                    return False

order_processor = OrderProcessor()
