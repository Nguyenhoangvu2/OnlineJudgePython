# backend/app/core/redis_client.py

import json
import redis.asyncio as redis
from typing import Optional, Any, List, Dict, Callable, Awaitable
from contextlib import asynccontextmanager
import logging
import asyncio
from datetime import datetime

# from app.config import settings  # TẠM COMMENT

logger = logging.getLogger(__name__)


# ================= TEMPORARY SETTINGS =================
class TempSettings:
    REDIS_URL: str = "redis://localhost:6379/0"

settings = TempSettings()


class RedisClient:
    """Async Redis client wrapper with full features"""

    def __init__(self):
        self.client: Optional[redis.Redis] = None
        self._pubsub: Optional[redis.client.PubSub] = None
        self._subscriptions: Dict[str, List[Callable]] = {}

    # ================= CONNECTION =================
    async def ping(self) -> bool:
        """Check if Redis is connected."""
        if not self.client:
            return False
        try:
            return await self.client.ping()
        except Exception:
            return False

    async def connect(self) -> bool:
        """Connect to Redis with retry logic"""
        if self.client:
            return True

        retries = 3
        for attempt in range(retries):
            try:
                self.client = await redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    socket_keepalive=True,
                    retry_on_timeout=True,
                    max_connections=20,
                )
                await self.client.ping()
                logger.info(f"✅ Redis connected to {settings.REDIS_URL}")
                return True
            except Exception as e:
                logger.warning(f"Redis connection attempt {attempt + 1}/{retries} failed: {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(1)
                else:
                    logger.error("❌ Redis connection failed after all retries")
                    self.client = None
                    return False
        return False

    async def ensure_connection(self) -> bool:
        """Ensure Redis is connected, return connection status"""
        if not self.client:
            return await self.connect()
        return True

    async def health_check(self) -> Dict[str, Any]:
        """Check Redis health"""
        try:
            if not self.client:
                await self.connect()
            
            if not self.client:
                return {"status": "disconnected", "error": "No connection"}
            
            start = datetime.utcnow()
            await self.client.ping()
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            info = await self.client.info("stats")
            
            return {
                "status": "healthy",
                "latency_ms": round(latency, 2),
                "connected_clients": info.get("connected_clients", 0),
                "total_commands": info.get("total_commands_processed", 0),
                "keyspace": await self._get_keyspace_info()
            }
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return {"status": "unhealthy", "error": str(e)}

    async def _get_keyspace_info(self) -> Dict[str, int]:
        """Get keyspace information"""
        if not self.client:
            return {}
        try:
            info = await self.client.info("keyspace")
            result = {}
            for db, data in info.items():
                # Parse "keys=X" from string like "keys=10,expires=5"
                if "keys=" in data:
                    result[db] = int(data.split("keys=")[1].split(",")[0])
            return result
        except Exception:
            return {}

    async def close(self):
        """Close Redis connection"""
        if self._pubsub:
            await self._pubsub.close()
        if self.client:
            await self.client.close()
            self.client = None
            logger.info("Redis connection closed")

    # ================= BASIC OPERATIONS =================
    async def set(
        self, 
        key: str, 
        value: Any, 
        expire: Optional[int] = None,
        nx: bool = False,
        xx: bool = False
    ) -> bool:
        """Set key-value with optional expiration"""
        if not await self.ensure_connection():
            return False

        try:
            if not isinstance(value, str):
                value = json.dumps(value)

            if nx:
                result = await self.client.setnx(key, value)
            elif xx:
                result = await self.client.set(key, value, xx=True)
            else:
                result = await self.client.set(key, value)

            if expire and result:
                await self.client.expire(key, expire)
            return bool(result)
        except Exception as e:
            logger.error(f"Redis set failed: {key} → {e}")
            return False

    async def get(self, key: str, as_json: bool = True) -> Optional[Any]:
        """Get value by key"""
        if not await self.ensure_connection():
            return None

        try:
            value = await self.client.get(key)
            if value and as_json:
                try:
                    return json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    return value
            return value
        except Exception as e:
            logger.error(f"Redis get failed: {key} → {e}")
            return None

    async def delete(self, *keys: str) -> int:
        """Delete one or more keys"""
        if not await self.ensure_connection():
            return 0

        try:
            return await self.client.delete(*keys)
        except Exception as e:
            logger.error(f"Redis delete failed: {e}")
            return 0

    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        if not await self.ensure_connection():
            return False
        try:
            return await self.client.exists(key) > 0
        except Exception as e:
            logger.error(f"Redis exists failed: {e}")
            return False

    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration on key"""
        if not await self.ensure_connection():
            return False
        try:
            return await self.client.expire(key, seconds)
        except Exception as e:
            logger.error(f"Redis expire failed: {e}")
            return False

    async def ttl(self, key: str) -> int:
        """Get remaining TTL in seconds"""
        if not await self.ensure_connection():
            return -2
        try:
            return await self.client.ttl(key)
        except Exception as e:
            logger.error(f"Redis ttl failed: {e}")
            return -2

    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment key by amount"""
        if not await self.ensure_connection():
            return 0
        try:
            return await self.client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Redis incr failed: {e}")
            return 0

    async def decr(self, key: str, amount: int = 1) -> int:
        """Decrement key by amount"""
        if not await self.ensure_connection():
            return 0
        try:
            return await self.client.decrby(key, amount)
        except Exception as e:
            logger.error(f"Redis decr failed: {e}")
            return 0

    # ================= BATCH OPERATIONS =================
    @asynccontextmanager
    async def pipeline(self):
        """Pipeline for batch operations"""
        if not await self.ensure_connection():
            yield None
            return
        
        async with self.client.pipeline() as pipe:
            yield pipe
            await pipe.execute()

    async def set_many(self, mapping: Dict[str, Any], expire: Optional[int] = None) -> bool:
        """Set multiple key-value pairs"""
        if not await self.ensure_connection():
            return False
        
        try:
            async with self.pipeline() as pipe:
                if pipe is None:
                    return False
                for key, value in mapping.items():
                    if not isinstance(value, str):
                        value = json.dumps(value)
                    await pipe.set(key, value)
                    if expire:
                        await pipe.expire(key, expire)
            return True
        except Exception as e:
            logger.error(f"Redis set_many failed: {e}")
            return False

    async def get_many(self, keys: List[str], as_json: bool = True) -> Dict[str, Any]:
        """Get multiple keys"""
        if not await self.ensure_connection():
            return {}
        
        try:
            values = await self.client.mget(keys)
            result = {}
            for key, value in zip(keys, values):
                if value and as_json:
                    try:
                        result[key] = json.loads(value)
                    except (json.JSONDecodeError, TypeError):
                        result[key] = value
                else:
                    result[key] = value
            return result
        except Exception as e:
            logger.error(f"Redis get_many failed: {e}")
            return {}

    # ================= QUEUE =================
    QUEUE_KEY = "submission:queue"
    RESULT_KEY_PREFIX = "submission:result:"

    async def push_submission(self, submission_id: int) -> bool:
        """Push submission to processing queue"""
        if not await self.ensure_connection():
            return False
        try:
            result = await self.client.lpush(self.QUEUE_KEY, str(submission_id))
            return result > 0
        except Exception as e:
            logger.error(f"Push submission failed: {e}")
            return False

    async def pop_submission(self, timeout: int = 0) -> Optional[int]:
        """Pop submission from queue"""
        if not await self.ensure_connection():
            return None
        
        try:
            if timeout > 0:
                value = await self.client.brpop(self.QUEUE_KEY, timeout=timeout)
                if value:
                    return int(value[1])
            else:
                value = await self.client.rpop(self.QUEUE_KEY)
                if value:
                    return int(value)
            return None
        except Exception as e:
            logger.error(f"Pop submission failed: {e}")
            return None

    async def get_queue_length(self) -> int:
        """Get queue size"""
        if not await self.ensure_connection():
            return 0
        try:
            return await self.client.llen(self.QUEUE_KEY)
        except Exception as e:
            logger.error(f"Queue length failed: {e}")
            return 0

    async def peek_queue(self, count: int = 10) -> List[int]:
        """Peek at queue without popping"""
        if not await self.ensure_connection():
            return []
        try:
            values = await self.client.lrange(self.QUEUE_KEY, 0, count - 1)
            return [int(v) for v in values if v]
        except Exception as e:
            logger.error(f"Queue peek failed: {e}")
            return []

    # ================= RESULT STORAGE =================
    async def store_submission_result(self, submission_id: int, result: dict, ttl: int = 3600) -> bool:
        """Store submission result with TTL"""
        return await self.set(f"{self.RESULT_KEY_PREFIX}{submission_id}", result, expire=ttl)

    async def get_submission_result(self, submission_id: int) -> Optional[dict]:
        """Get submission result"""
        return await self.get(f"{self.RESULT_KEY_PREFIX}{submission_id}")

    # ================= CACHE =================
    async def cache_problem(self, problem_id: int, data: dict, ttl: int = 300) -> bool:
        """Cache problem data"""
        return await self.set(f"problem:{problem_id}", data, expire=ttl)

    async def get_cached_problem(self, problem_id: int) -> Optional[dict]:
        """Get cached problem"""
        return await self.get(f"problem:{problem_id}")

    async def invalidate_problem_cache(self, problem_id: int) -> bool:
        """Invalidate problem cache"""
        return await self.delete(f"problem:{problem_id}") > 0

    async def cache_user_submissions(self, user_id: int, submissions: list, ttl: int = 60) -> bool:
        """Cache user submissions list"""
        return await self.set(f"user:{user_id}:submissions", submissions, expire=ttl)

    # ================= RATE LIMITING =================
    async def is_rate_limited(
        self,
        user_id: int,
        action: str,
        limit: int = 10,
        window: int = 60
    ) -> bool:
        """Check if user is rate limited for an action."""
        key = f"ratelimit:{user_id}:{action}"
        
        try:
            current = await self.incr(key)
            if current == 1:
                await self.expire(key, window)
            return current > limit
        except Exception as e:
            logger.error(f"Rate limit error: {e}")
            return False

    async def get_rate_limit_remaining(
        self,
        user_id: int,
        action: str,
        limit: int = 10
    ) -> int:
        """Get remaining rate limit quota"""
        key = f"ratelimit:{user_id}:{action}"
        
        try:
            current = await self.get(key, as_json=False)
            if not current:
                return limit
            return max(0, limit - int(current))
        except Exception:
            return limit

    # ================= LOCK =================
    async def acquire_lock(self, lock_name: str, timeout: int = 10) -> bool:
        """Acquire distributed lock"""
        key = f"lock:{lock_name}"
        return await self.set(key, "locked", expire=timeout, nx=True)

    async def release_lock(self, lock_name: str) -> bool:
        """Release distributed lock"""
        key = f"lock:{lock_name}"
        return await self.delete(key) > 0

    @asynccontextmanager
    async def distributed_lock(self, lock_name: str, timeout: int = 10):
        """Context manager for distributed lock"""
        acquired = await self.acquire_lock(lock_name, timeout)
        if not acquired:
            raise Exception(f"Could not acquire lock: {lock_name}")
        try:
            yield
        finally:
            await self.release_lock(lock_name)


# Global instance
redis_client = RedisClient()


print("=" * 60)
print("✅ REDIS CLIENT LOADED SUCCESSFULLY")
print(f"   Redis URL: {settings.REDIS_URL}")
print("=" * 60)