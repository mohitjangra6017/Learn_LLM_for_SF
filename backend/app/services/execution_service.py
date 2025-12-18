from sqlalchemy.orm import Session
from app.models.sql import ExecutionJob, JobLog
from app.services.salesforce_service import SalesforceService
from app.services.ai_service import AIService
from app.models.blueprint import Blueprint
import json
import datetime
import re
import time

class ExecutionService:
    def __init__(self, db: Session, sf_service: SalesforceService):
        self.db = db
        self.sf = sf_service
        self.ai_service = AIService()
        self.max_retries = 3  # Maximum retry attempts with AI correction
        self.base_retry_delay = 1  # Base delay for exponential backoff (seconds)
        self.max_retry_delay = 30  # Maximum retry delay (seconds)
    
    def _exponential_backoff(self, attempt: int, base_delay: float = None, max_delay: float = None) -> float:
        """
        Calculate exponential backoff delay with jitter.
        Returns delay in seconds.
        """
        import random
        
        base = base_delay or self.base_retry_delay
        max_d = max_delay or self.max_retry_delay
        
        # Exponential backoff: base * 2^attempt
        delay = min(base * (2 ** attempt), max_d)
        
        # Add jitter (±25% randomness)
        jitter = delay * 0.25 * (random.random() * 2 - 1)
        
        return max(0.1, delay + jitter)
    
    def _should_retry(self, error: str, attempt: int) -> tuple:
        """
        Determine if an error is retryable and what strategy to use.
        Returns (should_retry: bool, retry_strategy: str, delay: float)
        """
        error_lower = error.lower()
        
        # Non-retryable errors
        non_retryable = [
            'invalid_field',
            'required_field_missing',
            'field_integrity_exception',
            'entity_is_deleted',
            'insufficient_access',
            'invalid_cross_reference_key',
            'duplicate_value',
            'malformed_id'
        ]
        
        for pattern in non_retryable:
            if pattern in error_lower:
                return False, 'none', 0
        
        # Retryable errors with specific strategies
        if 'request_limit_exceeded' in error_lower or 'too_many_requests' in error_lower:
            # Rate limiting - use longer delay
            return attempt < self.max_retries, 'rate_limit', self._exponential_backoff(attempt, 5, 60)
        
        if 'unable_to_lock_row' in error_lower or 'record_lock' in error_lower:
            # Row lock - short delay and retry
            return attempt < self.max_retries, 'lock', self._exponential_backoff(attempt, 0.5, 10)
        
        if 'server_unavailable' in error_lower or '503' in error_lower:
            # Server issues - moderate delay
            return attempt < self.max_retries, 'server', self._exponential_backoff(attempt, 2, 30)
        
        if 'connection' in error_lower or 'timeout' in error_lower:
            # Network issues - retry with increasing delay
            return attempt < self.max_retries, 'network', self._exponential_backoff(attempt, 1, 20)
        
        # Default: try AI correction if attempts remaining
        if attempt < self.max_retries:
            return True, 'ai_correction', self._exponential_backoff(attempt)
        
        return False, 'exhausted', 0

    def create_job(self, blueprint_data: dict, prompt: str, auto_cleanup_hours: int = None, cleanup_tag: str = None) -> ExecutionJob:
        """
        Creates a new Job record in PENDING state.
        Optionally schedules automatic cleanup.
        """
        from datetime import datetime, timedelta
        
        cleanup_at = None
        auto_cleanup = "false"
        
        if auto_cleanup_hours:
            cleanup_at = datetime.utcnow() + timedelta(hours=auto_cleanup_hours)
            auto_cleanup = "true"
        
        # Default cleanup tag from blueprint lifecycle section
        if not cleanup_tag and blueprint_data.get("lifecycle", {}).get("cleanupTag"):
            cleanup_tag = blueprint_data["lifecycle"]["cleanupTag"]
        
        # Default cleanup hours from blueprint lifecycle section
        if not auto_cleanup_hours and blueprint_data.get("lifecycle", {}).get("cleanupAfterHours"):
            cleanup_hours = blueprint_data["lifecycle"]["cleanupAfterHours"]
            cleanup_at = datetime.utcnow() + timedelta(hours=cleanup_hours)
            auto_cleanup = "true" if blueprint_data.get("lifecycle", {}).get("autoCleanup", False) else "false"
        
        job = ExecutionJob(
            status="PENDING",
            prompt=prompt,
            blueprint_json=blueprint_data,
            cleanup_at=cleanup_at,
            auto_cleanup=auto_cleanup,
            cleanup_tag=cleanup_tag or "AI_TEST_DATA"
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def execute_job(self, job_id: int, use_composite: bool = True, use_bulk_threshold: int = 200):
        """
        Main Execution Logic with Composite API and Bulk API support:
        - Automatically chooses API based on record count
        - Uses Composite API for small datasets (<200 records) - transactional safety
        - Uses Bulk API for large datasets (>=200 records) - better performance
        - Resolves cross-object dependencies (e.g. AccountId: {{Account.Id}})
        - Implements auto-retry with AI-based error correction
        - Stores created Salesforce IDs in CreatedRecord table
        """
        from app.core.database import SessionLocal
        from app.models.sql import CreatedRecord
        db = SessionLocal()
        try:
            job = db.query(ExecutionJob).get(job_id)
            if not job:
                return

            self.log_with_db(db, job, "INFO", f"Starting execution for Job #{job_id}")
            job.status = "RUNNING"
            db.commit()

            blueprint = job.blueprint_json
            objects = blueprint.get("objects", [])
            execution_order = blueprint.get("execution_order", [])

            # Calculate total record count
            total_records = sum(obj.get("count", 1) for obj in objects)
            
            # Map to store created IDs: { "Account": ["001..."], "Contact": ["003..."] }
            created_ids_map = {}

            # Choose execution method based on record count
            if total_records >= use_bulk_threshold:
                # Use Bulk API for large datasets
                self.log_with_db(db, job, "INFO", f"Using Bulk API for {total_records} records (threshold: {use_bulk_threshold})")
                self._execute_with_bulk(db, job, blueprint, objects, execution_order, created_ids_map)
            elif use_composite and len(execution_order) > 0:
                # Use Composite API for transactional safety (small datasets)
                self.log_with_db(db, job, "INFO", f"Using Composite API for {total_records} records")
                self._execute_with_composite(db, job, blueprint, objects, execution_order, created_ids_map)
            else:
                # Fallback to individual creates
                self.log_with_db(db, job, "INFO", f"Using individual API calls for {total_records} records")
                self._execute_individual(db, job, objects, execution_order, created_ids_map)

            job.status = "COMPLETED"
            job.completed_at = datetime.datetime.utcnow()
            self.log_with_db(db, job, "INFO", "Batch execution finished.")
            db.commit()

        except Exception as e:
            db.rollback()
            try:
                job = db.query(ExecutionJob).get(job_id)
                job.status = "FAILED"
                self.log_with_db(db, job, "ERROR", f"Critical: {str(e)}")
                
                # Check if rollback is enabled in blueprint
                blueprint = job.blueprint_json or {}
                execution_config = blueprint.get("execution", {})
                rollback_on_failure = execution_config.get("rollbackOnFailure", False)
                
                if rollback_on_failure:
                    self.log_with_db(db, job, "INFO", "Rollback on failure enabled. Cleaning up created records...")
                    self._rollback_created_records(db, job, created_ids_map)
                
                db.commit()
            except:
                pass
        finally:
            db.close()
    
    def _rollback_created_records(self, db, job, created_ids_map):
        """
        Rolls back (deletes) all records created during execution.
        Used when a job fails and rollback is enabled.
        """
        from app.models.sql import CreatedRecord
        
        if not created_ids_map:
            self.log_with_db(db, job, "INFO", "No records to rollback")
            return
        
        self.log_with_db(db, job, "INFO", f"Starting rollback for {sum(len(ids) for ids in created_ids_map.values())} records")
        
        # Delete in reverse order (children first, then parents)
        total_deleted = 0
        total_failed = 0
        
        # Get all object types in reverse execution order
        blueprint = job.blueprint_json or {}
        execution_order = blueprint.get("execution_order", [])
        reverse_order = list(reversed(execution_order))
        
        for obj_type in reverse_order:
            if obj_type not in created_ids_map:
                continue
            
            record_ids = created_ids_map[obj_type]
            self.log_with_db(db, job, "INFO", f"Rolling back {len(record_ids)} {obj_type} records")
            
            for record_id in record_ids:
                try:
                    if not self.sf.sf:
                        raise Exception("Salesforce connection not available")
                    
                    getattr(self.sf.sf, obj_type).delete(record_id)
                    total_deleted += 1
                    
                    # Remove from database
                    created_rec = db.query(CreatedRecord).filter_by(
                        job_id=job.id,
                        object_type=obj_type,
                        record_id=record_id
                    ).first()
                    if created_rec:
                        db.delete(created_rec)
                    
                except Exception as e:
                    total_failed += 1
                    error_msg = str(e)
                    # Check if already deleted
                    if "ENTITY_IS_DELETED" in error_msg or "not found" in error_msg.lower():
                        total_deleted += 1
                        total_failed -= 1
                        # Still remove from database
                        created_rec = db.query(CreatedRecord).filter_by(
                            job_id=job.id,
                            object_type=obj_type,
                            record_id=record_id
                        ).first()
                        if created_rec:
                            db.delete(created_rec)
                    else:
                        self.log_with_db(db, job, "WARN", f"Rollback failed for {obj_type} {record_id}: {error_msg}")
        
        db.commit()
        self.log_with_db(db, job, "INFO", f"Rollback completed. Deleted: {total_deleted}, Failed: {total_failed}")
    
    def rollback_job(self, job_id: int):
        """
        Manually rolls back a job by deleting all created records.
        """
        from app.core.database import SessionLocal
        from app.models.sql import CreatedRecord
        
        db = SessionLocal()
        try:
            job = db.query(ExecutionJob).get(job_id)
            if not job:
                self.log_with_db(db, None, "WARN", f"Job #{job_id} not found for rollback")
                return False
            
            # Get all created records for this job
            created_records = db.query(CreatedRecord).filter_by(job_id=job_id).all()
            
            if not created_records:
                self.log_with_db(db, job, "INFO", "No records to rollback")
                return True
            
            # Build created_ids_map from database
            created_ids_map = {}
            for rec in created_records:
                if rec.object_type not in created_ids_map:
                    created_ids_map[rec.object_type] = []
                created_ids_map[rec.object_type].append(rec.record_id)
            
            # Perform rollback
            self._rollback_created_records(db, job, created_ids_map)
            
            # Update job status
            job.status = "ROLLED_BACK"
            db.commit()
            
            return True
            
        except Exception as e:
            self.log_with_db(db, job, "ERROR", f"Rollback failed: {str(e)}")
            return False
        finally:
            db.close()

    def _execute_with_composite(self, db, job, blueprint, objects, execution_order, created_ids_map):
        """
        Execute using Composite API for transactional safety.
        Groups records by execution order and creates them in batches.
        Falls back to individual creates if Composite API is not available.
        """
        from app.models.sql import CreatedRecord
        
        # Get API version for Composite API
        try:
            base_url = self.sf.sf.base_url
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            # Remove 'v' prefix if it exists (to avoid double 'v')
            api_version = api_version_part.lstrip('v')
        except Exception as e:
            self.log_with_db(db, job, "WARN", f"Could not extract API version: {str(e)}, falling back to individual creates")
            self._execute_individual(db, job, objects, execution_order, created_ids_map)
            return
        
        # Build composite requests grouped by object type
        composite_requests = []
        reference_map = {}  # Maps referenceId to object type and index
        
        ref_counter = 1
        for obj_type in execution_order:
            obj_def = next((o for o in objects if o["type"] == obj_type), None)
            if not obj_def:
                self.log_with_db(db, job, "WARN", f"Object {obj_type} missing definition.")
                continue

            count = obj_def.get("count", 1)
            self.log_with_db(db, job, "INFO", f"Preparing {count} {obj_type} records for Composite API")

            for i in range(count):
                # Resolve templates and relationships
                record_data = self._resolve_templates(obj_def["fields"], i + 1)
                record_data = self._resolve_relationships(record_data, created_ids_map, i)
                record_data = self._apply_tagging(obj_type, record_data)
                
                # Filter out non-writable fields (compound fields, read-only fields)
                record_data = self._filter_writable_fields(obj_type, record_data)
                
                ref_id = f"ref{ref_counter}"
                reference_map[ref_id] = {"type": obj_type, "index": i}
                
                composite_requests.append({
                    "method": "POST",
                    "url": f"/services/data/v{api_version}/sobjects/{obj_type}/",
                    "referenceId": ref_id,
                    "body": record_data
                })
                ref_counter += 1

        if not composite_requests:
            self.log_with_db(db, job, "WARN", "No records to create")
            return

        # Execute Composite API call with retry logic
        success = False
        retry_count = 0
        
        while not success and retry_count < self.max_retries + 1:
            try:
                self.log_with_db(db, job, "INFO", f"Executing Composite API call (attempt {retry_count + 1})")
                result = self.sf.create_composite(composite_requests)
                
                # Process results
                if result.get("compositeResponse"):
                    all_success = True
                    failed_responses = []
                    
                    for resp in result["compositeResponse"]:
                        ref_id = resp.get("referenceId")
                        status_code = resp.get("httpStatusCode")
                        
                        if status_code == 201:  # Created
                            body = resp.get("body", {})
                            if isinstance(body, dict):
                                sf_id = body.get("id")
                            elif isinstance(body, list) and len(body) > 0:
                                sf_id = body[0].get("id")
                            else:
                                sf_id = None
                            
                            if sf_id:
                                ref_info = reference_map.get(ref_id)
                                if ref_info:
                                    obj_type = ref_info["type"]
                                    if obj_type not in created_ids_map:
                                        created_ids_map[obj_type] = []
                                    created_ids_map[obj_type].append(sf_id)
                                    
                                    # Store in DB
                                    db_rec = CreatedRecord(
                                        job_id=job.id,
                                        object_type=obj_type,
                                        record_id=sf_id
                                    )
                                    db.add(db_rec)
                                    self.log_with_db(db, job, "INFO", f"Success: Created {obj_type} {sf_id}")
                        else:
                            all_success = False
                            # Extract error message
                            body = resp.get("body", {})
                            if isinstance(body, list) and len(body) > 0:
                                error_msg = body[0].get("message", "Unknown error")
                            elif isinstance(body, dict):
                                error_msg = body.get("message", "Unknown error")
                            else:
                                error_msg = f"HTTP {status_code} error"
                            
                            self.log_with_db(db, job, "ERROR", f"Failed {ref_id}: {error_msg}")
                            failed_responses.append((ref_id, resp))
                    
                    # If there are failures and we can retry, attempt AI correction
                    if not all_success and retry_count < self.max_retries:
                        self.log_with_db(db, job, "INFO", f"Attempting AI-based error correction for {len(failed_responses)} failed records...")
                        corrected_any = False
                        for ref_id, resp in failed_responses:
                            corrected = self._correct_with_ai(db, job, blueprint, resp, ref_id, reference_map, composite_requests)
                            if corrected:
                                corrected_any = True
                        
                        if corrected_any:
                            # Retry with corrected requests
                            time.sleep(1)
                            continue
                    
                    if all_success:
                        success = True
                        db.commit()
                    else:
                        retry_count += 1
                        if retry_count <= self.max_retries:
                            time.sleep(1)  # Brief delay before retry
                else:
                    raise Exception("Invalid Composite API response")
                    
            except Exception as e:
                self.log_with_db(db, job, "ERROR", f"Composite API call failed: {str(e)}")
                retry_count += 1
                if retry_count <= self.max_retries:
                    # Attempt AI correction on exception
                    self.log_with_db(db, job, "INFO", f"Attempting AI-based error correction...")
                    try:
                        corrected = self._correct_blueprint_with_ai(db, job, blueprint, str(e))
                        if corrected:
                            # Rebuild composite requests with corrected blueprint
                            composite_requests = self._rebuild_composite_requests(corrected, execution_order, created_ids_map, api_version)
                            time.sleep(1)
                    except Exception as ai_error:
                        self.log_with_db(db, job, "WARN", f"AI correction failed: {str(ai_error)}")
                        time.sleep(1)

        if not success:
            # Fallback to individual creates if Composite API fails
            self.log_with_db(db, job, "WARN", "Composite API failed, falling back to individual creates")
            self._execute_individual(db, job, objects, execution_order, created_ids_map)

    def _execute_with_bulk(self, db, job, blueprint, objects, execution_order, created_ids_map):
        """
        Execute using Bulk API 2.0 for large datasets.
        Processes objects in execution order, using Bulk API for each object type.
        """
        from app.models.sql import CreatedRecord
        import time
        
        self.log_with_db(db, job, "INFO", "Starting Bulk API execution")
        
        # Process objects in execution order
        for obj_type in execution_order:
            obj_def = next((o for o in objects if o["type"] == obj_type), None)
            if not obj_def:
                self.log_with_db(db, job, "WARN", f"Object {obj_type} missing definition.")
                continue
            
            count = obj_def.get("count", 1)
            self.log_with_db(db, job, "INFO", f"Processing {count} {obj_type} records with Bulk API")
            
            # Prepare all records for this object type
            records_to_create = []
            for i in range(count):
                record_data = self._resolve_templates(obj_def["fields"], i + 1)
                record_data = self._resolve_relationships(record_data, created_ids_map, i)
                record_data = self._apply_tagging(obj_type, record_data)
                # Filter out non-writable fields
                record_data = self._filter_writable_fields(obj_type, record_data)
                records_to_create.append(record_data)
            
            if not records_to_create:
                self.log_with_db(db, job, "WARN", f"No records to create for {obj_type}")
                continue
            
            try:
                # Create records using Bulk API
                bulk_result = self.sf.create_bulk(obj_type, records_to_create)
                job_id_bulk = bulk_result["job_id"]
                
                self.log_with_db(db, job, "INFO", f"Bulk API job {job_id_bulk} created. Waiting for completion...")
                
                # Poll for job completion
                max_wait_time = 300  # 5 minutes max
                wait_interval = 2  # Check every 2 seconds
                elapsed_time = 0
                
                while elapsed_time < max_wait_time:
                    time.sleep(wait_interval)
                    elapsed_time += wait_interval
                    
                    status = self.sf.get_bulk_job_status(job_id_bulk)
                    job_state = status.get("state")
                    
                    if job_state in ["JobComplete", "Failed", "Aborted"]:
                        # Process results
                        results = status.get("results", {})
                        successful = results.get("successful", [])
                        failed = results.get("failed", [])
                        
                        # Store successful record IDs
                        for success_record in successful:
                            record_id = success_record.get("Id") or success_record.get("sf__Id")
                            if record_id:
                                if obj_type not in created_ids_map:
                                    created_ids_map[obj_type] = []
                                created_ids_map[obj_type].append(record_id)
                                
                                # Store in database
                                created_rec = CreatedRecord(
                                    job_id=job.id,
                                    object_type=obj_type,
                                    record_id=record_id
                                )
                                db.add(created_rec)
                        
                        # Log failures
                        if failed:
                            for fail_record in failed:
                                error_msg = fail_record.get("Error", "Unknown error")
                                self.log_with_db(db, job, "ERROR", f"Bulk API failed for {obj_type}: {error_msg}")
                        
                        success_count = len(successful)
                        failed_count = len(failed) if failed else 0
                        
                        self.log_with_db(db, job, "INFO", 
                            f"Bulk API job {job_id_bulk} completed. "
                            f"Success: {success_count}, Failed: {failed_count}")
                        
                        if failed_count > 0:
                            self.log_with_db(db, job, "WARN", 
                                f"{failed_count} {obj_type} records failed in Bulk API job")
                        
                        break
                    elif job_state == "InProgress":
                        processed = status.get("numberRecordsProcessed", 0)
                        self.log_with_db(db, job, "INFO", 
                            f"Bulk API job {job_id_bulk} in progress: {processed} records processed")
                
                if elapsed_time >= max_wait_time:
                    self.log_with_db(db, job, "ERROR", 
                        f"Bulk API job {job_id_bulk} timed out after {max_wait_time} seconds")
                    
            except Exception as e:
                error_msg = str(e)
                self.log_with_db(db, job, "ERROR", f"Bulk API failed for {obj_type}: {error_msg}")
                # Fallback to individual creates for this object type
                self.log_with_db(db, job, "INFO", f"Falling back to individual creates for {obj_type}")
                for record_data in records_to_create:
                    try:
                        created = getattr(self.sf.sf, obj_type).create(record_data)
                        record_id = created.get("id")
                        if record_id:
                            if obj_type not in created_ids_map:
                                created_ids_map[obj_type] = []
                            created_ids_map[obj_type].append(record_id)
                            created_rec = CreatedRecord(
                                job_id=job.id,
                                object_type=obj_type,
                                record_id=record_id
                            )
                            db.add(created_rec)
                    except Exception as e2:
                        self.log_with_db(db, job, "ERROR", f"Failed to create {obj_type} record: {str(e2)}")
            
            db.commit()

    def _execute_individual(self, db, job, objects, execution_order, created_ids_map):
        """
        Fallback execution using individual API calls (original logic).
        """
        from app.models.sql import CreatedRecord
        
        for obj_type in execution_order:
            obj_def = next((o for o in objects if o["type"] == obj_type), None)
            if not obj_def:
                self.log_with_db(db, job, "WARN", f"Object {obj_type} missing definition.")
                continue

            count = obj_def.get("count", 1)
            self.log_with_db(db, job, "INFO", f"Creating {count} {obj_type} records")

            if obj_type not in created_ids_map:
                created_ids_map[obj_type] = []

            for i in range(count):
                retry_count = 0
                success = False
                
                while not success and retry_count <= self.max_retries:
                    try:
                        # 1. Resolve Templates ({{index}})
                        record_data = self._resolve_templates(obj_def["fields"], i + 1)
                        
                        # 2. Resolve Relationships ({{Account.Id}})
                        record_data = self._resolve_relationships(record_data, created_ids_map, i)

                        # 3. Apply Tagging
                        record_data = self._apply_tagging(obj_type, record_data)
                        
                        # 4. Filter out non-writable fields
                        record_data = self._filter_writable_fields(obj_type, record_data)

                        # 5. Create in Salesforce
                        res = self.sf.sf.__getattr__(obj_type).create(record_data)
                        sf_id = res.get("id")
                        
                        if sf_id:
                            created_ids_map[obj_type].append(sf_id)
                            # Store in DB
                            db_rec = CreatedRecord(
                                job_id=job.id,
                                object_type=obj_type,
                                record_id=sf_id
                            )
                            db.add(db_rec)
                            self.log_with_db(db, job, "INFO", f"Success: Created {obj_type} {sf_id}")
                            success = True
                            db.commit()
                        
                    except Exception as e:
                        error_msg = str(e)
                        self.log_with_db(db, job, "ERROR", f"Failed {obj_type} #{i+1} (attempt {retry_count + 1}): {error_msg}")
                        
                        if retry_count < self.max_retries:
                            # Attempt AI correction
                            try:
                                corrected_data = self._correct_record_with_ai(db, job, obj_type, record_data, error_msg)
                                if corrected_data:
                                    record_data = corrected_data
                                    retry_count += 1
                                    time.sleep(1)
                                    continue
                            except Exception as ai_error:
                                self.log_with_db(db, job, "WARN", f"AI correction failed: {str(ai_error)}")
                        
                        retry_count += 1
                        if retry_count > self.max_retries:
                            self.log_with_db(db, job, "ERROR", f"Failed {obj_type} #{i+1} after {self.max_retries + 1} attempts")
                        else:
                            time.sleep(1)

    def cleanup_job(self, job_id: int, force: bool = False):
        """
        Deletes all records created by a specific job from Salesforce.
        Supports TTL-based cleanup and tagging.
        """
        from app.core.database import SessionLocal
        from app.models.sql import CreatedRecord
        from datetime import datetime, timezone
        
        db = SessionLocal()
        try:
            job = db.query(ExecutionJob).get(job_id)
            if not job:
                self.log_with_db(db, None, "WARN", f"Job #{job_id} not found for cleanup")
                return
            
            # Check if cleanup is due (TTL check)
            if not force and job.cleanup_at:
                if datetime.now(timezone.utc) < job.cleanup_at.replace(tzinfo=timezone.utc):
                    self.log_with_db(db, job, "INFO", f"Cleanup not due yet for Job #{job_id}. Scheduled for {job.cleanup_at}")
                    return

            self.log_with_db(db, job, "INFO", f"Starting cleanup for Job #{job_id}")
            records = db.query(CreatedRecord).filter_by(job_id=job_id).all()
            
            deleted_count = 0
            failed_count = 0
            
            # Delete in reverse order of execution order if available (children first)
            if job.blueprint_json and "execution_order" in job.blueprint_json:
                execution_order = job.blueprint_json.get("execution_order", [])
                # Reverse the order for cleanup (delete children first)
                type_order = {obj_type: idx for idx, obj_type in enumerate(reversed(execution_order))}
                records.sort(key=lambda r: type_order.get(r.object_type, 999))
            else:
                # Fallback: reverse order of creation
                records = list(reversed(records))
            
            for rec in records:
                try:
                    if not self.sf.sf:
                        raise Exception("Salesforce connection not available")
                    
                    self.sf.sf.__getattr__(rec.object_type).delete(rec.record_id)
                    deleted_count += 1
                    self.log_with_db(db, job, "INFO", f"Deleted {rec.object_type} {rec.record_id}")
                except Exception as e:
                    failed_count += 1
                    error_msg = str(e)
                    # Check if record was already deleted
                    if "ENTITY_IS_DELETED" in error_msg or "not found" in error_msg.lower():
                        self.log_with_db(db, job, "INFO", f"{rec.object_type} {rec.record_id} already deleted")
                        deleted_count += 1
                        failed_count -= 1
                    else:
                        self.log_with_db(db, job, "WARN", f"Failed cleanup for {rec.object_type} {rec.record_id}: {error_msg}")

            job.status = "CLEANED_UP"
            if not job.completed_at:
                job.completed_at = datetime.utcnow()
            self.log_with_db(db, job, "INFO", f"Cleanup finished. Deleted: {deleted_count}, Failed: {failed_count}")
            db.commit()

        except Exception as e:
            if 'job' in locals():
                self.log_with_db(db, job, "ERROR", f"Cleanup critical error: {str(e)}")
            else:
                print(f"Cleanup error for job {job_id}: {str(e)}")
        finally:
            db.close()
    
    def schedule_cleanup(self, job_id: int, hours: int = 24, tag: str = None):
        """
        Schedules automatic cleanup for a job after specified hours (TTL).
        """
        from app.core.database import SessionLocal
        from datetime import datetime, timedelta
        
        db = SessionLocal()
        try:
            job = db.query(ExecutionJob).get(job_id)
            if not job:
                return False
            
            cleanup_time = datetime.utcnow() + timedelta(hours=hours)
            job.cleanup_at = cleanup_time
            job.auto_cleanup = "true"
            if tag:
                job.cleanup_tag = tag
            
            db.commit()
            self.log_with_db(db, job, "INFO", f"Cleanup scheduled for {cleanup_time} (TTL: {hours} hours)")
            return True
        except Exception as e:
            print(f"Failed to schedule cleanup: {str(e)}")
            return False
        finally:
            db.close()
    
    def cleanup_expired_jobs(self):
        """
        Cleans up all jobs that have passed their TTL (cleanup_at time).
        This should be called by a scheduled task/cron job.
        """
        from app.core.database import SessionLocal
        from datetime import datetime, timezone
        
        db = SessionLocal()
        try:
            now = datetime.now(timezone.utc)
            
            # Find jobs that need cleanup
            expired_jobs = db.query(ExecutionJob).filter(
                ExecutionJob.auto_cleanup == "true",
                ExecutionJob.status != "CLEANED_UP",
                ExecutionJob.cleanup_at.isnot(None),
                ExecutionJob.cleanup_at <= now.replace(tzinfo=None)
            ).all()
            
            cleaned_count = 0
            for job in expired_jobs:
                try:
                    self.cleanup_job(job.id, force=True)
                    cleaned_count += 1
                except Exception as e:
                    print(f"Failed to cleanup expired job {job.id}: {str(e)}")
            
            return cleaned_count
        except Exception as e:
            print(f"Error in cleanup_expired_jobs: {str(e)}")
            return 0
        finally:
            db.close()

    def _filter_writable_fields(self, obj_type: str, record_data: dict) -> dict:
        """
        Filters out non-writable fields before sending to Salesforce.
        Removes compound address fields and other read-only fields.
        """
        # Fields that are typically not writable or need special handling
        non_writable_fields = {
            'BillingAddress',  # Compound field - use BillingStreet, BillingCity, etc.
            'ShippingAddress',  # Compound field - use ShippingStreet, ShippingCity, etc.
            'MailingAddress',  # Compound field - use MailingStreet, MailingCity, etc.
            'OtherAddress',  # Compound field - use OtherStreet, OtherCity, etc.
            'Id',  # System field
            'CreatedDate',  # System field
            'LastModifiedDate',  # System field
            'SystemModstamp',  # System field
            'CreatedById',  # System field
            'LastModifiedById',  # System field
        }
        
        # Filter out non-writable fields
        filtered = {k: v for k, v in record_data.items() if k not in non_writable_fields}
        
        # Also check if we have metadata and filter based on field permissions
        try:
            metadata = self.sf.get_object_metadata(obj_type)
            if metadata and metadata.get('fields'):
                field_map = {f['name']: f for f in metadata['fields']}
                # Remove fields that are not createable
                filtered = {
                    k: v for k, v in filtered.items()
                    if k in field_map and field_map[k].get('createable', False)
                }
        except:
            # If metadata fetch fails, just use the basic filtering
            pass
        
        return filtered

    def _apply_tagging(self, obj_type: str, record_data: dict) -> dict:
        """
        Appends " (AI-Generated)" to common descriptive fields.
        """
        tag = " (AI-Generated)"
        fields_to_tag = ["Description", "Subject", "Name"] # Name might be risky for some objects but good for Account/Lead
        
        for field in fields_to_tag:
            if field in record_data and isinstance(record_data[field], str):
                if tag not in record_data[field]:
                    record_data[field] += tag
        return record_data

    def _resolve_relationships(self, fields: dict, created_ids_map: dict, index: int) -> dict:
        """
        Replaces {{Object.Id}} with the real ID created in previous steps.
        If multiple records were created for that object, it picks the one at 'index'.
        """
        resolved = {}
        for k, v in fields.items():
            if isinstance(v, str) and "{{" in v and ".Id}}" in v:
                # Extract object name from {{Account.Id}}
                match = re.search(r"\{\{(.*?)\.Id\}\}", v)
                if match:
                    ref_obj = match.group(1)
                    if ref_obj in created_ids_map and len(created_ids_map[ref_obj]) > 0:
                        # Pick the ID. Use index-matched or first if index out of bounds
                        ref_ids = created_ids_map[ref_obj]
                        ref_id = ref_ids[index] if index < len(ref_ids) else ref_ids[0]
                        resolved[k] = ref_id
                        continue
            resolved[k] = v
        return resolved

    def _resolve_templates(self, fields: dict, index: int) -> dict:
        """
        Replaces {{index}} with actual number.
        """
        resolved = {}
        for k, v in fields.items():
            if isinstance(v, str):
                resolved[k] = v.replace("{{index}}", str(index))
            else:
                resolved[k] = v
        return resolved

    def _correct_with_ai(self, db, job, blueprint, error_response, ref_id, reference_map, composite_requests):
        """
        Attempts to correct a single failed record using AI error diagnosis.
        Returns corrected composite requests or None if correction fails.
        """
        try:
            error_body = error_response.get("body", [{}])
            if isinstance(error_body, list) and len(error_body) > 0:
                error_msg = str(error_body[0].get("message", "Unknown error"))
            else:
                error_msg = str(error_body.get("message", "Unknown error"))
            
            ref_info = reference_map.get(ref_id)
            if not ref_info:
                return None
            
            obj_type = ref_info["type"]
            failed_request = next((r for r in composite_requests if r["referenceId"] == ref_id), None)
            if not failed_request:
                return None
            
            # Get object metadata for context
            try:
                metadata = self.sf.get_object_metadata(obj_type)
            except:
                metadata = {}
            
            # Use AI to correct
            corrected_data = self.ai_service.correct_data_error(
                obj_type, failed_request["body"], error_msg, metadata
            )
            
            if corrected_data:
                # Merge corrected fields with original (preserve non-corrected fields)
                merged_data = {**failed_request["body"], **corrected_data}
                failed_request["body"] = merged_data
                self.log_with_db(db, job, "INFO", f"AI corrected {obj_type} record based on error: {error_msg}")
                return composite_requests
            
            return None
        except Exception as e:
            self.log_with_db(db, job, "WARN", f"AI correction attempt failed: {str(e)}")
            return None

    def _correct_blueprint_with_ai(self, db, job, blueprint, error_msg):
        """
        Attempts to correct the entire blueprint using AI error diagnosis.
        Returns corrected blueprint or None.
        """
        try:
            # Get metadata for all objects in blueprint
            objects = blueprint.get("objects", [])
            metadatas = []
            for obj in objects:
                try:
                    metadata = self.sf.get_object_metadata(obj["type"])
                    metadatas.append(metadata)
                except:
                    pass
            
            # Build error correction prompt
            correction_prompt = f"""
            A Salesforce data creation error occurred.
            
            Error Message: {error_msg}
            
            Original Blueprint:
            {json.dumps(blueprint, indent=2)}
            
            Instructions:
            - Identify the root cause of the error
            - Modify only the minimum required fields to fix the issue
            - Preserve schema structure and relationships
            - Ensure all validation rules are satisfied
            - Return the corrected blueprint JSON only
            """
            
            # Use AI to correct
            corrected = self.ai_service.generate_blueprint(correction_prompt, metadatas if metadatas else {})
            
            if corrected:
                self.log_with_db(db, job, "INFO", f"AI corrected blueprint based on error: {error_msg}")
                return corrected
            
            return None
        except Exception as e:
            self.log_with_db(db, job, "WARN", f"Blueprint AI correction failed: {str(e)}")
            return None

    def _correct_record_with_ai(self, db, job, obj_type, record_data, error_msg):
        """
        Attempts to correct a single record using AI error diagnosis.
        Returns corrected record data or None.
        """
        try:
            # Get object metadata
            try:
                metadata = self.sf.get_object_metadata(obj_type)
            except:
                metadata = {}
            
            # Use AI to correct
            corrected = self.ai_service.correct_data_error(obj_type, record_data, error_msg, metadata)
            
            if corrected:
                # Merge corrected fields with original
                merged = {**record_data, **corrected}
                self.log_with_db(db, job, "INFO", f"AI corrected {obj_type} record based on error: {error_msg}")
                return merged
            
            return None
        except Exception as e:
            self.log_with_db(db, job, "WARN", f"Record AI correction failed: {str(e)}")
            return None


    def _rebuild_composite_requests(self, blueprint, execution_order, created_ids_map, api_version):
        """
        Rebuilds composite requests from a corrected blueprint.
        """
        composite_requests = []
        reference_map = {}
        ref_counter = 1
        
        objects = blueprint.get("objects", [])
        
        for obj_type in execution_order:
            obj_def = next((o for o in objects if o["type"] == obj_type), None)
            if not obj_def:
                continue

            count = obj_def.get("count", 1)
            for i in range(count):
                record_data = self._resolve_templates(obj_def["fields"], i + 1)
                record_data = self._resolve_relationships(record_data, created_ids_map, i)
                record_data = self._apply_tagging(obj_type, record_data)
                # Filter out non-writable fields before sending
                record_data = self._filter_writable_fields(obj_type, record_data)
                
                ref_id = f"ref{ref_counter}"
                reference_map[ref_id] = {"type": obj_type, "index": i}
                
                composite_requests.append({
                    "method": "POST",
                    "url": f"/services/data/v{api_version}/sobjects/{obj_type}/",
                    "referenceId": ref_id,
                    "body": record_data
                })
                ref_counter += 1
        
        return composite_requests

    def log_with_db(self, db, job, level, message):
        from app.models.sql import JobLog
        log_entry = JobLog(job_id=job.id, level=level, message=message)
        db.add(log_entry)
        db.commit()
