from simple_salesforce import Salesforce
import jwt
import time
import requests
import os
import json
from app.core.config import settings

class SalesforceService:
    def __init__(self, access_token: str = None, instance_url: str = None):
        """
        Initialize Salesforce connection. 
        If access_token is provided, use it (Web Flow).
        If not, try JWT Flow using environment settings.
        """
        self.sf = None
        
        if access_token and instance_url:
            # simple-salesforce expects full URL with scheme
            if not instance_url.startswith("http"):
                instance_url = "https://" + instance_url
            self.sf = Salesforce(instance_url=instance_url, session_id=access_token)
        else:
            # Attempt JWT Login
            self.login_with_jwt()

    def login_with_jwt(self):
        try:
            private_key_path = settings.SF_PRIVATE_KEY_PATH
            if not os.path.exists(private_key_path):
                raise Exception(f"Private key not found at {private_key_path}")

            with open(private_key_path, 'r') as f:
                private_key = f.read()

            payload = {
                'iss': settings.SF_CLIENT_ID,
                'sub': settings.SF_USERNAME,
                'aud': settings.SF_LOGIN_URL, # https://test.salesforce.com or https://login.salesforce.com
                'exp': int(time.time()) + 300
            }

            encoded_token = jwt.encode(payload, private_key, algorithm='RS256')

            response = requests.post(
                f"{settings.SF_LOGIN_URL}/services/oauth2/token",
                data={
                    'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer',
                    'assertion': encoded_token
                }
            )
            response.raise_for_status()
            data = response.json()
            
            self.sf = Salesforce(instance_url=data['instance_url'], session_id=data['access_token'])
            print("Successfully authenticated via JWT")

        except Exception as e:
            raise Exception(f"JWT Authentication failed: {str(e)}")

    def get_object_metadata(self, object_name: str):
        """
        Fetches the Describe result for a specific object.
        """
        if not self.sf:
             raise Exception("Salesforce client not initialized")

        try:
            # .describe() returns the metadata (fields, relationships, permissions)
            metadata = getattr(self.sf, object_name).describe()
            return metadata
        except Exception as e:
            raise Exception(f"Failed to fetch metadata for {object_name}: {str(e)}")

    def list_objects(self):
        """
        Lists all available global objects.
        """
        if not self.sf:
             raise Exception("Salesforce client not initialized")
             
        try:
            return self.sf.describe()
        except Exception as e:
            raise Exception(f"Failed to list objects: {str(e)}")

    def get_record(self, object_name: str, record_id: str):
        """
        Fetches a single record with all its fields.
        """
        if not self.sf:
             raise Exception("Salesforce client not initialized")
             
        try:
            return getattr(self.sf, object_name).get(record_id)
        except Exception as e:
            raise Exception(f"Failed to fetch record {record_id} from {object_name}: {str(e)}")

    def get_validation_rules(self, object_name: str):
        """
        Fetches validation rules for a specific object using Tooling API.
        Returns list of validation rules with their error messages and formulas.
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        try:
            from urllib.parse import quote
            
            # Use Tooling API to query ValidationRule
            query = f"SELECT Id, FullName, Metadata FROM ValidationRule WHERE EntityDefinition.QualifiedApiName = '{object_name}'"
            
            # Construct Tooling API URL
            base_url = self.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version = base_url.split('/services/data/')[-1].split('/')[0]
            
            tooling_url = f"{base_instance}/services/data/v{api_version}/tooling/query/?q={quote(query)}"
            
            headers = {
                'Authorization': f'Bearer {self.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(tooling_url, headers=headers)
            response.raise_for_status()
            result = response.json()
            
            validation_rules = []
            for record in result.get('records', []):
                metadata = record.get('Metadata', {})
                validation_rules.append({
                    'id': record.get('Id'),
                    'fullName': record.get('FullName'),
                    'errorMessage': metadata.get('errorMessage', '') if isinstance(metadata, dict) else '',
                    'errorConditionFormula': metadata.get('errorConditionFormula', '') if isinstance(metadata, dict) else '',
                    'active': metadata.get('active', True) if isinstance(metadata, dict) else True
                })
            
            return validation_rules
        except Exception as e:
            # If Tooling API fails, return empty list (graceful degradation)
            print(f"Warning: Could not fetch validation rules for {object_name}: {str(e)}")
            return []

    def create_composite(self, records: list):
        """
        Creates multiple records using Composite API for transactional safety.
        records: List of dicts with format: [{"method": "POST", "url": "/services/data/v57.0/sobjects/Account/", "referenceId": "ref1", "body": {...}}]
        Returns the composite response.
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        try:
            # Get API version from base_url (format: https://instance.salesforce.com/services/data/v57.0/sobjects/)
            base_url = self.sf.base_url
            # Extract base instance URL
            base_instance = base_url.split('/services/data')[0]
            # Extract API version - remove 'v' prefix if present
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            # Remove 'v' prefix if it exists (to avoid double 'v')
            api_version = api_version_part.lstrip('v')
            
            composite_url = f"{base_instance}/services/data/v{api_version}/composite/sobjects"
            
            # Debug logging
            print(f"DEBUG: Composite API URL: {composite_url}")
            print(f"DEBUG: Base URL: {base_url}")
            print(f"DEBUG: API Version extracted: {api_version}")
            
            headers = {
                'Authorization': f'Bearer {self.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'allOrNone': True,  # Transactional - all succeed or all fail
                'compositeRequest': records
            }
            
            response = requests.post(composite_url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise Exception(f"Composite API call failed: {str(e)}")

    def get_instance_info(self):
        """
        Gets information about the Salesforce instance (org type, API version, etc.)
        Enhanced for Task #35: Environment Detection
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        try:
            # Query Organization object to detect sandbox type
            query = "SELECT Id, IsSandbox, OrganizationType, InstanceName, Name FROM Organization LIMIT 1"
            result = self.sf.query(query)
            
            org_info = {
                'isSandbox': False,
                'organizationType': 'Unknown',
                'instanceName': '',
                'orgName': '',
                'apiVersion': self.sf.base_url.split('/services/data/')[-1].split('/')[0],
                'sandboxType': None,
                'environment': 'Production',
                'recommendations': []
            }
            
            if result.get('records'):
                org = result['records'][0]
                org_info['isSandbox'] = org.get('IsSandbox', False)
                org_info['organizationType'] = org.get('OrganizationType', '')
                org_info['instanceName'] = org.get('InstanceName', '')
                org_info['orgName'] = org.get('Name', '')
                
                # Detect sandbox type
                if org_info['isSandbox']:
                    instance_url = self.sf.base_url.lower()
                    
                    if 'scratch' in instance_url or 'cs' in org_info['instanceName'].lower():
                        org_info['sandboxType'] = 'Scratch'
                        org_info['environment'] = 'Scratch Org'
                        org_info['recommendations'] = [
                            'Scratch orgs have limited data storage',
                            'Auto-cleanup recommended within 24 hours',
                            'Bulk API may have lower limits'
                        ]
                    elif '--dev' in instance_url or 'developer' in org_info['organizationType'].lower():
                        org_info['sandboxType'] = 'Developer'
                        org_info['environment'] = 'Developer Sandbox'
                        org_info['recommendations'] = [
                            'Developer sandboxes have 200MB data storage',
                            'Good for small-scale testing',
                            'Consider using Composite API for transactions'
                        ]
                    elif '--uat' in instance_url or '--qa' in instance_url:
                        org_info['sandboxType'] = 'Partial'
                        org_info['environment'] = 'Partial Copy Sandbox'
                        org_info['recommendations'] = [
                            'Partial sandboxes have 5GB data storage',
                            'Some production data may exist',
                            'Use cleanup tags to identify test data'
                        ]
                    elif '--full' in instance_url:
                        org_info['sandboxType'] = 'Full'
                        org_info['environment'] = 'Full Copy Sandbox'
                        org_info['recommendations'] = [
                            'Full sandboxes mirror production storage',
                            'Be careful with data volumes',
                            'Recommended for load testing'
                        ]
                    else:
                        org_info['sandboxType'] = 'Unknown'
                        org_info['environment'] = 'Sandbox (Type Unknown)'
                        org_info['recommendations'] = [
                            'Could not detect sandbox type',
                            'Check org settings for details'
                        ]
                else:
                    org_info['environment'] = 'Production'
                    org_info['recommendations'] = [
                        '⚠️ WARNING: This is a PRODUCTION org',
                        'Use extreme caution when creating test data',
                        'Always use cleanup tags',
                        'Set short TTL for auto-cleanup'
                    ]
            
            return org_info
        except Exception as e:
            print(f"Warning: Could not fetch org info: {str(e)}")
            return {
                'error': str(e),
                'isSandbox': None,
                'environment': 'Unknown'
            }

    def create_bulk(self, object_name: str, records: list, batch_size: int = 10000):
        """
        Creates multiple records using Bulk API 2.0 for large datasets.
        This is more efficient than Composite API for large record counts (>200 records).
        
        Args:
            object_name: Salesforce object API name (e.g., "Account")
            records: List of record dictionaries to create
            batch_size: Maximum records per batch (default 10000, max 10000)
        
        Returns:
            Dict with job_id, batch_id, and status
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        if not records:
            raise Exception("No records provided for bulk creation")
        
        try:
            # Get API version
            base_url = self.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            api_version = api_version_part.lstrip('v')
            
            headers = {
                'Authorization': f'Bearer {self.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            # Step 1: Create Bulk API 2.0 job
            job_url = f"{base_instance}/services/data/v{api_version}/jobs/ingest"
            job_payload = {
                "object": object_name,
                "operation": "insert",
                "contentType": "JSON",
                "lineEnding": "LF"
            }
            
            job_response = requests.post(job_url, headers=headers, json=job_payload)
            job_response.raise_for_status()
            job_data = job_response.json()
            job_id = job_data['id']
            
            print(f"DEBUG: Created Bulk API job {job_id} for {object_name}")
            
            # Step 2: Upload data in batches
            batch_size = min(batch_size, 10000)  # Salesforce limit
            total_batches = (len(records) + batch_size - 1) // batch_size
            batch_ids = []
            
            for batch_num in range(total_batches):
                start_idx = batch_num * batch_size
                end_idx = min(start_idx + batch_size, len(records))
                batch_records = records[start_idx:end_idx]
                
                # Convert records to JSON lines format (NDJSON)
                json_lines = '\n'.join([json.dumps(record) for record in batch_records])
                
                # Upload batch
                batch_url = f"{base_instance}/services/data/v{api_version}/jobs/ingest/{job_id}/batches"
                batch_headers = {
                    'Authorization': f'Bearer {self.sf.session_id}',
                    'Content-Type': 'application/json'
                }
                
                batch_response = requests.put(batch_url, headers=batch_headers, data=json_lines)
                batch_response.raise_for_status()
                batch_data = batch_response.json()
                batch_ids.append(batch_data.get('id', f'batch_{batch_num}'))
                
                print(f"DEBUG: Uploaded batch {batch_num + 1}/{total_batches} ({len(batch_records)} records)")
            
            # Step 3: Close the job
            close_url = f"{base_instance}/services/data/v{api_version}/jobs/ingest/{job_id}"
            close_payload = {"state": "UploadComplete"}
            close_response = requests.patch(close_url, headers=headers, json=close_payload)
            close_response.raise_for_status()
            
            return {
                "job_id": job_id,
                "batch_ids": batch_ids,
                "total_records": len(records),
                "total_batches": total_batches,
                "status": "UploadComplete"
            }
            
        except Exception as e:
            raise Exception(f"Bulk API call failed: {str(e)}")
    
    def get_bulk_job_status(self, job_id: str):
        """
        Gets the status of a Bulk API 2.0 job.
        Returns job status and results.
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        try:
            base_url = self.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            api_version = api_version_part.lstrip('v')
            
            headers = {
                'Authorization': f'Bearer {self.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            # Get job status
            status_url = f"{base_instance}/services/data/v{api_version}/jobs/ingest/{job_id}"
            status_response = requests.get(status_url, headers=headers)
            status_response.raise_for_status()
            job_status = status_response.json()
            
            # If job is complete, get results
            results = None
            if job_status.get('state') in ['JobComplete', 'Failed', 'Aborted']:
                # Get successful results
                success_url = f"{base_instance}/services/data/v{api_version}/jobs/ingest/{job_id}/successfulResults"
                success_response = requests.get(success_url, headers=headers)
                if success_response.status_code == 200:
                    success_results = success_response.text
                    # Parse CSV results
                    import csv
                    from io import StringIO
                    reader = csv.DictReader(StringIO(success_results))
                    results = {
                        'successful': list(reader),
                        'success_count': len(list(csv.reader(StringIO(success_results)))) - 1  # -1 for header
                    }
                
                # Get failed results
                failed_url = f"{base_instance}/services/data/v{api_version}/jobs/ingest/{job_id}/failedResults"
                failed_response = requests.get(failed_url, headers=headers)
                if failed_response.status_code == 200 and failed_response.text.strip():
                    failed_results = failed_response.text
                    reader = csv.DictReader(StringIO(failed_results))
                    if results:
                        results['failed'] = list(reader)
                        results['failed_count'] = len(list(csv.reader(StringIO(failed_results)))) - 1
                    else:
                        results = {
                            'failed': list(reader),
                            'failed_count': len(list(csv.reader(StringIO(failed_results)))) - 1
                        }
            
            return {
                "job_id": job_id,
                "state": job_status.get('state'),
                "numberRecordsProcessed": job_status.get('numberRecordsProcessed', 0),
                "numberRecordsFailed": job_status.get('numberRecordsFailed', 0),
                "results": results
            }
            
        except Exception as e:
            raise Exception(f"Failed to get Bulk API job status: {str(e)}")

    def get_governor_limits(self):
        """
        Fetches current Salesforce governor limits and usage.
        Returns a dictionary with limit names, max values, and remaining values.
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        try:
            base_url = self.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            api_version = api_version_part.lstrip('v')
            
            limits_url = f"{base_instance}/services/data/v{api_version}/limits"
            
            headers = {
                'Authorization': f'Bearer {self.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(limits_url, headers=headers)
            response.raise_for_status()
            limits_data = response.json()
            
            # Process limits into a more usable format
            processed_limits = {}
            for limit_name, limit_info in limits_data.items():
                if isinstance(limit_info, dict):
                    max_val = limit_info.get('Max', 0)
                    remaining = limit_info.get('Remaining', 0)
                    processed_limits[limit_name] = {
                        'max': max_val,
                        'remaining': remaining,
                        'used': max_val - remaining if max_val else 0,
                        'percentage_used': round((max_val - remaining) / max_val * 100, 2) if max_val else 0
                    }
            
            return processed_limits
        except Exception as e:
            print(f"Warning: Could not fetch governor limits: {str(e)}")
            return {}
    
    def check_api_limits(self, required_calls: int = 1):
        """
        Checks if there are enough API calls remaining.
        Returns tuple of (can_proceed: bool, limits_info: dict)
        """
        try:
            limits = self.get_governor_limits()
            daily_api = limits.get('DailyApiRequests', {})
            
            remaining = daily_api.get('remaining', float('inf'))
            
            # Add safety margin - don't use last 10% of limits
            safe_remaining = remaining * 0.9
            
            can_proceed = safe_remaining >= required_calls
            
            return can_proceed, {
                'dailyApiRemaining': remaining,
                'dailyApiMax': daily_api.get('max', 0),
                'percentageUsed': daily_api.get('percentage_used', 0),
                'requiredCalls': required_calls,
                'canProceed': can_proceed
            }
        except Exception as e:
            print(f"Warning: Could not check API limits: {str(e)}")
            # Default to allowing if we can't check
            return True, {'error': str(e)}
    
    def get_flows_and_triggers(self, object_name: str):
        """
        Identifies active flows and triggers that may affect data creation for an object.
        Returns information about automation that could impact test data.
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        result = {
            'triggers': [],
            'flows': [],
            'processBuilders': [],
            'warnings': []
        }
        
        try:
            from urllib.parse import quote
            
            # Get API version
            base_url = self.sf.base_url
            base_instance = base_url.split('/services/data')[0]
            api_version_part = base_url.split('/services/data/')[-1].split('/')[0]
            api_version = api_version_part.lstrip('v')
            
            headers = {
                'Authorization': f'Bearer {self.sf.session_id}',
                'Content-Type': 'application/json'
            }
            
            # Query ApexTrigger using Tooling API
            trigger_query = f"SELECT Id, Name, Status, TableEnumOrId FROM ApexTrigger WHERE TableEnumOrId = '{object_name}' AND Status = 'Active'"
            trigger_url = f"{base_instance}/services/data/v{api_version}/tooling/query/?q={quote(trigger_query)}"
            
            trigger_response = requests.get(trigger_url, headers=headers)
            if trigger_response.status_code == 200:
                trigger_data = trigger_response.json()
                for record in trigger_data.get('records', []):
                    result['triggers'].append({
                        'id': record.get('Id'),
                        'name': record.get('Name'),
                        'status': record.get('Status'),
                        'object': object_name
                    })
            
            # Query FlowDefinition for Record-Triggered Flows using Tooling API
            flow_query = f"SELECT Id, DeveloperName, ActiveVersionId, Description FROM FlowDefinition WHERE ActiveVersionId != null"
            flow_url = f"{base_instance}/services/data/v{api_version}/tooling/query/?q={quote(flow_query)}"
            
            flow_response = requests.get(flow_url, headers=headers)
            if flow_response.status_code == 200:
                flow_data = flow_response.json()
                for record in flow_data.get('records', []):
                    # Note: We can't easily filter by object in the definition query
                    # This is a simplified version that returns all active flows
                    result['flows'].append({
                        'id': record.get('Id'),
                        'developerName': record.get('DeveloperName'),
                        'description': record.get('Description'),
                        'hasActiveVersion': record.get('ActiveVersionId') is not None
                    })
            
            # Add warnings if automation exists
            if result['triggers']:
                result['warnings'].append(f"Found {len(result['triggers'])} active trigger(s) on {object_name}. Data creation may trigger additional logic.")
            if result['flows']:
                result['warnings'].append(f"Found {len(result['flows'])} active flow(s). Some may affect {object_name} record creation.")
                
        except Exception as e:
            print(f"Warning: Could not fetch flows/triggers for {object_name}: {str(e)}")
            result['warnings'].append(f"Could not check automation: {str(e)}")
        
        return result
    
    def get_relationship_graph(self, objects: list):
        """
        Builds a relationship graph for the given objects.
        Returns parent-child relationships and lookup fields.
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        graph = {
            'nodes': {},  # object_name -> {fields, relationships}
            'edges': [],  # {from, to, field, relationshipType}
            'execution_order': []  # Topologically sorted order
        }
        
        try:
            for obj_name in objects:
                metadata = self.get_object_metadata(obj_name)
                fields = metadata.get('fields', [])
                
                # Store node info
                graph['nodes'][obj_name] = {
                    'label': metadata.get('label', obj_name),
                    'createable': metadata.get('createable', True),
                    'fields': {}
                }
                
                # Find relationship fields
                for field in fields:
                    field_name = field.get('name')
                    field_type = field.get('type')
                    
                    graph['nodes'][obj_name]['fields'][field_name] = {
                        'type': field_type,
                        'required': not field.get('nillable', True) and not field.get('defaultedOnCreate', False),
                        'createable': field.get('createable', True)
                    }
                    
                    # Check for reference (lookup/master-detail) fields
                    if field_type == 'reference':
                        referenced_objects = field.get('referenceTo', [])
                        relationship_name = field.get('relationshipName')
                        
                        for ref_obj in referenced_objects:
                            if ref_obj in objects:
                                graph['edges'].append({
                                    'from': obj_name,
                                    'to': ref_obj,
                                    'field': field_name,
                                    'relationshipName': relationship_name,
                                    'relationshipType': 'Lookup' if field.get('nillable') else 'MasterDetail',
                                    'required': not field.get('nillable', True)
                                })
            
            # Topological sort for execution order (parents first)
            graph['execution_order'] = self._topological_sort(objects, graph['edges'])
            
        except Exception as e:
            print(f"Warning: Could not build relationship graph: {str(e)}")
            graph['execution_order'] = objects  # Fallback to provided order
        
        return graph
    
    def _topological_sort(self, objects: list, edges: list):
        """
        Performs topological sort to determine object creation order.
        Objects with dependencies should be created after their parents.
        """
        from collections import defaultdict, deque
        
        # Build adjacency list and in-degree count
        in_degree = {obj: 0 for obj in objects}
        adj = defaultdict(list)
        
        for edge in edges:
            child = edge['from']  # Child depends on parent
            parent = edge['to']
            if child in in_degree and parent in in_degree:
                adj[parent].append(child)
                in_degree[child] += 1
        
        # Start with objects that have no dependencies
        queue = deque([obj for obj in objects if in_degree[obj] == 0])
        result = []
        
        while queue:
            obj = queue.popleft()
            result.append(obj)
            
            for child in adj[obj]:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)
        
        # If there's a cycle, append remaining objects
        if len(result) < len(objects):
            for obj in objects:
                if obj not in result:
                    result.append(obj)
        
        return result

    def get_picklist_dependencies(self, object_name: str):
        """
        Fetches picklist dependencies for a specific object using Tooling API.
        Returns a dictionary mapping dependent fields to their controlling fields and valid values.
        
        Format:
        {
            "dependent_field": {
                "controllingField": "controlling_field_name",
                "valueSet": [
                    {
                        "controllingValue": "value1",
                        "validFor": ["dependent_value1", "dependent_value2"]
                    }
                ]
            }
        }
        """
        if not self.sf:
            raise Exception("Salesforce client not initialized")
        
        try:
            from urllib.parse import quote
            
            # Get object metadata first to find all fields
            metadata = self.get_object_metadata(object_name)
            fields = metadata.get('fields', [])
            
            # Build dependency map
            dependencies = {}
            
            for field in fields:
                field_name = field.get('name')
                field_type = field.get('type')
                
                # Only process picklist fields
                if field_type not in ['picklist', 'multipicklist']:
                    continue
                
                # Check if this field has a controlling field (dependency)
                controlling_field = field.get('controllerName')
                if not controlling_field:
                    continue
                
                # Get picklist values with validFor information
                picklist_values = field.get('picklistValues', [])
                
                # Build value set mapping
                value_set = []
                for pv in picklist_values:
                    value = pv.get('value')
                    valid_for = pv.get('validFor', [])
                    
                    # Decode validFor (it's base64 encoded indices)
                    if valid_for:
                        import base64
                        try:
                            # validFor is base64-encoded list of indices
                            # We need to decode and map to controlling field values
                            decoded = base64.b64decode(valid_for)
                            # This is complex - for now, we'll use a simpler approach
                            # by checking the picklistValues structure
                        except:
                            pass
                    
                    value_set.append({
                        'value': value,
                        'validFor': valid_for if valid_for else []
                    })
                
                # Get controlling field values
                controlling_field_metadata = next(
                    (f for f in fields if f.get('name') == controlling_field),
                    None
                )
                
                if controlling_field_metadata:
                    controlling_values = [
                        pv.get('value') 
                        for pv in controlling_field_metadata.get('picklistValues', [])
                    ]
                    
                    # Build dependency map: controlling_value -> [dependent_values]
                    dependency_map = {}
                    for idx, pv in enumerate(picklist_values):
                        value = pv.get('value')
                        valid_for = pv.get('validFor', [])
                        
                        # For each controlling value, check if this dependent value is valid
                        if valid_for:
                            # Decode validFor to get indices
                            try:
                                import base64
                                decoded = base64.b64decode(valid_for)
                                # Each byte represents a bitmask for which controlling values are valid
                                for ctrl_idx, ctrl_value in enumerate(controlling_values):
                                    byte_idx = ctrl_idx // 8
                                    bit_idx = ctrl_idx % 8
                                    if byte_idx < len(decoded):
                                        if decoded[byte_idx] & (1 << bit_idx):
                                            if ctrl_value not in dependency_map:
                                                dependency_map[ctrl_value] = []
                                            dependency_map[ctrl_value].append(value)
                            except:
                                # Fallback: if decoding fails, include all values
                                for ctrl_value in controlling_values:
                                    if ctrl_value not in dependency_map:
                                        dependency_map[ctrl_value] = []
                                    dependency_map[ctrl_value].append(value)
                        else:
                            # No validFor means all controlling values allow this dependent value
                            for ctrl_value in controlling_values:
                                if ctrl_value not in dependency_map:
                                    dependency_map[ctrl_value] = []
                                dependency_map[ctrl_value].append(value)
                    
                    dependencies[field_name] = {
                        'controllingField': controlling_field,
                        'controllingFieldType': controlling_field_metadata.get('type'),
                        'dependencyMap': dependency_map,
                        'allValues': [pv.get('value') for pv in picklist_values]
                    }
            
            return dependencies
        except Exception as e:
            print(f"Warning: Could not fetch picklist dependencies for {object_name}: {str(e)}")
            return {}
