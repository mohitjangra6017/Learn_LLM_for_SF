"""
Audit API Endpoints - Task #38
Provides API endpoints for audit log access.
"""

from fastapi import APIRouter, HTTPException, Query
from app.services.audit_service import audit_service
from typing import Optional

router = APIRouter()


@router.get("/")
def get_audit_entries(
    action: Optional[str] = None,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(default=100, le=1000),
    offset: int = Query(default=0, ge=0)
):
    """
    Get audit log entries with optional filtering.
    """
    entries = audit_service.get_entries(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        status=status,
        limit=limit,
        offset=offset
    )
    
    return {
        "entries": entries,
        "count": len(entries),
        "limit": limit,
        "offset": offset
    }


@router.get("/stats")
def get_audit_stats():
    """
    Get audit log statistics.
    """
    return audit_service.get_stats()


@router.get("/job/{job_id}")
def get_job_audit_trail(job_id: int):
    """
    Get complete audit trail for a specific job.
    """
    entries = audit_service.get_job_audit_trail(job_id)
    return {
        "job_id": job_id,
        "entries": entries,
        "count": len(entries)
    }


@router.get("/actions")
def get_available_actions():
    """
    Get list of available audit action types.
    """
    return {"actions": audit_service.ACTIONS}


@router.delete("/clear")
def clear_audit_log():
    """
    Clear all audit log entries.
    """
    count = audit_service.clear()
    return {"message": f"Cleared {count} audit entries"}


@router.get("/export")
def export_audit_log():
    """
    Export audit log as JSON.
    """
    return audit_service.export_json()

