"""
Governor Limits API Endpoints - Task #26
Provides API endpoints for monitoring Salesforce governor limits.
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.salesforce_service import SalesforceService
from app.services.cache_service import cache
from typing import Dict, Any

router = APIRouter()


@router.get("/")
def get_all_limits():
    """
    Get all Salesforce governor limits and current usage.
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        # Try to get from cache first
        cached_limits = cache.get_governor_limits()
        if cached_limits:
            return {
                "limits": cached_limits,
                "cached": True
            }
        
        # Fetch fresh limits
        limits = sf_service.get_governor_limits()
        
        # Cache the results
        cache.set_governor_limits(limits)
        
        return {
            "limits": limits,
            "cached": False
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api")
def get_api_limits():
    """
    Get API-specific limits (daily requests, concurrent requests, etc.)
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        limits = sf_service.get_governor_limits()
        
        # Filter to API-related limits
        api_limits = {}
        api_related = [
            'DailyApiRequests',
            'DailyAsyncApexExecutions',
            'DailyBulkApiRequests',
            'DailyBulkV2QueryJobs',
            'DailyBulkV2QueryFileStorageMB',
            'ConcurrentAsyncGetReportInstances',
            'ConcurrentSyncReportRuns',
            'HourlyAsyncReportRuns',
            'HourlyDashboardRefreshes',
            'HourlyDashboardResults',
            'HourlyDashboardStatuses',
            'HourlySyncReportRuns',
            'HourlyTimeBasedWorkflow'
        ]
        
        for key in api_related:
            if key in limits:
                api_limits[key] = limits[key]
        
        return {"api_limits": api_limits}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/check")
def check_limits(required_api_calls: int = 1, required_records: int = 0):
    """
    Check if there are sufficient limits to proceed with an operation.
    
    Args:
        required_api_calls: Number of API calls needed
        required_records: Number of records to create (for storage limits)
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        can_proceed, limits_info = sf_service.check_api_limits(required_api_calls)
        
        warnings = []
        
        # Check percentage used
        if limits_info.get('percentageUsed', 0) > 80:
            warnings.append(f"API usage at {limits_info['percentageUsed']}% of daily limit")
        
        if limits_info.get('percentageUsed', 0) > 95:
            warnings.append("CRITICAL: API usage above 95% - operations may fail")
            can_proceed = False
        
        return {
            "can_proceed": can_proceed,
            "limits_info": limits_info,
            "warnings": warnings,
            "required_api_calls": required_api_calls
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/storage")
def get_storage_limits():
    """
    Get storage-related limits.
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        limits = sf_service.get_governor_limits()
        
        storage_limits = {}
        storage_related = [
            'DataStorageMB',
            'FileStorageMB',
            'DailyDurableGenericStreamingApiEvents',
            'DailyDurableStreamingApiEvents',
            'DailyGenericStreamingApiEvents',
            'DailyStreamingApiEvents',
            'DurableStreamingApiConcurrentClients',
            'StreamingApiConcurrentClients'
        ]
        
        for key in storage_related:
            if key in limits:
                storage_limits[key] = limits[key]
        
        return {"storage_limits": storage_limits}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/flows-triggers/{object_name}")
def get_automation_info(object_name: str):
    """
    Get information about active flows and triggers for an object.
    Helps understand automation that may affect test data.
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        # Try cache first
        cached = cache.get_flows_triggers(object_name)
        if cached:
            return {
                "object": object_name,
                "automation": cached,
                "cached": True
            }
        
        # Fetch fresh data
        automation_info = sf_service.get_flows_and_triggers(object_name)
        
        # Cache the results
        cache.set_flows_triggers(object_name, automation_info)
        
        return {
            "object": object_name,
            "automation": automation_info,
            "cached": False
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/relationship-graph")
def get_relationship_graph(objects: str):
    """
    Get relationship graph for a list of objects.
    Objects should be comma-separated.
    
    Example: /api/v1/limits/relationship-graph?objects=Account,Contact,Opportunity
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        object_list = [o.strip() for o in objects.split(',') if o.strip()]
        
        if not object_list:
            raise HTTPException(status_code=400, detail="No objects specified")
        
        # Try cache first
        from app.services.cache_service import hash_objects_list
        objects_hash = hash_objects_list(object_list)
        
        cached = cache.get_relationship_graph(objects_hash)
        if cached:
            return {
                "objects": object_list,
                "graph": cached,
                "cached": True
            }
        
        # Build relationship graph
        graph = sf_service.get_relationship_graph(object_list)
        
        # Cache the results
        cache.set_relationship_graph(objects_hash, graph)
        
        return {
            "objects": object_list,
            "graph": graph,
            "cached": False
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

