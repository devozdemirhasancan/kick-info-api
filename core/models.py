"""
Core models for the Kick API
"""
from typing import Dict, Optional
from pydantic import BaseModel


class ChannelData(BaseModel):
    """Response model for channel data"""
    channel: str
    viewers: Optional[int]
    followers: Optional[int]
    error: Optional[str]


class CacheData(BaseModel):
    """Model for cached data"""
    data: ChannelData
    timestamp: float
    ttl: int
