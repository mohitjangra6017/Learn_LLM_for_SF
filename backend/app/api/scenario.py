"""
Scenario API Endpoints - Task #23
Provides API endpoints for predefined test data scenarios.
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.scenario_service import scenario_service
from app.services.salesforce_service import SalesforceService
from app.services.execution_service import ExecutionService
from typing import Dict, Any, Optional
from pydantic import BaseModel

router = APIRouter()


class ScenarioExecuteRequest(BaseModel):
    """Request model for executing a scenario."""
    scenario_id: str
    overrides: Optional[Dict[str, Dict[str, Any]]] = None
    count_multiplier: Optional[int] = 1  # Multiply all counts by this factor
    auto_cleanup_hours: Optional[int] = 24


class CustomScenarioRequest(BaseModel):
    """Request model for creating a custom scenario."""
    name: str
    description: str
    objects: list
    execution_order: list
    category: Optional[str] = 'custom'


@router.get("/")
def list_scenarios(category: str = None):
    """
    List all available predefined scenarios.
    Optionally filter by category.
    """
    scenarios = scenario_service.list_scenarios(category)
    categories = scenario_service.get_categories()
    
    return {
        "scenarios": scenarios,
        "categories": categories,
        "total": len(scenarios)
    }


@router.get("/categories")
def list_categories():
    """
    List all scenario categories.
    """
    return {"categories": scenario_service.get_categories()}


@router.get("/{scenario_id}")
def get_scenario(scenario_id: str):
    """
    Get details of a specific scenario.
    """
    scenario = scenario_service.get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found")
    
    return {
        "id": scenario_id,
        **scenario
    }


@router.get("/{scenario_id}/blueprint")
def get_scenario_blueprint(
    scenario_id: str,
    db: Session = Depends(get_db)
):
    """
    Get the blueprint for a scenario without executing it.
    Useful for previewing what will be created.
    """
    try:
        blueprint = scenario_service.get_scenario_blueprint(scenario_id)
        return {"blueprint": blueprint}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{scenario_id}/execute")
def execute_scenario(
    scenario_id: str,
    request: ScenarioExecuteRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Execute a predefined scenario to create test data.
    """
    try:
        # Get blueprint from scenario
        blueprint = scenario_service.get_scenario_blueprint(scenario_id, request.overrides)
        
        # Apply count multiplier
        if request.count_multiplier and request.count_multiplier > 1:
            for obj in blueprint.get('objects', []):
                obj['count'] = obj.get('count', 1) * request.count_multiplier
        
        # Connect to Salesforce
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        # Create and execute job
        executor = ExecutionService(db, sf_service)
        job = executor.create_job(
            blueprint,
            f"Scenario: {scenario_id}",
            auto_cleanup_hours=request.auto_cleanup_hours
        )
        
        background_tasks.add_task(executor.execute_job, job.id)
        
        return {
            "job_id": job.id,
            "runId": f"RUN-{job.id:05d}",
            "scenario_id": scenario_id,
            "status": "PENDING",
            "blueprint": blueprint
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/custom")
def create_custom_scenario(
    request: CustomScenarioRequest,
    db: Session = Depends(get_db)
):
    """
    Create a custom scenario for reuse.
    """
    try:
        scenario_id = scenario_service.create_custom_scenario(
            name=request.name,
            description=request.description,
            objects=request.objects,
            execution_order=request.execution_order,
            category=request.category
        )
        
        return {
            "scenario_id": scenario_id,
            "message": f"Custom scenario '{request.name}' created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{scenario_id}/negative-tests/{object_type}/{field_name}")
def get_negative_test_variations(
    scenario_id: str,
    object_type: str,
    field_name: str,
    field_type: str = "string"
):
    """
    Get negative test data variations for a field.
    Useful for boundary and edge case testing.
    """
    variations = scenario_service.get_negative_test_variations(
        object_type, field_name, field_type
    )
    
    return {
        "object_type": object_type,
        "field_name": field_name,
        "field_type": field_type,
        "variations": variations,
        "total": len(variations)
    }

