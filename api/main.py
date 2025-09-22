"""
FastAPI application for Kick.com data API with global browser instance
"""
from fastapi import FastAPI

from core.models import ChannelData
from scraper.kick_scraper import KickScraper
from cache.redis_cache import RedisCache
from config.settings import settings


# Global browser instance (like original code)
app = FastAPI(
    title="Kick.com Data API",
    description="API for fetching viewer and follower counts from Kick.com channels using browser automation",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Global instances
scraper = KickScraper()
cache = RedisCache()

app.state.playwright = None
app.state.browser = None
app.state.context = None


@app.on_event("startup")
async def startup():
    """Initialize global browser instance and cache"""
    await scraper.initialize()
    await cache.initialize()


@app.on_event("shutdown")
async def shutdown():
    """Clean up browser resources and cache"""
    await scraper.cleanup()
    await cache.close()


@app.get("/", response_model=dict, summary="API Information", description="Get basic information about the Kick.com Data API")
async def root():
    """Root endpoint for basic API info"""
    return {
        "message": "Kick.com Data API",
        "version": "2.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "endpoints": [
            "/api/followers/user/{username}",
            "/api/viewers/user/{username}",
            "/api/cache/stats",
            "/api/cache/{username}",
            "/api/cache"
        ]
    }


@app.get("/api/followers/user/{username}", response_model=ChannelData, summary="Get Follower Count", description="Get the follower count for a Kick.com channel using browser automation")
async def get_followers(username: str):
    """
    Get follower count for a Kick channel using browser page load

    - **username**: The channel username (e.g., 'xqc', 'pokimane')
    - Returns cached data if available, otherwise fetches fresh data
    """
    # Try cache first
    cached_data = await cache.get(username, "followers")
    if cached_data:
        return cached_data

    # Fetch fresh data
    try:
        result = await scraper.analyze_channel(username)
        data = ChannelData(
            channel=username,
            viewers=result['viewers'],
            followers=result['followers'],
            error=result['error']
        )

        # Cache the result
        await cache.set(username, "followers", data)

        return data
    except Exception as e:
        error_data = ChannelData(
            channel=username,
            viewers=None,
            followers=None,
            error=str(e)
        )
        return error_data


@app.get("/api/viewers/user/{username}", response_model=ChannelData, summary="Get Viewer Count", description="Get the current viewer count for a Kick.com channel using browser automation")
async def get_viewers(username: str):
    """
    Get viewer count for a Kick channel using browser page load

    - **username**: The channel username (e.g., 'xqc', 'pokimane')
    - Returns cached data if available, otherwise fetches fresh data
    """
    # Try cache first
    cached_data = await cache.get(username, "viewers")
    if cached_data:
        return cached_data

    # Fetch fresh data
    try:
        result = await scraper.analyze_channel(username)
        data = ChannelData(
            channel=username,
            viewers=result['viewers'],
            followers=result['followers'],
            error=result['error']
        )

        # Cache the result
        await cache.set(username, "viewers", data)

        return data
    except Exception as e:
        error_data = ChannelData(
            channel=username,
            viewers=None,
            followers=None,
            error=str(e)
        )
        return error_data


@app.get("/api/cache/stats", summary="Cache Statistics", description="Get Redis cache statistics and connection status")
async def get_cache_stats():
    """Get cache statistics"""
    return await cache.get_stats()


@app.delete("/api/cache/{username}", summary="Invalidate Channel Cache", description="Invalidate cached data for a specific channel")
async def invalidate_cache(username: str):
    """
    Invalidate cache for a specific channel

    - **username**: The channel username to invalidate
    """
    await cache.invalidate(username)
    return {"message": f"Cache invalidated for channel: {username}"}


@app.delete("/api/cache", summary="Clear All Cache", description="Clear all cached data from Redis")
async def clear_all_cache():
    """Clear all cached data"""
    await cache.clear_all()
    return {"message": "All cache cleared"}
