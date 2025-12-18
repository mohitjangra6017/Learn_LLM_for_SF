from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
from datetime import datetime
import re

class SalesforceRecord(BaseModel):
    type: str = Field(..., description="Salesforce Object API Name (e.g., Account)")
    count: int = Field(1, ge=1, le=1000, description="Number of records to create (1-1000)")
    fields: Dict[str, Any] = Field(..., description="Key-value pairs for fields. Use Moustache syntax {{index}} or {{ObjectName.Id}} for relationships.")
    
    @validator('type')
    def validate_object_name(cls, v):
        """Validate object name format (alphanumeric, underscores, no spaces)"""
        if not re.match(r'^[A-Za-z][A-Za-z0-9_]*$', v):
            raise ValueError(f"Invalid object name format: {v}. Must start with letter and contain only alphanumeric characters and underscores.")
        return v
    
    @validator('fields')
    def validate_fields_not_empty(cls, v):
        """Ensure at least one field is provided"""
        if not v or len(v) == 0:
            raise ValueError("At least one field must be provided for each object")
        return v

class BlueprintMetadata(BaseModel):
    """Metadata section per Phase 5 schema"""
    blueprintId: Optional[str] = Field(None, description="Unique blueprint identifier")
    version: Optional[str] = Field("1.0", description="Blueprint version")
    createdBy: Optional[str] = Field("AI-DATA-BUILDER", description="Creator identifier")
    createdAt: Optional[str] = Field(None, description="ISO timestamp")
    salesforceOrgType: Optional[str] = Field(None, description="Org type (UAT, Production, etc.)")
    tags: Optional[List[str]] = Field(default_factory=list, description="Tags for categorization")

class BlueprintScenario(BaseModel):
    """Scenario section per Phase 5 schema"""
    name: str = Field(..., description="Scenario name")
    description: Optional[str] = Field(None, description="Scenario description")
    currency: Optional[str] = Field(None, description="Currency code")
    testType: Optional[str] = Field(None, description="Test type (Regression, Smoke, etc.)")
    negativeCase: Optional[bool] = Field(False, description="Whether this is a negative test case")

class Blueprint(BaseModel):
    """Main Blueprint model with enhanced validation per Phase 5 schema"""
    summary: str = Field(..., description="Human-readable summary of what this blueprint does")
    objects: List[SalesforceRecord] = Field(..., min_items=1, description="List of objects to create")
    execution_order: List[str] = Field(..., min_items=1, description="Order of object types to create (for dependency resolution)")
    
    # Phase 5 schema additions (optional for backward compatibility)
    metadata: Optional[BlueprintMetadata] = Field(None, description="Blueprint metadata")
    scenario: Optional[BlueprintScenario] = Field(None, description="Scenario information")
    
    @validator('execution_order')
    def validate_execution_order(cls, v, values):
        """Validate that execution_order matches object types"""
        if 'objects' in values:
            object_types = {obj.type for obj in values['objects']}
            execution_types = set(v)
            
            # Check that all execution_order types exist in objects
            missing = execution_types - object_types
            if missing:
                raise ValueError(f"execution_order contains object types not in objects: {missing}")
            
            # Check that all object types are in execution_order
            missing_in_order = object_types - execution_types
            if missing_in_order:
                raise ValueError(f"Objects found that are not in execution_order: {missing_in_order}")
        
        return v
    
    @validator('objects')
    def validate_object_relationships(cls, v):
        """Validate relationship syntax in fields"""
        for obj in v:
            for field_name, field_value in obj.fields.items():
                if isinstance(field_value, str):
                    # Check for relationship syntax: {{ObjectName.Id}}
                    matches = re.findall(r'\{\{([A-Za-z][A-Za-z0-9_]*)\.Id\}\}', field_value)
                    if matches:
                        # Verify referenced object exists
                        referenced_objects = {o.type for o in v}
                        for ref_obj in matches:
                            if ref_obj not in referenced_objects:
                                raise ValueError(f"Relationship reference '{ref_obj}' in field '{field_name}' does not match any object type in the blueprint")
        return v
    
    def validate_schema_strict(self) -> Dict[str, Any]:
        """
        Performs strict validation per Phase 5 schema requirements.
        Returns dict with validation results.
        """
        errors = []
        warnings = []
        
        # 1. Validate execution_order matches objects
        object_types = {obj.type for obj in self.objects}
        execution_types = set(self.execution_order)
        
        if execution_types != object_types:
            errors.append(f"execution_order types {execution_types} do not match object types {object_types}")
        
        # 2. Validate execution_order is not empty
        if not self.execution_order:
            errors.append("execution_order cannot be empty")
        
        # 3. Validate at least one object exists
        if not self.objects:
            errors.append("At least one object must be defined")
        
        # 4. Validate object counts are reasonable
        for obj in self.objects:
            if obj.count < 1:
                errors.append(f"Object {obj.type} has invalid count: {obj.count}")
            if obj.count > 1000:
                warnings.append(f"Object {obj.type} has large count: {obj.count}. Consider using Bulk API for large datasets.")
        
        # 5. Validate summary is not empty
        if not self.summary or len(self.summary.strip()) == 0:
            errors.append("summary cannot be empty")
        
        # 6. Validate field values are not all empty
        for obj in self.objects:
            non_empty_fields = {k: v for k, v in obj.fields.items() if v is not None and str(v).strip() != ''}
            if len(non_empty_fields) == 0:
                warnings.append(f"Object {obj.type} has no non-empty field values")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    class Config:
        schema_extra = {
            "example": {
                "summary": "Create 5 Leads in California",
                "objects": [
                    {
                        "type": "Lead",
                        "count": 5,
                        "fields": {
                            "FirstName": "TestLead_{{index}}",
                            "LastName": "AI_Generated",
                            "Company": "AI Tech {{index}}",
                            "State": "CA"
                        }
                    }
                ],
                "execution_order": ["Lead"]
            }
        }
