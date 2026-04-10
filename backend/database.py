"""
Newslytic – MongoDB async connection via Motor.
"""
from motor.motor_asyncio import AsyncIOMotorClient
from config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

client: AsyncIOMotorClient | None = None


async def connect_db() -> None:
    global client
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB]
    await db["users"].create_index("email", unique=True)
    await db["users"].create_index("username", unique=True)
    await db["otp_codes"].create_index("email")
    await db["otp_codes"].create_index("expires_at", expireAfterSeconds=0)
    await db["verified_otp_tickets"].create_index("ticket", unique=True)
    await db["verified_otp_tickets"].create_index("expires_at", expireAfterSeconds=0)
    logger.info("Connected to MongoDB.")


async def close_db() -> None:
    if client:
        client.close()
        logger.info("MongoDB connection closed.")


def get_db():
    """Return the Newslytic database handle."""
    return client[settings.MONGODB_DB]
