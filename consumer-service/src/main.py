import asyncio
import json
import logging
import aio_pika
from src.config import settings
from src.services.order_processor import order_processor
from src.database import init_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def consume():
    # Wait for database to be ready and initialize
    await init_db()

    # Retry logic for initial connection
    max_retries = 10
    retry_interval = 5
    connection = None
    for i in range(max_retries):
        try:
            connection = await aio_pika.connect_robust(
                settings.MESSAGE_QUEUE_URL,
                client_properties={"connection_name": "consumer-service"}
            )
            logger.info("Connected to RabbitMQ")
            break
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ (Attempt {i+1}/{max_retries}): {e}")
            if i < max_retries - 1:
                await asyncio.sleep(retry_interval)
            else:
                raise

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)

        queue = await channel.declare_queue(settings.QUEUE_NAME, durable=True)

        logger.info(f"Consumer started. Waiting for messages in {settings.QUEUE_NAME}...")

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    try:
                        event_data = json.loads(message.body.decode())
                        logger.info(f"Received event: {event_data.get('event_type')}")
                        
                        await order_processor.handle_event(event_data)
                        
                    except Exception as e:
                        logger.error(f"Failed to process message: {e}")
                        # Message is automatically nack'd if process() block fails
                        # but we might want to manually handle DLQ if needed.
                        # For now, aio-pika's process() handles ack/nack.

if __name__ == "__main__":
    try:
        asyncio.run(consume())
    except KeyboardInterrupt:
        logger.info("Consumer stopped.")
