from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.salesforce_service import SalesforceService
from app.models.sql import DataTemplate, BlueprintTemplate
from app.models.blueprint import Blueprint
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import re
from datetime import datetime

router = APIRouter()

# Request/Response Models
class SaveBlueprintTemplateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    blueprint: Dict[str, Any]
    scenario_name: Optional[str] = None
    tags: Optional[List[str]] = []

class UpdateBlueprintTemplateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    is_active: Optional[bool] = None

def parse_sf_url(url: str):
    """
    Extracts object name and ID from a Lightning Record URL.
    Example: .../lightning/r/Account/001.../view
    """
    match = re.search(r'/lightning/r/([^/]+)/([^/]+)/view', url)
    if not match:
        raise HTTPException(status_code=400, detail="Invalid Salesforce Record URL format")
    return match.group(1), match.group(2)

@router.post("/import")
def import_template(payload: Dict[str, str], db: Session = Depends(get_db)):
    """
    Imports a record from SF and saves it as a template.
    Input: {"url": "...", "name": "Default Account"}
    """
    url = payload.get("url")
    name = payload.get("name") or "Sample Record"
    
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")
    
    obj_name, record_id = parse_sf_url(url)
    
    try:
        sf_service = SalesforceService()
        record_data = sf_service.get_record(obj_name, record_id)
        
        # We don't want to store IDs or system fields in the template
        # to avoid confusing the AI
        cleaned_data = {k: v for k, v in record_data.items() if not k.startswith('_') and k != 'attributes' and v is not None}
        
        # Save to DB
        template = DataTemplate(
            object_type=obj_name,
            name=name,
            data_json=cleaned_data
        )
        db.add(template)
        db.commit()
        db.refresh(template)
        
        return {"id": template.id, "object_type": template.object_type, "name": template.name}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/list")
def list_templates(db: Session = Depends(get_db)):
    templates = db.query(DataTemplate).all()
    return [{"id": t.id, "name": t.name, "object_type": t.object_type} for t in templates]

@router.get("/{template_id}")
def get_template(template_id: int, db: Session = Depends(get_db)):
    template = db.query(DataTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template

# Blueprint Template Endpoints
@router.post("/blueprint/save")
def save_blueprint_template(request: SaveBlueprintTemplateRequest, db: Session = Depends(get_db)):
    """
    Saves a complete blueprint as a reusable template.
    """
    try:
        # Validate blueprint schema
        blueprint = Blueprint(**request.blueprint)
        validation_result = blueprint.validate_schema_strict()
        
        if not validation_result["valid"]:
            errors = "; ".join(validation_result["errors"])
            raise HTTPException(status_code=400, detail=f"Invalid blueprint schema: {errors}")
        
        # Check if template with same name exists
        existing = db.query(BlueprintTemplate).filter_by(name=request.name, is_active="true").first()
        if existing:
            raise HTTPException(status_code=400, detail=f"Template with name '{request.name}' already exists")
        
        # Create new template
        template = BlueprintTemplate(
            name=request.name,
            description=request.description,
            blueprint_json=request.blueprint,
            scenario_name=request.scenario_name,
            tags=request.tags or [],
            version="1.0"
        )
        
        db.add(template)
        db.commit()
        db.refresh(template)
        
        return {
            "id": template.id,
            "name": template.name,
            "description": template.description,
            "scenario_name": template.scenario_name,
            "tags": template.tags,
            "version": template.version,
            "created_at": template.created_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/blueprint/list")
def list_blueprint_templates(
    db: Session = Depends(get_db),
    active_only: bool = Query(True, description="Only return active templates"),
    search: Optional[str] = Query(None, description="Search by name or scenario"),
    tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)")
):
    """
    Lists all blueprint templates with optional filtering.
    """
    try:
        query = db.query(BlueprintTemplate)
        
        if active_only:
            query = query.filter_by(is_active="true")
        
        if search:
            query = query.filter(
                (BlueprintTemplate.name.ilike(f"%{search}%")) |
                (BlueprintTemplate.scenario_name.ilike(f"%{search}%")) |
                (BlueprintTemplate.description.ilike(f"%{search}%"))
            )
        
        if tags:
            tag_list = [t.strip() for t in tags.split(",")]
            # Filter templates that have any of the specified tags
            for tag in tag_list:
                query = query.filter(BlueprintTemplate.tags.contains([tag]))
        
        templates = query.order_by(BlueprintTemplate.usage_count.desc(), BlueprintTemplate.created_at.desc()).all()
        
        return [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "scenario_name": t.scenario_name,
                "tags": t.tags,
                "version": t.version,
                "usage_count": t.usage_count,
                "created_at": t.created_at.isoformat(),
                "updated_at": t.updated_at.isoformat() if t.updated_at else None
            }
            for t in templates
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/blueprint/{template_id}")
def get_blueprint_template(template_id: int, db: Session = Depends(get_db)):
    """
    Retrieves a blueprint template by ID.
    """
    template = db.query(BlueprintTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Blueprint template not found")
    
    # Increment usage count
    template.usage_count += 1
    db.commit()
    
    return {
        "id": template.id,
        "name": template.name,
        "description": template.description,
        "scenario_name": template.scenario_name,
        "tags": template.tags,
        "version": template.version,
        "blueprint": template.blueprint_json,
        "usage_count": template.usage_count,
        "created_at": template.created_at.isoformat(),
        "updated_at": template.updated_at.isoformat() if template.updated_at else None
    }

@router.put("/blueprint/{template_id}")
def update_blueprint_template(
    template_id: int,
    request: UpdateBlueprintTemplateRequest,
    db: Session = Depends(get_db)
):
    """
    Updates a blueprint template.
    """
    template = db.query(BlueprintTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Blueprint template not found")
    
    try:
        if request.name is not None:
            # Check if new name conflicts with existing template
            existing = db.query(BlueprintTemplate).filter(
                BlueprintTemplate.name == request.name,
                BlueprintTemplate.id != template_id,
                BlueprintTemplate.is_active == "true"
            ).first()
            if existing:
                raise HTTPException(status_code=400, detail=f"Template with name '{request.name}' already exists")
            template.name = request.name
        
        if request.description is not None:
            template.description = request.description
        
        if request.tags is not None:
            template.tags = request.tags
        
        if request.is_active is not None:
            template.is_active = "true" if request.is_active else "false"
        
        template.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(template)
        
        return {
            "id": template.id,
            "name": template.name,
            "description": template.description,
            "tags": template.tags,
            "is_active": template.is_active,
            "updated_at": template.updated_at.isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/blueprint/{template_id}")
def delete_blueprint_template(template_id: int, db: Session = Depends(get_db)):
    """
    Soft deletes a blueprint template (marks as inactive).
    """
    template = db.query(BlueprintTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Blueprint template not found")
    
    try:
        template.is_active = "false"
        template.updated_at = datetime.utcnow()
        db.commit()
        
        return {"message": f"Template '{template.name}' has been deactivated"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/blueprint/{template_id}/use")
def use_blueprint_template(template_id: int, db: Session = Depends(get_db)):
    """
    Retrieves a blueprint template and increments usage count.
    Returns the blueprint ready for execution.
    """
    template = db.query(BlueprintTemplate).get(template_id)
    if not template or template.is_active != "true":
        raise HTTPException(status_code=404, detail="Blueprint template not found or inactive")
    
    # Increment usage count
    template.usage_count += 1
    db.commit()
    
    return {
        "blueprint": template.blueprint_json,
        "template_info": {
            "id": template.id,
            "name": template.name,
            "scenario_name": template.scenario_name,
            "version": template.version
        }
    }
