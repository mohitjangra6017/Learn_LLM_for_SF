"""
Blueprint Designer API - For creating custom blueprints
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.salesforce_service import SalesforceService
from app.services.org_analyzer_service import OrgAnalyzerService
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()


class CreateBlueprintRequest(BaseModel):
    """Request model for creating a custom blueprint."""
    name: str
    description: Optional[str] = None
    primary_object: str
    selected_objects: List[str]
    object_configurations: Dict[str, Any]
    flows: Optional[List[Dict]] = None
    apex_classes: Optional[List[Dict]] = None
    triggers: Optional[List[Dict]] = None
    validation_rules: Optional[Dict] = None
    tags: Optional[List[str]] = None
    category: Optional[str] = None
    created_by: Optional[str] = None


class UpdateBlueprintRequest(BaseModel):
    """Request model for updating a blueprint."""
    name: Optional[str] = None
    description: Optional[str] = None
    object_configurations: Optional[Dict[str, Any]] = None
    tags: Optional[str] = None
    category: Optional[str] = None
    is_favorite: Optional[bool] = None


@router.get("/analyze-org")
def analyze_org(
    refresh: bool = False,
    db: Session = Depends(get_db)
):
    """
    Analyze complete Salesforce org.
    Returns all objects, fields, flows, apex, triggers, etc.
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        analyzer = OrgAnalyzerService(sf_service)
        analysis = analyzer.analyze_complete_org(use_cache=not refresh)
        
        return {
            "success": True,
            "analysis": analysis
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/objects/{object_name}/details")
def get_object_details(
    object_name: str,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific object.
    Used when user selects an object in Blueprint Designer.
    """
    try:
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        analyzer = OrgAnalyzerService(sf_service)
        details = analyzer.get_object_details(object_name)
        
        return {
            "success": True,
            "object": details
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/blueprints")
def list_blueprints(
    category: Optional[str] = None,
    primary_object: Optional[str] = None,
    is_favorite: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    List all custom blueprints with optional filtering.
    """
    try:
        from app.models.blueprint_models import CustomBlueprint
        
        query = db.query(CustomBlueprint).filter_by(is_active=True)
        
        if category:
            query = query.filter_by(category=category)
        if primary_object:
            query = query.filter_by(primary_object=primary_object)
        if is_favorite is not None:
            query = query.filter_by(is_favorite=is_favorite)
        if search:
            query = query.filter(
                (CustomBlueprint.name.ilike(f"%{search}%")) |
                (CustomBlueprint.description.ilike(f"%{search}%"))
            )
        
        blueprints = query.order_by(CustomBlueprint.last_used_at.desc().nullslast()).all()
        
        return {
            "success": True,
            "blueprints": [
                {
                    "id": bp.id,
                    "name": bp.name,
                    "description": bp.description,
                    "primary_object": bp.primary_object,
                    "selected_objects": bp.selected_objects,
                    "category": bp.category,
                    "tags": bp.tags,
                    "usage_count": bp.usage_count,
                    "is_favorite": bp.is_favorite,
                    "created_at": bp.created_at.isoformat() if bp.created_at else None,
                    "last_used_at": bp.last_used_at.isoformat() if bp.last_used_at else None
                }
                for bp in blueprints
            ],
            "total": len(blueprints)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/blueprints/{blueprint_id}")
def get_blueprint(
    blueprint_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a specific blueprint by ID.
    """
    try:
        from app.models.blueprint_models import CustomBlueprint
        
        blueprint = db.query(CustomBlueprint).filter_by(id=blueprint_id, is_active=True).first()
        if not blueprint:
            raise HTTPException(status_code=404, detail="Blueprint not found")
        
        return {
            "success": True,
            "blueprint": {
                "id": blueprint.id,
                "name": blueprint.name,
                "description": blueprint.description,
                "primary_object": blueprint.primary_object,
                "selected_objects": blueprint.selected_objects,
                "object_configurations": blueprint.object_configurations,
                "flows": blueprint.flows,
                "apex_classes": blueprint.apex_classes,
                "triggers": blueprint.triggers,
                "validation_rules": blueprint.validation_rules,
                "category": blueprint.category,
                "tags": blueprint.tags,
                "usage_count": blueprint.usage_count,
                "is_favorite": blueprint.is_favorite,
                "created_by": blueprint.created_by,
                "created_at": blueprint.created_at.isoformat() if blueprint.created_at else None,
                "last_used_at": blueprint.last_used_at.isoformat() if blueprint.last_used_at else None
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/blueprints")
def create_blueprint(
    request: CreateBlueprintRequest,
    db: Session = Depends(get_db)
):
    """
    Create a new custom blueprint.
    """
    try:
        from app.models.blueprint_models import CustomBlueprint
        
        blueprint = CustomBlueprint(
            name=request.name,
            description=request.description,
            primary_object=request.primary_object,
            selected_objects=request.selected_objects,
            object_configurations=request.object_configurations,
            flows=request.flows,
            apex_classes=request.apex_classes,
            triggers=request.triggers,
            validation_rules=request.validation_rules,
            tags=request.tags,
            category=request.category,
            created_by=request.created_by
        )
        
        db.add(blueprint)
        db.commit()
        db.refresh(blueprint)
        
        return {
            "success": True,
            "message": "Blueprint created successfully",
            "blueprint_id": blueprint.id,
            "blueprint": {
                "id": blueprint.id,
                "name": blueprint.name,
                "primary_object": blueprint.primary_object
            }
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/blueprints/{blueprint_id}")
def update_blueprint(
    blueprint_id: int,
    request: UpdateBlueprintRequest,
    db: Session = Depends(get_db)
):
    """
    Update an existing blueprint.
    """
    try:
        from app.models.blueprint_models import CustomBlueprint
        
        blueprint = db.query(CustomBlueprint).filter_by(id=blueprint_id).first()
        if not blueprint:
            raise HTTPException(status_code=404, detail="Blueprint not found")
        
        if request.name is not None:
            blueprint.name = request.name
        if request.description is not None:
            blueprint.description = request.description
        if request.object_configurations is not None:
            blueprint.object_configurations = request.object_configurations
        if request.tags is not None:
            blueprint.tags = request.tags
        if request.category is not None:
            blueprint.category = request.category
        if request.is_favorite is not None:
            blueprint.is_favorite = request.is_favorite
        
        db.commit()
        db.refresh(blueprint)
        
        return {
            "success": True,
            "message": "Blueprint updated successfully",
            "blueprint_id": blueprint.id
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/blueprints/{blueprint_id}")
def delete_blueprint(
    blueprint_id: int,
    hard_delete: bool = False,
    db: Session = Depends(get_db)
):
    """
    Delete a blueprint (soft delete by default).
    """
    try:
        from app.models.blueprint_models import CustomBlueprint
        
        blueprint = db.query(CustomBlueprint).filter_by(id=blueprint_id).first()
        if not blueprint:
            raise HTTPException(status_code=404, detail="Blueprint not found")
        
        if hard_delete:
            db.delete(blueprint)
        else:
            blueprint.is_active = False
        
        db.commit()
        
        return {
            "success": True,
            "message": f"Blueprint {'deleted' if hard_delete else 'deactivated'} successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/blueprints/{blueprint_id}/favorite")
def toggle_favorite(
    blueprint_id: int,
    db: Session = Depends(get_db)
):
    """
    Toggle favorite status of a blueprint.
    """
    try:
        from app.models.blueprint_models import CustomBlueprint
        
        blueprint = db.query(CustomBlueprint).filter_by(id=blueprint_id).first()
        if not blueprint:
            raise HTTPException(status_code=404, detail="Blueprint not found")
        
        blueprint.is_favorite = not blueprint.is_favorite
        db.commit()
        
        return {
            "success": True,
            "is_favorite": blueprint.is_favorite
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/blueprints/{blueprint_id}/use")
def mark_blueprint_used(
    blueprint_id: int,
    db: Session = Depends(get_db)
):
    """
    Mark a blueprint as used (updates usage stats).
    """
    try:
        from app.models.blueprint_models import CustomBlueprint
        
        blueprint = db.query(CustomBlueprint).filter_by(id=blueprint_id).first()
        if not blueprint:
            raise HTTPException(status_code=404, detail="Blueprint not found")
        
        blueprint.usage_count += 1
        blueprint.last_used_at = datetime.utcnow()
        db.commit()
        
        return {
            "success": True,
            "usage_count": blueprint.usage_count
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

