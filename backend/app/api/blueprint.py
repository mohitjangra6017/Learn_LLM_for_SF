from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.ai_service import AIService
from app.core.database import get_db
from sqlalchemy.orm import Session
from app.models.sql import DataTemplate, BlueprintTemplate
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

class BlueprintRequest(BaseModel):
    prompt: str
    metadata: Dict[str, Any] = {} # Optional context from frontend

router = APIRouter()

@router.post("/generate")
def generate_blueprint(request: BlueprintRequest, db: Session = Depends(get_db)):
    """
    Accepts a user prompt and metadata context.
    Returns a generated Data Blueprint (JSON).
    Optionally uses a blueprint template if template_id is provided.
    """
    try:
        service = AIService()
        
        # Check if using a blueprint template
        template_id = request.metadata.get("template_id")
        if template_id:
            from app.models.sql import BlueprintTemplate
            template = db.query(BlueprintTemplate).filter_by(id=template_id, is_active="true").first()
            if template:
                # Return template blueprint directly (no AI generation needed)
                template.usage_count += 1
                db.commit()
                return template.blueprint_json
        
        # Try to find a record template for this object
        obj_name = request.metadata.get("name")
        template_data = None
        if obj_name:
            template = db.query(DataTemplate).filter_by(object_type=obj_name).order_by(DataTemplate.created_at.desc()).first()
            if template:
                template_data = template.data_json
        
        blueprint = service.generate_blueprint(request.prompt, request.metadata, template_data)
        return blueprint
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/save-as-template")
def save_blueprint_as_template(
    blueprint: Dict[str, Any],
    name: str,
    description: Optional[str] = None,
    scenario_name: Optional[str] = None,
    tags: Optional[List[str]] = None,
    db: Session = Depends(get_db)
):
    """
    Saves a generated blueprint as a reusable template.
    """
    try:
        from app.models.sql import BlueprintTemplate
        from app.models.blueprint import Blueprint
        
        # Validate blueprint schema
        blueprint_obj = Blueprint(**blueprint)
        validation_result = blueprint_obj.validate_schema_strict()
        
        if not validation_result["valid"]:
            errors = "; ".join(validation_result["errors"])
            raise HTTPException(status_code=400, detail=f"Invalid blueprint schema: {errors}")
        
        # Check if template with same name exists
        existing = db.query(BlueprintTemplate).filter_by(name=name, is_active="true").first()
        if existing:
            raise HTTPException(status_code=400, detail=f"Template with name '{name}' already exists")
        
        # Create new template
        template = BlueprintTemplate(
            name=name,
            description=description,
            blueprint_json=blueprint,
            scenario_name=scenario_name,
            tags=tags or []
        )
        
        db.add(template)
        db.commit()
        db.refresh(template)
        
        return {
            "id": template.id,
            "name": template.name,
            "message": f"Blueprint saved as template '{name}'"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
