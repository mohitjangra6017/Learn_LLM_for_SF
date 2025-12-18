import sys
import os
import time

# Ensure we are in the backend directory context
# The script is in backend/verify_phase1.py, so we add current dir to sys.path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from app.core.database import SessionLocal
from app.services.salesforce_service import SalesforceService
from app.services.execution_service import ExecutionService
from app.models.sql import ExecutionJob, CreatedRecord

def verify_phase1():
    print("--- Starting Phase 1 Verification ---")
    db = SessionLocal()
    sf = SalesforceService()
    executor = ExecutionService(db, sf)

    try:
        # 1. Define a Multi-Object Relational Blueprint
        blueprint_data = {
            "summary": "Verification: Account + Contact",
            "objects": [
                {
                    "type": "Account",
                    "count": 1,
                    "fields": {
                        "Name": "VerifyPhase1_Account_{{index}}",
                        "Description": "Testing relational data"
                    }
                },
                {
                    "type": "Contact",
                    "count": 1,
                    "fields": {
                        "FirstName": "Verify",
                        "LastName": "Phase1_Contact_{{index}}",
                        "AccountId": "{{Account.Id}}"
                    }
                }
            ],
            "execution_order": ["Account", "Contact"]
        }

        # 2. Create and Execute Job
        print("Executing multi-object job...")
        job = executor.create_job(blueprint_data, "Verification Prompt")
        executor.execute_job(job.id)
        
        # Fresh job from DB
        db.refresh(job)
        print(f"Job Status: {job.status}")
        
        if job.status != "COMPLETED":
            print("Job failed, check logs.")
            return

        # 3. Verify Created Records
        records = db.query(CreatedRecord).filter_by(job_id=job.id).all()
        print(f"Created {len(records)} records in DB.")
        
        account_id = next((r.record_id for r in records if r.object_type == "Account"), None)
        contact_id = next((r.record_id for r in records if r.object_type == "Contact"), None)
        
        if not account_id or not contact_id:
            print("Failed to find both Account and Contact IDs.")
            return

        # 4. Verify Tagging and Relationships in Salesforce
        print("Verifying data in Salesforce...")
        acc_rec = sf.get_record("Account", account_id)
        con_rec = sf.get_record("Contact", contact_id)
        
        print(f"Contact AccountId: {con_rec.get('AccountId')}")
        print(f"Account Description: {acc_rec.get('Description')}")
        
        if con_rec.get('AccountId') == account_id:
            print("✅ Relationship correctly resolved.")
        else:
            print("❌ Relationship resolution failed.")

        if "(AI-Generated)" in acc_rec.get('Description', ''):
            print("✅ Tagging correctly applied to Account.")
        else:
            print("❌ Tagging failed on Account.")

        # 5. Test Cleanup
        print("Testing cleanup...")
        executor.cleanup_job(job.id)
        
        db.refresh(job)
        print(f"Final Job Status: {job.status}")
        
        if job.status == "CLEANED_UP":
            print("✅ Cleanup reported success.")
        else:
            print("❌ Cleanup status mismatch.")

        # Verify deletion in SF (should 404)
        try:
            sf.get_record("Account", account_id)
            print("❌ Account still exists in Salesforce!")
        except Exception:
            print("✅ Account deleted from Salesforce.")

    finally:
        db.close()

if __name__ == "__main__":
    verify_phase1()
