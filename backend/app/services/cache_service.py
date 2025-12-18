"""
Metadata Caching Service - Task #18
Provides in-memory caching for Salesforce metadata to reduce API calls.
"""

import time
from typing import Dict, Any, Optional
from functools import wraps
import hashlib
import json

# Simple in-memory cache (can be extended to Redis later)
_metadata_cache: Dict[str, Dict[str, Any]] = {}

# Cache configuration
DEFAULT_TTL = 3600  # 1 hour default TTL for metadata
VALIDATION_RULES_TTL = 1800  # 30 minutes for validation rules (can change more frequently)
PICKLIST_TTL = 3600  # 1 hour for picklist values
LIMITS_TTL = 300  # 5 minutes for governor limits


class CacheService:
    """
    In-memory cache service for Salesforce metadata.
    Reduces API calls and improves performance.
    """
    
    def __init__(self, default_ttl: int = DEFAULT_TTL):
        self.default_ttl = default_ttl
    
    def _make_key(self, prefix: str, *args) -> str:
        """Create a cache key from prefix and arguments."""
        key_parts = [prefix] + [str(arg) for arg in args]
        return ":".join(key_parts)
    
    def get(self, key: str) -> Optional[Any]:
        """Get a value from cache if it exists and hasn't expired."""
        if key not in _metadata_cache:
            return None
        
        entry = _metadata_cache[key]
        if time.time() > entry['expires_at']:
            # Entry expired, remove it
            del _metadata_cache[key]
            return None
        
        return entry['value']
    
    def set(self, key: str, value: Any, ttl: int = None) -> None:
        """Set a value in cache with TTL."""
        ttl = ttl or self.default_ttl
        _metadata_cache[key] = {
            'value': value,
            'expires_at': time.time() + ttl,
            'created_at': time.time()
        }
    
    def delete(self, key: str) -> bool:
        """Delete a key from cache."""
        if key in _metadata_cache:
            del _metadata_cache[key]
            return True
        return False
    
    def clear(self, prefix: str = None) -> int:
        """Clear cache entries. If prefix provided, only clear matching keys."""
        if prefix is None:
            count = len(_metadata_cache)
            _metadata_cache.clear()
            return count
        
        keys_to_delete = [k for k in _metadata_cache.keys() if k.startswith(prefix)]
        for key in keys_to_delete:
            del _metadata_cache[key]
        return len(keys_to_delete)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total = len(_metadata_cache)
        expired = sum(1 for entry in _metadata_cache.values() 
                     if time.time() > entry['expires_at'])
        
        return {
            'total_entries': total,
            'expired_entries': expired,
            'active_entries': total - expired,
            'cache_keys': list(_metadata_cache.keys())
        }
    
    # Metadata-specific methods
    def get_object_metadata(self, object_name: str) -> Optional[Dict]:
        """Get cached object metadata."""
        return self.get(self._make_key("metadata", object_name))
    
    def set_object_metadata(self, object_name: str, metadata: Dict) -> None:
        """Cache object metadata."""
        self.set(self._make_key("metadata", object_name), metadata, DEFAULT_TTL)
    
    def get_validation_rules(self, object_name: str) -> Optional[list]:
        """Get cached validation rules."""
        return self.get(self._make_key("validation_rules", object_name))
    
    def set_validation_rules(self, object_name: str, rules: list) -> None:
        """Cache validation rules."""
        self.set(self._make_key("validation_rules", object_name), rules, VALIDATION_RULES_TTL)
    
    def get_picklist_dependencies(self, object_name: str) -> Optional[Dict]:
        """Get cached picklist dependencies."""
        return self.get(self._make_key("picklist_deps", object_name))
    
    def set_picklist_dependencies(self, object_name: str, dependencies: Dict) -> None:
        """Cache picklist dependencies."""
        self.set(self._make_key("picklist_deps", object_name), dependencies, PICKLIST_TTL)
    
    def get_flows_triggers(self, object_name: str) -> Optional[Dict]:
        """Get cached flows and triggers info."""
        return self.get(self._make_key("flows_triggers", object_name))
    
    def set_flows_triggers(self, object_name: str, data: Dict) -> None:
        """Cache flows and triggers info."""
        self.set(self._make_key("flows_triggers", object_name), data, DEFAULT_TTL)
    
    def get_governor_limits(self) -> Optional[Dict]:
        """Get cached governor limits."""
        return self.get(self._make_key("limits"))
    
    def set_governor_limits(self, limits: Dict) -> None:
        """Cache governor limits."""
        self.set(self._make_key("limits"), limits, LIMITS_TTL)
    
    def get_relationship_graph(self, objects_hash: str) -> Optional[Dict]:
        """Get cached relationship graph."""
        return self.get(self._make_key("relationship_graph", objects_hash))
    
    def set_relationship_graph(self, objects_hash: str, graph: Dict) -> None:
        """Cache relationship graph."""
        self.set(self._make_key("relationship_graph", objects_hash), graph, DEFAULT_TTL)


# Global cache instance
cache = CacheService()


def cached(ttl: int = DEFAULT_TTL, key_prefix: str = None):
    """
    Decorator to cache function results.
    
    Usage:
        @cached(ttl=3600, key_prefix="metadata")
        def get_metadata(object_name):
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Build cache key
            prefix = key_prefix or func.__name__
            key_parts = [prefix]
            key_parts.extend(str(arg) for arg in args)
            key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
            cache_key = ":".join(key_parts)
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Call function and cache result
            result = func(*args, **kwargs)
            if result is not None:
                cache.set(cache_key, result, ttl)
            
            return result
        return wrapper
    return decorator


def hash_objects_list(objects: list) -> str:
    """Create a hash key from a list of object names."""
    sorted_objects = sorted(objects)
    return hashlib.md5(json.dumps(sorted_objects).encode()).hexdigest()[:16]

