import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:password@db:5432/order_db")
    MESSAGE_QUEUE_URL: str = os.getenv("MESSAGE_QUEUE_URL", "amqp://guest:guest@message_queue:5672/")
    QUEUE_NAME: str = os.getenv("QUEUE_NAME", "order_created_events")

settings = Settings()
