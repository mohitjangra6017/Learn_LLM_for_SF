"""
API endpoints matching Phase 4 API Contract Specification
"""
from fastapi import APIRouter, HTTPException, Depends, Header, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.salesforce_service import SalesforceService
from app.services.execution_service import ExecutionService
from app.services.ai_service import AIService
from app.models.sql import ExecutionJob
from typing import Dict, Any, Optional, List
from pydantic import BaseModel
import uuid

router = APIRouter()

# Request/Response Models
class CreateDataRequest(BaseModel):
    scenarioName: str
    environment: Optional[str] = "UAT"
    options: Optional[Dict[str, Any]] = {
        "negativeData": False,
        "reuseExisting": True,
        "autoCleanup": True
    }

class CreateDataResponse(BaseModel):
    runId: str
    status: str
    createdRecords: Dict[str, str]

class ValidateDataRequest(BaseModel):
    scenarioName: str

class ValidateDataResponse(BaseModel):
    status: str
    warnings: List[str]

class ReplayDataRequest(BaseModel):
    runId: str

class CleanupDataRequest(BaseModel):
    runId: str

class ErrorResponse(BaseModel):
    errorCode: str
    message: str
    suggestedAction: Optional[str] = None

# Error Codes as per Phase 4
class ErrorCodes:
    AUTH_FAILED = "AUTH_FAILED"
    METADATA_MISSING = "METADATA_MISSING"
    VALIDATION_RULE_FAILURE = "VALIDATION_RULE_FAILURE"
    PICKLIST_DEPENDENCY_ERROR = "PICKLIST_DEPENDENCY_ERROR"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    GOVERNOR_LIMIT_EXCEEDED = "GOVERNOR_LIMIT_EXCEEDED"
    SCENARIO_NOT_FOUND = "SCENARIO_NOT_FOUND"
    JOB_NOT_FOUND = "JOB_NOT_FOUND"

def get_salesforce_service(
    x_sf_token: Optional[str] = Header(None, alias="X-SF-Token"),
    x_sf_instance: Optional[str] = Header(None, alias="X-SF-Instance")
) -> SalesforceService:
    """Dependency to get Salesforce service with optional token/instance"""
    return SalesforceService(access_token=x_sf_token, instance_url=x_sf_instance)

@router.post("/create", response_model=CreateDataResponse)
async def create_test_data(
    request: CreateDataRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    sf_service: SalesforceService = Depends(get_salesforce_service)
):
    """
    Creates Salesforce test data based on a business scenario using AI intelligence.
    Matches Phase 4 API Contract: POST /api/v1/data/create
    """
    try:
        if not sf_service.sf:
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    errorCode=ErrorCodes.AUTH_FAILED,
                    message="Salesforce not connected",
                    suggestedAction="Please authenticate with Salesforce first"
                ).dict()
            )

        # Generate blueprint using AI
        ai_service = AIService()
        
        # For now, use a simple prompt. In future, this should fetch scenario details
        prompt = f"Generate test data for scenario: {request.scenarioName}"
        
        # Get metadata for common objects (this should be enhanced to detect scenario objects)
        metadata = {}
        try:
            metadata = sf_service.get_object_metadata("Account")
        except:
            pass
        
        blueprint_data = ai_service.generate_blueprint(prompt, metadata)
        
        # Extract cleanup options from request
        auto_cleanup = request.options.get("autoCleanup", True)
        cleanup_hours = 24  # Default TTL: 24 hours
        if "cleanupAfterHours" in request.options:
            cleanup_hours = request.options["cleanupAfterHours"]
        
        cleanup_tag = request.options.get("cleanupTag", "AI_TEST_DATA")
        
        # Create execution job with cleanup scheduling
        executor = ExecutionService(db, sf_service)
        auto_cleanup_hours = cleanup_hours if auto_cleanup else None
        job = executor.create_job(blueprint_data, prompt, auto_cleanup_hours=auto_cleanup_hours, cleanup_tag=cleanup_tag)
        
        # Generate runId (using job.id for now, but should be more unique)
        run_id = f"RUN-{job.id:05d}"
        
        # Execute in background
        background_tasks.add_task(executor.execute_job, job.id)
        
        # Return immediately with runId
        return CreateDataResponse(
            runId=run_id,
            status="PENDING",
            createdRecords={}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                errorCode="INTERNAL_ERROR",
                message=str(e),
                suggestedAction="Please check logs and try again"
            ).dict()
        )

