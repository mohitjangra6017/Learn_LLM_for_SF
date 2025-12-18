"""
Cache API Endpoints - Task #18
Provides API endpoints for cache management.
"""

from fastapi import APIRouter, HTTPException
from app.services.cache_service import cache
from typing import Optional

router = APIRouter()


@router.get("/stats")
def get_cache_stats():
    """
    Get cache statistics.
    """
    stats = cache.get_stats()
    return {"stats": stats}


@router.delete("/clear")
def clear_cache(prefix: Optional[str] = None):
    """
    Clear cache entries.
    If prefix is provided, only clears entries with that prefix.
    """
    count = cache.clear(prefix)
    return {
        "message": f"Cleared {count} cache entries",
        "prefix": prefix or "all"
    }


@router.delete("/key/{key}")
def delete_cache_key(key: str):
    """
    Delete a specific cache key.
    """
    deleted = cache.delete(key)
    if deleted:
        return {"message": f"Deleted cache key: {key}"}
    else:
        raise HTTPException(status_code=404, detail=f"Cache key not found: {key}")


@router.get("/metadata/{object_name}")
def get_cached_metadata(object_name: str):
    """
    Get cached metadata for an object (if available).
    """
    metadata = cache.get_object_metadata(object_name)
    if metadata:
        return {
            "object": object_name,
            "metadata": metadata,
            "cached": True
        }
    return {
        "object": object_name,
        "metadata": None,
        "cached": False,
        "message": "No cached metadata found"
    }

