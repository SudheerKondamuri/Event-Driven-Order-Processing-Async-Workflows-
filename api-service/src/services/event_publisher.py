import asyncio
import aio_pika
import json
from datetime import datetime
from ..config import settings
import logging

logger = logging.getLogger(__name__)

class EventPublisher:
    def __init__(self):
        self.connection = None
        self.channel = None

    async def connect(self):
        max_retries = 10
        retry_interval = 5
        for i in range(max_retries):
            try:
                self.connection = await aio_pika.connect_robust(settings.MESSAGE_QUEUE_URL)
                self.channel = await self.connection.channel()
                # Declare the queue to ensure it exists
                await self.channel.declare_queue(settings.QUEUE_NAME, durable=True)
                logger.info("Connected to RabbitMQ")
                return
            except Exception as e:
                logger.error(f"Failed to connect to RabbitMQ (Attempt {i+1}/{max_retries}): {e}")
                if i < max_retries - 1:
                    await asyncio.sleep(retry_interval)
                else:
                    raise

    async def publish_order_created(self, order_data: dict):
        if not self.channel:
            await self.connect()

        event = {
            "event_id": str(order_data["id"]),
            "event_type": "OrderCreatedEvent",
            "timestamp": datetime.utcnow().isoformat(),
            "payload": {
                "order_id": str(order_data["id"]),
                "customer_id": str(order_data["customer_id"]),
                "items": order_data["items"],
                "total_amount": float(order_data["total_amount"]),
                "idempotency_key": order_data["idempotency_key"]
            }
        }

        await self.channel.default_exchange.publish(
            aio_pika.Message(
                body=json.dumps(event).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT
            ),
            routing_key=settings.QUEUE_NAME
        )
        logger.info(f"Published OrderCreatedEvent for order {order_data['id']}")

    async def close(self):
        if self.connection:
            await self.connection.close()
            logger.info("Closed RabbitMQ connection")

publisher = EventPublisher()
