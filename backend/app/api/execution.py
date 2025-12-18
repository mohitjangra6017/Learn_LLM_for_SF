from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.salesforce_service import SalesforceService
from app.services.execution_service import ExecutionService
from app.models.blueprint import Blueprint
from app.core.config import settings
from typing import Dict, Any

router = APIRouter()

@router.post("/run")
def run_execution(
    payload: Dict[str, Any], 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Starts an asynchronous execution.
    Payload: {"blueprint": {...}, "prompt": "..."}
    Also supports replay: {"runId": "RUN-12345"} or {"templateId": 123}
    """
    try:
        # Check if this is a replay request
        run_id = payload.get("runId")
        template_id = payload.get("templateId")
        
        if run_id or template_id:
            # Replay functionality - handle inline
            from app.models.sql import ExecutionJob, BlueprintTemplate
            from app.services.salesforce_service import SalesforceService
            
            sf_service = SalesforceService()
            if not sf_service.sf:
                raise HTTPException(status_code=401, detail="Salesforce not connected")
            
            blueprint_json = None
            replay_source = None
            original_prompt = None
            
            if run_id and (run_id.startswith("RUN-") or run_id.startswith("run-")):
                # Replay from job
                try:
                    job_id = int(run_id.split("-")[-1])
                except:
                    raise HTTPException(status_code=400, detail=f"Invalid runId format: {run_id}")
                
                job = db.query(ExecutionJob).get(job_id)
                if not job or not job.blueprint_json:
                    raise HTTPException(status_code=404, detail=f"Job {run_id} not found or has no blueprint")
                
                blueprint_json = job.blueprint_json
                original_prompt = job.prompt
                replay_source = f"Job {run_id}"
            elif template_id:
                # Replay from template
                template = db.query(BlueprintTemplate).filter_by(id=template_id, is_active="true").first()
                if not template:
                    raise HTTPException(status_code=404, detail=f"Template {template_id} not found")
                
                blueprint_json = template.blueprint_json
                original_prompt = template.scenario_name or template.name
                replay_source = f"Template '{template.name}'"
                
                template.usage_count += 1
                db.commit()
            else:
                raise HTTPException(status_code=400, detail="Invalid replay request")
            
            # Validate and execute
            from app.models.blueprint import Blueprint
            blueprint = Blueprint(**blueprint_json)
            validation_result = blueprint.validate_schema_strict()
            
            if not validation_result["valid"]:
                errors = "; ".join(validation_result["errors"])
                raise HTTPException(status_code=400, detail=f"Blueprint validation failed: {errors}")
            
            executor = ExecutionService(db, sf_service)
            replay_prompt = f"Replay of {replay_source}: {original_prompt}"
            new_job = executor.create_job(blueprint_json, replay_prompt)
            background_tasks.add_task(executor.execute_job, new_job.id)
            
            return {"job_id": new_job.id, "runId": f"RUN-{new_job.id:05d}", "status": "PENDING"}
        
        # Normal execution
        blueprint = payload.get("blueprint")
        prompt = payload.get("prompt") or "UI Execution"
        
        if not blueprint:
            raise HTTPException(status_code=400, detail="Blueprint is required")
        
        sf_service = SalesforceService() 
        if not sf_service.sf:
             raise HTTPException(status_code=401, detail="Salesforce not connected")

        executor = ExecutionService(db, sf_service)
        job = executor.create_job(blueprint, prompt)
        background_tasks.add_task(executor.execute_job, job.id)
        
        return {"job_id": job.id, "runId": f"RUN-{job.id:05d}", "status": "PENDING"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db)):
    from app.models.sql import ExecutionJob
    from app.services.salesforce_service import SalesforceService
    
    # Get instance URL for building record links
    instance_url = None
    try:
        sf_service = SalesforceService()
        if sf_service.sf:
            # Extract instance URL from base_url
            base_url = sf_service.sf.base_url
            instance_url = base_url.split('/services/data')[0]
    except:
        pass
    
    jobs = db.query(ExecutionJob).order_by(ExecutionJob.created_at.desc()).all()
    return {
        "jobs": [{
            "id": j.id,
            "runId": f"RUN-{j.id:05d}",  # Add runId for replay
            "status": j.status,
            "prompt": j.prompt,
            "created_at": j.created_at,
            "completed_at": j.completed_at,
            "blueprint": j.blueprint_json, # Added for context
            "has_blueprint": j.blueprint_json is not None,  # Indicate if replayable
            "created_records": [
                {"type": r.object_type, "id": r.record_id} for r in j.created_records
            ]
        } for j in jobs],
        "instance_url": instance_url
    }

@router.delete("/jobs/{job_id}")
def delete_job_records(
    job_id: int, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Triggers cleanup for a job.
    """
    try:
        sf_service = SalesforceService()
        executor = ExecutionService(db, sf_service)
        
        # We can run this in background
        background_tasks.add_task(executor.cleanup_job, job_id)
        
        return {"message": "Cleanup started", "job_id": job_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{job_id}/status")
def get_status(job_id: int, db: Session = Depends(get_db)):
    from app.models.sql import ExecutionJob, JobLog
    
    job = db.query(ExecutionJob).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return {
        "id": job.id, 
        "status": job.status,
        "logs": [{"level": l.level, "message": l.message, "time": l.timestamp} for l in job.logs]
    }

@router.get("/{job_id}/logs")
def get_job_logs(job_id: int, db: Session = Depends(get_db)):
    from app.models.sql import JobLog
    logs = db.query(JobLog).filter_by(job_id=job_id).order_by(JobLog.timestamp.asc()).all()
    return [{"level": l.level, "message": l.message, "time": l.timestamp} for l in logs]

@router.post("/{job_id}/rollback")
def rollback_job(
    job_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Manually rolls back a job by deleting all created records.
    Useful when a job partially succeeded and you want to clean up.
    """
    try:
        from app.services.salesforce_service import SalesforceService
        from app.models.sql import ExecutionJob
        
        job = db.query(ExecutionJob).get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Check if job has any created records
        if not job.created_records:
            return {"message": "No records to rollback", "job_id": job_id}
        
        sf_service = SalesforceService()
        if not sf_service.sf:
            raise HTTPException(status_code=401, detail="Salesforce not connected")
        
        executor = ExecutionService(db, sf_service)
        
        # Run rollback in background
        background_tasks.add_task(executor.rollback_job, job_id)
        
        return {
            "message": "Rollback started",
            "job_id": job_id,
            "records_to_rollback": len(job.created_records)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
