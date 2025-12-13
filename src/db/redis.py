import redis.asyncio as aioredis
from redis.asyncio.client import Redis
from src.config import Config

token_blocklist: Redis = aioredis.from_url(  # type: ignore
    f"redis://{Config.REDIS_HOST}:{Config.REDIS_PORT}/{Config.REDIS_DB}",
)

# OLD WAY OF CONNECTING TO REDIS
# token_blocklist: Redis = aioredis.StrictRedis(
#     host=Config.REDIS_HOST,
#     port=Config.REDIS_PORT,
#     db=Config.REDIS_DB,
# )


jti_expiration_seconds = 3600


async def add_jti_to_blocklist(jti: str) -> None:
    await token_blocklist.set(  # type: ignore
        name=jti, value="", ex=jti_expiration_seconds
    )


async def is_jti_in_blocklist(jti: str) -> bool:
    result = await token_blocklist.get(name=jti)  # type: ignore
    return result is not None
