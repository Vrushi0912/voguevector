from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from loguru import logger

class Database:
    client: AsyncIOMotorClient = None

db = Database()

async def connect_to_mongo():
    try:
        db.client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000,
        )
        # Force a connection to verify it works
        await db.client.admin.command("ping")
        logger.info(f"MongoDB connected: {settings.MONGODB_URL}")
        
        # Create indexes
        database = db.client[settings.DATABASE_NAME]
        
        # Compound unique index for deduplication
        await database.products.create_index(
            [("title_normalized", 1), ("brand", 1)],
            name="dedup_compound_index",
            unique=True,
            sparse=True,
        )
        
        # Text index for search
        try:
            await database.products.create_index(
                [("title", "text"), ("brand", "text"), ("category", "text")],
                name="text_search_index",
            )
        except Exception:
            pass  # Text index may already exist

        # Performance indexes for filtering and sorting
        perf_indexes = [
            ([("platform", 1)],                    "idx_platform"),
            ([("category", 1)],                    "idx_category"),
            ([("brand", 1)],                       "idx_brand"),
            ([("ai_score", -1)],                   "idx_ai_score"),
            ([("current_price", 1)],               "idx_price"),
            ([("updated_at", -1)],                 "idx_updated_at"),
            ([("platform", 1), ("category", 1)],  "idx_platform_category"),
        ]
        for fields, name in perf_indexes:
            try:
                await database.products.create_index(fields, name=name, background=True)
            except Exception:
                pass  # Index may already exist
        
        logger.info("MongoDB indexes created")

        # Phase 2: Price alerts indexes
        try:
            await database.price_alerts.create_index(
                [("user_email", 1), ("is_active", 1)],
                name="idx_alerts_email_active",
            )
            await database.price_alerts.create_index(
                [("product_id", 1), ("is_active", 1)],
                name="idx_alerts_product_active",
            )
        except Exception:
            pass
        
    except Exception as e:
        logger.error(f"MongoDB connection failed: {e}")
        db.client = None

async def close_mongo_connection():
    if db.client:
        db.client.close()
        logger.info("MongoDB connection closed.")

async def get_db():
    if db.client is None:
        raise RuntimeError(
            "Database client is not connected. "
            "Ensure MongoDB is running and MONGODB_URL is correct."
        )
    return db.client[settings.DATABASE_NAME]
