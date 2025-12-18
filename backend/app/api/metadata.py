from fastapi import APIRouter, HTTPException, Header
from app.services.salesforce_service import SalesforceService
from typing import Optional

router = APIRouter()

@router.get("/objects/list")
def list_all_objects(
    x_sf_token: Optional[str] = Header(None, alias="X-SF-Token"),
    x_sf_instance: Optional[str] = Header(None, alias="X-SF-Instance")
):
    """
    Lists all available Salesforce objects in the org.
    """
    try:
        service = SalesforceService(access_token=x_sf_token, instance_url=x_sf_instance)
        data = service.list_objects()
        sobjects = [
            {"name": obj["name"], "label": obj["label"]} 
            for obj in data["sobjects"] 
            if obj["createable"] and obj["updateable"]
        ]
        return sorted(sobjects, key=lambda x: x["label"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{object_name}")
def get_metadata(
    object_name: str, 
    x_sf_token: Optional[str] = Header(None, alias="X-SF-Token"),
    x_sf_instance: Optional[str] = Header(None, alias="X-SF-Instance"),
    include_validation_rules: bool = False,
    include_picklist_dependencies: bool = False
):
    """
    Fetches schema for a given Salesforce object.
    If headers are missing, attempts JWT silent login.
    Optionally includes validation rules if include_validation_rules=true.
    Optionally includes picklist dependencies if include_picklist_dependencies=true.
    """
    try:
        service = SalesforceService(access_token=x_sf_token, instance_url=x_sf_instance)
        metadata = service.get_object_metadata(object_name)
        
        result = {
            "name": metadata["name"],
            "label": metadata["label"],
            "fields": [
                {
                    "name": f["name"],
                    "label": f["label"],
                    "type": f["type"],
                    "nillable": f["nillable"],
                    "picklistValues": f.get("picklistValues", []),
                    "controllerName": f.get("controllerName")  # Include controlling field info
                } for f in metadata["fields"]
            ]
        }
        
        # Optionally include validation rules
        if include_validation_rules:
            try:
                validation_rules = service.get_validation_rules(object_name)
                result["validationRules"] = validation_rules
            except Exception as e:
                # Don't fail if validation rules can't be fetched
                result["validationRules"] = []
                result["validationRulesError"] = str(e)
        
        # Optionally include picklist dependencies
        if include_picklist_dependencies:
            try:
                picklist_dependencies = service.get_picklist_dependencies(object_name)
                result["picklistDependencies"] = picklist_dependencies
            except Exception as e:
                # Don't fail if picklist dependencies can't be fetched
                result["picklistDependencies"] = {}
                result["picklistDependenciesError"] = str(e)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
