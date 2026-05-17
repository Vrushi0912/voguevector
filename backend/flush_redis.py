import asyncio
import redis.asyncio as redis

async def flush():
    try:
        r = await redis.from_url('redis://localhost:6379/0')
        await r.flushall()
        print("Redis Flushed Successfully")
        await r.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(flush())
