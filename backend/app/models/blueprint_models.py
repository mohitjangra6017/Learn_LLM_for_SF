"""
Database models for Blueprint Designer feature
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class CustomBlueprint(Base):
    """
    Custom blueprints created by users in Blueprint Designer.
    Object-wise blueprint storage.
    """
    __tablename__ = "custom_blueprints"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)  # Blueprint name
    description = Column(Text, nullable=True)
    
    # Object-wise data
    primary_object = Column(String, index=True)  # Main object (Account, Contact, etc.)
    selected_objects = Column(JSON)  # List of selected objects
    
    # Blueprint definition
    object_configurations = Column(JSON)  # Detailed config per object
    # Format: {
    #   "Account": {
    #     "fields": ["Name", "Industry", "Type"],
    #     "required_fields": ["Name"],
    #     "count": 1,
    #     "relationships": [...]
    #   }
    # }
    
    # Metadata analysis
    flows = Column(JSON, nullable=True)  # Selected/detected flows
    apex_classes = Column(JSON, nullable=True)  # Related apex classes
    triggers = Column(JSON, nullable=True)  # Related triggers
    validation_rules = Column(JSON, nullable=True)  # Validation rules
    
    # Usage tracking
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)
    usage_count = Column(Integer, default=0)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_favorite = Column(Boolean, default=False)
    
    # Tags and categories
    tags = Column(JSON, nullable=True)  # ["regression", "smoke", "integration"]
    category = Column(String, nullable=True)  # "sales", "service", "marketing"
    
    # Relationships
    data_records = relationship("SFDataRecord", back_populates="blueprint")


class SFDataRecord(Base):
    """
    Created Salesforce data records for reuse.
    Stores actual created records with their details.
    """
    __tablename__ = "sf_data_records"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Blueprint reference
    blueprint_id = Column(Integer, ForeignKey("custom_blueprints.id"), nullable=True)
    blueprint = relationship("CustomBlueprint", back_populates="data_records")
    
    # Record identification
    feature_name = Column(String, index=True)  # "Login Test", "Create Opportunity Flow"
    description = Column(Text, nullable=True)
    
    # Salesforce data
    sf_records = Column(JSON)  # List of created SF records with IDs
    # Format: [
    #   {"object": "Account", "id": "001...", "name": "Test Account"},
    #   {"object": "Contact", "id": "003...", "name": "John Doe"}
    # ]
    
    # Execution details
    execution_job_id = Column(Integer, ForeignKey("execution_jobs.id"), nullable=True)
    prompt_used = Column(Text, nullable=True)  # Chat prompt that created this
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String, nullable=True)  # QA engineer name
    
    # Reuse tracking
    last_used_at = Column(DateTime, nullable=True)
    reuse_count = Column(Integer, default=0)
    
    # Status
    is_active = Column(Boolean, default=True)  # Still exists in SF
    is_locked = Column(Boolean, default=False)  # Prevent deletion
    
    # Test context
    test_case_name = Column(String, nullable=True)
    test_suite = Column(String, nullable=True)
    environment = Column(String, nullable=True)  # "QA", "UAT", "Staging"
    
    # Tags for searching
    tags = Column(JSON, nullable=True)  # ["regression", "smoke"]


class OrgMetadataCache(Base):
    """
    Cache for complete org metadata analysis.
    Used by Blueprint Designer.
    """
    __tablename__ = "org_metadata_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Org identification
    org_id = Column(String, index=True, unique=True)
    org_name = Column(String)
    instance_url = Column(String)
    
    # Complete metadata
    objects_metadata = Column(JSON)  # All objects with fields
    flows = Column(JSON)  # All flows
    apex_classes = Column(JSON)  # All apex classes
    apex_triggers = Column(JSON)  # All triggers
    validation_rules = Column(JSON)  # All validation rules
    workflows = Column(JSON)  # Workflow rules
    process_builders = Column(JSON)  # Process builders
    
    # Relationships map
    relationships_graph = Column(JSON)  # Object relationship graph
    
    # Cache metadata
    last_refreshed = Column(DateTime, default=datetime.utcnow)
    refresh_status = Column(String, default="complete")  # "in_progress", "complete", "failed"
    
    # Stats
    total_objects = Column(Integer, default=0)
    total_fields = Column(Integer, default=0)
    total_flows = Column(Integer, default=0)
    total_apex = Column(Integer, default=0)

