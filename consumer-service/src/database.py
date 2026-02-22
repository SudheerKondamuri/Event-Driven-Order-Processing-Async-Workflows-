from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from src.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=True)
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def get_db():
    async with async_session() as session:
        yield session

async def init_db():
    from src.models import Base
    async with engine.begin() as conn:
        # For simplicity in this task, we'll create tables on startup
        # In a real app, use migrations (Alembic)
        await conn.run_sync(Base.metadata.create_all)