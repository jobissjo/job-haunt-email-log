from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
DATABASE_URL = "sqlite+aiosqlite:///./email_service.db"

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal  = async_sessionmaker(engine, expire_on_commit=False)


async def get_async_session() -> AsyncSession:
    """
    Provides a SQLAlchemy AsyncSession for each request,
    automatically closing it after use.
    """
    async with AsyncSessionLocal() as session:
        yield session