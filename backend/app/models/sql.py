from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime

class ExecutionJob(Base):
    __tablename__ = "execution_jobs"

    id = Column(Integer, primary_key=True, index=True)
    status = Column(String, default="PENDING") # PENDING, RUNNING, COMPLETED, FAILED, CLEANED_UP
    prompt = Column(Text)
    blueprint_json = Column(JSON) # Store the exact blueprint used
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    cleanup_at = Column(DateTime, nullable=True) # When cleanup should happen (TTL)
    auto_cleanup = Column(String, default="false") # Whether to auto-cleanup
    cleanup_tag = Column(String, nullable=True) # Tag for identifying records to cleanup
    
    logs = relationship("JobLog", back_populates="job")
    created_records = relationship("CreatedRecord", back_populates="job")

class CreatedRecord(Base):
    __tablename__ = "created_records"
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("execution_jobs.id"))
    object_type = Column(String, index=True)
    record_id = Column(String) # Salesforce ID
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("ExecutionJob", back_populates="created_records")

class JobLog(Base):
    __tablename__ = "job_logs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("execution_jobs.id"))
    level = Column(String) # INFO, ERROR, WARN
    message = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    job = relationship("ExecutionJob", back_populates="logs")

class DataTemplate(Base):
    __tablename__ = "data_templates"
    id = Column(Integer, primary_key=True, index=True)
    object_type = Column(String, index=True) # e.g. Account (for record templates)
    name = Column(String) # For user to identify
    data_json = Column(JSON) # The actual record data (for record templates)
    created_at = Column(DateTime, default=datetime.utcnow)

class BlueprintTemplate(Base):
    __tablename__ = "blueprint_templates"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True) # Template name (e.g., "CPQ Renewal - USD")
    description = Column(Text, nullable=True) # Template description
    blueprint_json = Column(JSON) # Complete blueprint JSON
    scenario_name = Column(String, nullable=True) # Scenario name
    tags = Column(JSON, default=list) # Tags for categorization
    version = Column(String, default="1.0") # Template version
    is_active = Column(String, default="true") # Active/inactive flag
    usage_count = Column(Integer, default=0) # Track how many times used
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