@router.post("/validate", response_model=ValidateDataResponse)
async def validate_test_data(
    request: ValidateDataRequest,
    sf_service: SalesforceService = Depends(get_salesforce_service)
):
    """
    Validates whether required data for a scenario can be created in the target org.
    Matches Phase 4 API Contract: POST /api/v1/data/validate
    """
    try:
        if not sf_service.sf:
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    errorCode=ErrorCodes.AUTH_FAILED,
                    message="Salesforce not connected"
                ).dict()
            )
        
        # For MVP, basic validation - check if org is accessible
        # In future, this should validate metadata, permissions, etc.
        warnings = []
        
        return ValidateDataResponse(
            status="VALID",
            warnings=warnings
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                errorCode="INTERNAL_ERROR",
                message=str(e)
            ).dict()
        )

@router.post("/replay")
async def replay_test_data(
    request: ReplayDataRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    sf_service: SalesforceService = Depends(get_salesforce_service)
):
    """
    Recreates a previously generated dataset using a stored blueprint version.
    Supports replaying from:
    - runId (e.g., RUN-12345) - replays from execution job
    - blueprint template ID - replays from saved template
    
    Matches Phase 4 API Contract: POST /api/v1/data/replay
    """
    try:
        if not sf_service.sf:
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    errorCode=ErrorCodes.AUTH_FAILED,
                    message="Salesforce not connected"
                ).dict()
            )
        
        blueprint_json = None
        replay_source = None
        original_prompt = None
        
        # Check if runId is a template ID (numeric only) or runId format (RUN-XXXXX)
        if request.runId.startswith("RUN-") or request.runId.startswith("run-"):
            # Extract job ID from runId (format: RUN-12345)
            try:
                job_id = int(request.runId.split("-")[-1])
            except:
                raise HTTPException(
                    status_code=400,
                    detail=ErrorResponse(
                        errorCode=ErrorCodes.JOB_NOT_FOUND,
                        message=f"Invalid runId format: {request.runId}"
                    ).dict()
                )
            
            # Find the original job
            job = db.query(ExecutionJob).get(job_id)
            if not job:
                raise HTTPException(
                    status_code=404,
                    detail=ErrorResponse(
                        errorCode=ErrorCodes.JOB_NOT_FOUND,
                        message=f"Job with runId {request.runId} not found"
                    ).dict()
                )
            
            if not job.blueprint_json:
                raise HTTPException(
                    status_code=400,
                    detail=ErrorResponse(
                        errorCode=ErrorCodes.JOB_NOT_FOUND,
                        message=f"Job {request.runId} has no stored blueprint to replay"
                    ).dict()
                )
            
            blueprint_json = job.blueprint_json
            original_prompt = job.prompt
            replay_source = f"Job {request.runId}"
            
        else:
            # Try as blueprint template ID
            try:
                template_id = int(request.runId)
                from app.models.sql import BlueprintTemplate
                template = db.query(BlueprintTemplate).filter_by(id=template_id, is_active="true").first()
                if not template:
                    raise HTTPException(
                        status_code=404,
                        detail=ErrorResponse(
                            errorCode=ErrorCodes.SCENARIO_NOT_FOUND,
                            message=f"Blueprint template with ID {template_id} not found or inactive"
                        ).dict()
                    )
                
                blueprint_json = template.blueprint_json
                original_prompt = template.scenario_name or template.name
                replay_source = f"Template '{template.name}'"
                
                # Increment template usage count
                template.usage_count += 1
                db.commit()
                
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=ErrorResponse(
                        errorCode=ErrorCodes.JOB_NOT_FOUND,
                        message=f"Invalid runId format: {request.runId}. Expected RUN-XXXXX or template ID"
                    ).dict()
                )
        
        # Validate blueprint schema before replay
        from app.models.blueprint import Blueprint
        try:
            blueprint = Blueprint(**blueprint_json)
            validation_result = blueprint.validate_schema_strict()
            
            if not validation_result["valid"]:
                errors = "; ".join(validation_result["errors"])
                raise HTTPException(
                    status_code=400,
                    detail=ErrorResponse(
                        errorCode="INVALID_BLUEPRINT",
                        message=f"Blueprint validation failed: {errors}",
                        suggestedAction="Blueprint may be from an older version. Please regenerate."
                    ).dict()
                )
            
            if validation_result["warnings"]:
                warnings = "; ".join(validation_result["warnings"])
                print(f"⚠️  Replay validation warnings: {warnings}")
                
        except Exception as e:
            if isinstance(e, HTTPException):
                raise
            raise HTTPException(
                status_code=400,
                detail=ErrorResponse(
                    errorCode="INVALID_BLUEPRINT",
                    message=f"Blueprint validation error: {str(e)}"
                ).dict()
            )
        
        # Replay using the stored blueprint
        executor = ExecutionService(db, sf_service)
        replay_prompt = f"Replay of {replay_source}: {original_prompt}"
        new_job = executor.create_job(blueprint_json, replay_prompt)
        
        background_tasks.add_task(executor.execute_job, new_job.id)
        
        new_run_id = f"RUN-{new_job.id:05d}"
        
        return CreateDataResponse(
            runId=new_run_id,
            status="PENDING",
            createdRecords={}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                errorCode="INTERNAL_ERROR",
                message=str(e)
            ).dict()
        )

