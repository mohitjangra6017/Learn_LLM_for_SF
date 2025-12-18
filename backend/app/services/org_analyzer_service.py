"""
Org Analyzer Service - For Blueprint Designer
Analyzes complete Salesforce org metadata
"""

from typing import Dict, Any, List, Optional
from app.services.salesforce_service import SalesforceService
from app.services.cache_service import cache
from datetime import datetime
import json


class OrgAnalyzerService:
    """
    Service for comprehensive Salesforce org analysis.
    Used by Blueprint Designer to show complete org metadata.
    """
    
    def __init__(self, sf_service: SalesforceService):
        self.sf = sf_service
    
    def analyze_complete_org(self, use_cache: bool = True) -> Dict[str, Any]:
        """
        Perform complete org analysis.
        Returns all objects, fields, flows, apex, triggers, etc.
        """
        if use_cache:
            cached = cache.get("org_complete_analysis")
            if cached:
                return cached
        
        analysis = {
            "timestamp": datetime.utcnow().isoformat(),
            "org_info": self.sf.get_instance_info(),
            "objects": self._analyze_objects(),
            "flows": self._analyze_flows(),
            "apex": self._analyze_apex(),
            "triggers": self._analyze_triggers(),
            "validation_rules": self._analyze_validation_rules(),
            "workflows": self._analyze_workflows(),
            "relationships": self._build_relationship_map(),
            "stats": {}
        }
        
        # Calculate stats
        analysis["stats"] = {
            "total_objects": len(analysis["objects"]),
            "total_custom_objects": sum(1 for o in analysis["objects"] if o.get("custom", False)),
            "total_standard_objects": sum(1 for o in analysis["objects"] if not o.get("custom", False)),
            "total_flows": len(analysis["flows"]),
            "total_apex_classes": len(analysis["apex"]["classes"]),
            "total_triggers": len(analysis["triggers"]),
            "total_validation_rules": sum(len(o.get("validation_rules", [])) for o in analysis["objects"])
        }
        
        # Cache for 1 hour
        cache.set("org_complete_analysis", analysis, ttl=3600)
        
        return analysis
    
    def _analyze_objects(self) -> List[Dict[str, Any]]:
        """Get all objects with their fields and properties."""
        try:
            describe = self.sf.list_objects()
            objects_list = []
            
            for obj in describe.get("sobjects", []):
                obj_name = obj.get("name")
                if not obj_name:
                    continue
                
                # Skip certain system objects
                if obj_name.endswith("__History") or obj_name.endswith("__Share"):
                    continue
                
                objects_list.append({
                    "name": obj_name,
                    "label": obj.get("label", obj_name),
                    "custom": obj.get("custom", False),
                    "createable": obj.get("createable", False),
                    "updateable": obj.get("updateable", False),
                    "deleteable": obj.get("deleteable", False),
                    "queryable": obj.get("queryable", False),
                    "searchable": obj.get("searchable", False),
                    "keyPrefix": obj.get("keyPrefix"),
                    "labelPlural": obj.get("labelPlural", obj.get("label"))
                })
            
            return sorted(objects_list, key=lambda x: (not x["custom"], x["label"]))
        except Exception as e:
            print(f"Error analyzing objects: {str(e)}")
            return []
    
    def _analyze_flows(self) -> List[Dict[str, Any]]:
        """Get all active flows."""
        try:
            base_url = self.sf.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            api_version = api_version_part.lstrip('v')
            
            import requests
            from urllib.parse import quote
            
            headers = {
                'Authorization': f'Bearer {self.sf.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            # Query FlowDefinition
            query = "SELECT Id, DeveloperName, Description, ActiveVersionId, ProcessType, TriggerType FROM FlowDefinition WHERE ActiveVersionId != null"
            flow_url = f"{base_instance}/services/data/v{api_version}/tooling/query/?q={quote(query)}"
            
            response = requests.get(flow_url, headers=headers)
            if response.status_code == 200:
                data = response.json()
                flows = []
                for record in data.get("records", []):
                    flows.append({
                        "id": record.get("Id"),
                        "name": record.get("DeveloperName"),
                        "description": record.get("Description"),
                        "type": record.get("ProcessType"),
                        "triggerType": record.get("TriggerType"),
                        "hasActiveVersion": record.get("ActiveVersionId") is not None
                    })
                return flows
            return []
        except Exception as e:
            print(f"Error analyzing flows: {str(e)}")
            return []
    
    def _analyze_apex(self) -> Dict[str, List[Dict]]:
        """Get all apex classes and their metadata."""
        try:
            base_url = self.sf.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            api_version = api_version_part.lstrip('v')
            
            import requests
            from urllib.parse import quote
            
            headers = {
                'Authorization': f'Bearer {self.sf.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            # Query ApexClass
            query = "SELECT Id, Name, ApiVersion, Status, IsValid FROM ApexClass"
            apex_url = f"{base_instance}/services/data/v{api_version}/tooling/query/?q={quote(query)}"
            
            response = requests.get(apex_url, headers=headers)
            classes = []
            if response.status_code == 200:
                data = response.json()
                for record in data.get("records", []):
                    classes.append({
                        "id": record.get("Id"),
                        "name": record.get("Name"),
                        "apiVersion": record.get("ApiVersion"),
                        "status": record.get("Status"),
                        "isValid": record.get("IsValid")
                    })
            
            return {"classes": classes}
        except Exception as e:
            print(f"Error analyzing apex: {str(e)}")
            return {"classes": []}
    
    def _analyze_triggers(self) -> List[Dict[str, Any]]:
        """Get all apex triggers."""
        try:
            base_url = self.sf.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            api_version = api_version_part.lstrip('v')
            
            import requests
            from urllib.parse import quote
            
            headers = {
                'Authorization': f'Bearer {self.sf.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            # Query ApexTrigger
            query = "SELECT Id, Name, TableEnumOrId, Status, ApiVersion FROM ApexTrigger WHERE Status = 'Active'"
            trigger_url = f"{base_instance}/services/data/v{api_version}/tooling/query/?q={quote(query)}"
            
            response = requests.get(trigger_url, headers=headers)
            triggers = []
            if response.status_code == 200:
                data = response.json()
                for record in data.get("records", []):
                    triggers.append({
                        "id": record.get("Id"),
                        "name": record.get("Name"),
                        "object": record.get("TableEnumOrId"),
                        "status": record.get("Status"),
                        "apiVersion": record.get("ApiVersion")
                    })
            
            return triggers
        except Exception as e:
            print(f"Error analyzing triggers: {str(e)}")
            return []
    
    def _analyze_validation_rules(self) -> Dict[str, List[Dict]]:
        """Get validation rules grouped by object."""
        # This would be fetched per object when user selects objects
        return {}
    
    def _analyze_workflows(self) -> List[Dict[str, Any]]:
        """Get workflow rules (legacy)."""
        # Workflow rules are being deprecated, focus on flows
        return []
    
    def _build_relationship_map(self) -> Dict[str, Any]:
        """Build a map of object relationships."""
        # This would use the relationship graph functionality
        return {}
    
    def get_object_details(self, object_name: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific object.
        Used when user selects an object in Blueprint Designer.
        """
        try:
            # Get full metadata
            metadata = self.sf.get_object_metadata(object_name)
            
            # Get validation rules
            validation_rules = self.sf.get_validation_rules(object_name)
            
            # Get picklist dependencies
            picklist_deps = self.sf.get_picklist_dependencies(object_name)
            
            # Get flows and triggers
            automation = self.sf.get_flows_and_triggers(object_name)
            
            # Organize fields by category
            fields_by_type = {}
            required_fields = []
            optional_fields = []
            relationship_fields = []
            
            for field in metadata.get("fields", []):
                field_type = field.get("type")
                field_name = field.get("name")
                is_createable = field.get("createable", True)
                is_nillable = field.get("nillable", True)
                is_default = field.get("defaultedOnCreate", False)
                
                if not is_createable:
                    continue
                
                field_info = {
                    "name": field_name,
                    "label": field.get("label", field_name),
                    "type": field_type,
                    "length": field.get("length"),
                    "required": not is_nillable and not is_default,
                    "defaultValue": field.get("defaultValue"),
                    "helpText": field.get("inlineHelpText")
                }
                
                # Add picklist values
                if field_type in ["picklist", "multipicklist"]:
                    field_info["picklistValues"] = [
                        pv.get("value") for pv in field.get("picklistValues", [])
                        if pv.get("active", True)
                    ]
                
                # Categorize
                if field_type == "reference":
                    field_info["referenceTo"] = field.get("referenceTo", [])
                    relationship_fields.append(field_info)
                elif not is_nillable and not is_default:
                    required_fields.append(field_info)
                else:
                    optional_fields.append(field_info)
                
                # Group by type
                if field_type not in fields_by_type:
                    fields_by_type[field_type] = []
                fields_by_type[field_type].append(field_info)
            
            return {
                "name": object_name,
                "label": metadata.get("label", object_name),
                "labelPlural": metadata.get("labelPlural"),
                "custom": metadata.get("custom", False),
                "createable": metadata.get("createable", False),
                "fieldCount": len(metadata.get("fields", [])),
                "fields": {
                    "required": required_fields,
                    "optional": optional_fields,
                    "relationships": relationship_fields,
                    "byType": fields_by_type
                },
                "validationRules": validation_rules,
                "picklistDependencies": picklist_deps,
                "automation": automation,
                "recordTypes": metadata.get("recordTypeInfos", [])
            }
        except Exception as e:
            raise Exception(f"Error getting object details: {str(e)}")

