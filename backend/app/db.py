from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings
from app.models.db.models import Base

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _seed_checklists()


async def _seed_checklists():
    from app.models.db.models import ChecklistItemDB
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(ChecklistItemDB).limit(1))
        if result.scalar_one_or_none():
            return

        items = [
            # Generic
            ChecklistItemDB(project_type="generic", category="reentrancy", item_name="Reentrancy Check", severity="critical"),
            ChecklistItemDB(project_type="generic", category="access_control", item_name="Access Control Verification", severity="high"),
            ChecklistItemDB(project_type="generic", category="integer_overflow", item_name="Integer Overflow/Underflow", severity="high"),
            ChecklistItemDB(project_type="generic", category="unchecked_return", item_name="Unchecked Return Values", severity="medium"),
            ChecklistItemDB(project_type="generic", category="dos", item_name="Denial of Service Vectors", severity="medium"),
            # DeFi
            ChecklistItemDB(project_type="defi", category="price_manipulation", item_name="Price Oracle Manipulation", severity="critical"),
            ChecklistItemDB(project_type="defi", category="flash_loan", item_name="Flash Loan Attack Vector", severity="critical"),
            ChecklistItemDB(project_type="defi", category="slippage", item_name="Slippage Protection", severity="high"),
            ChecklistItemDB(project_type="defi", category="fund_conservation", item_name="Fund Conservation Invariant", severity="critical"),
            # NFT
            ChecklistItemDB(project_type="nft", category="randomness", item_name="Randomness Source Security", severity="high"),
            ChecklistItemDB(project_type="nft", category="metadata", item_name="Metadata Immutability", severity="medium"),
            ChecklistItemDB(project_type="nft", category="royalty", item_name="Royalty Enforcement", severity="medium"),
        ]
        session.add_all(items)
        await session.commit()


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