@router.post("/cleanup")
async def cleanup_test_data(
    request: CleanupDataRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    sf_service: SalesforceService = Depends(get_salesforce_service),
    force: bool = False
):
    """
    Deletes test data created by a specific run or scenario.
    Supports TTL-based cleanup and forced cleanup.
    Matches Phase 4 API Contract: POST /api/v1/data/cleanup
    """
    try:
        if not sf_service.sf:
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    errorCode=ErrorCodes.AUTH_FAILED,
                    message="Salesforce not connected"
                ).dict()
            )
        
        # Extract job ID from runId
        try:
            job_id = int(request.runId.split("-")[-1])
        except:
            raise HTTPException(
                status_code=400,
                detail=ErrorResponse(
                    errorCode=ErrorCodes.JOB_NOT_FOUND,
                    message=f"Invalid runId format: {request.runId}"
                ).dict()
            )
        
        executor = ExecutionService(db, sf_service)
        
        # Check if job exists
        job = db.query(ExecutionJob).get(job_id)
        if not job:
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    errorCode=ErrorCodes.JOB_NOT_FOUND,
                    message=f"Job with runId {request.runId} not found"
                ).dict()
            )
        
        # If force=True, cleanup immediately; otherwise respect TTL
        background_tasks.add_task(executor.cleanup_job, job_id, force=force)
        
        return {
            "message": "Cleanup started" if force else "Cleanup scheduled",
            "runId": request.runId,
            "force": force
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                errorCode="INTERNAL_ERROR",
                message=str(e)
            ).dict()
        )

@router.post("/cleanup/expired")
async def cleanup_expired_data(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    sf_service: SalesforceService = Depends(get_salesforce_service)
):
    """
    Cleans up all expired jobs (past their TTL).
    This endpoint can be called by a scheduled task/cron job.
    """
    try:
        if not sf_service.sf:
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    errorCode=ErrorCodes.AUTH_FAILED,
                    message="Salesforce not connected"
                ).dict()
            )
        
        executor = ExecutionService(db, sf_service)
        
        # Run cleanup in background
        background_tasks.add_task(executor.cleanup_expired_jobs)
        
        return {"message": "Expired jobs cleanup started"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                errorCode="INTERNAL_ERROR",
                message=str(e)
            ).dict()
        )

@router.get("/scenarios")
async def list_scenarios():
    """
    Lists available scenarios (predefined and custom).
    Matches Phase 4 API Contract: GET /api/v1/scenarios
    """
    # For MVP, return hardcoded scenarios. In future, this should come from DB
    scenarios = [
        "CPQ Renewal – USD – Discount Approval",
        "New Business – Multi Currency",
        "Trial to Paid Conversion",
        "Account with Contacts and Opportunities",
        "Lead Conversion Flow"
    ]
    
    return {"scenarios": scenarios}

