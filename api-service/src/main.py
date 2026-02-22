from fastapi import FastAPI
from .routes import router
from .database import init_db
from .services.event_publisher import publisher
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Order API Service")

@app.on_event("startup")
async def startup_event():
    logger.info("Starting up API Service...")
    await init_db()
    await publisher.connect()

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down API Service...")
    await publisher.close()

app.include_router(router)
