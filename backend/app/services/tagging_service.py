"""
Data Tagging Service - Task #36
Provides tagging functionality for tracking and managing test data.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import hashlib
import uuid


class TaggingService:
    """
    Service for tagging and tracking test data.
    Tags help identify, track, and clean up test data.
    """
    
    # Standard tag prefixes
    TAG_PREFIXES = {
        'test': 'TEST_',
        'scenario': 'SCENARIO_',
        'job': 'JOB_',
        'user': 'USER_',
        'date': 'DATE_',
        'automation': 'AUTO_',
        'ci': 'CI_'
    }
    
    # Tag field configuration per object
    TAG_FIELDS = {
        'Account': ['Description', 'Website'],
        'Contact': ['Description'],
        'Lead': ['Description'],
        'Opportunity': ['Description'],
        'Case': ['Description'],
        'Campaign': ['Description'],
        'default': ['Description']
    }
    
    def generate_unique_tag(self, prefix: str = 'TEST', include_timestamp: bool = True) -> str:
        """
        Generate a unique tag for identifying test data.
        
        Args:
            prefix: Tag prefix (e.g., 'TEST', 'SCENARIO', 'CI')
            include_timestamp: Whether to include timestamp in tag
        
        Returns:
            Unique tag string
        """
        parts = [prefix.upper()]
        
        if include_timestamp:
            parts.append(datetime.utcnow().strftime('%Y%m%d_%H%M%S'))
        
        # Add short unique ID
        unique_id = str(uuid.uuid4())[:8].upper()
        parts.append(unique_id)
        
        return '_'.join(parts)
    
    def generate_job_tag(self, job_id: int) -> str:
        """Generate a tag for a specific job."""
        return f"JOB_{job_id:05d}_{datetime.utcnow().strftime('%Y%m%d')}"
    
    def generate_ci_tag(self, pipeline_name: str = None, build_number: str = None) -> str:
        """Generate a tag for CI/CD pipeline runs."""
        parts = ['CI']
        
        if pipeline_name:
            # Sanitize pipeline name
            safe_name = ''.join(c if c.isalnum() else '_' for c in pipeline_name)[:20]
            parts.append(safe_name.upper())
        
        if build_number:
            parts.append(str(build_number))
        
        parts.append(datetime.utcnow().strftime('%Y%m%d_%H%M%S'))
        
        return '_'.join(parts)
    
    def get_tag_field(self, object_type: str) -> str:
        """Get the appropriate field to store tags for an object type."""
        fields = self.TAG_FIELDS.get(object_type, self.TAG_FIELDS['default'])
        return fields[0] if fields else 'Description'
    
    def apply_tag_to_record(
        self,
        record_data: Dict[str, Any],
        object_type: str,
        tag: str,
        preserve_existing: bool = True
    ) -> Dict[str, Any]:
        """
        Apply a tag to a record's data.
        
        Args:
            record_data: The record field values
            object_type: Salesforce object type
            tag: Tag to apply
            preserve_existing: Whether to preserve existing field value
        
        Returns:
            Modified record data with tag
        """
        tag_field = self.get_tag_field(object_type)
        
        if tag_field not in record_data or not preserve_existing:
            record_data[tag_field] = f"[{tag}]"
        else:
            existing = record_data.get(tag_field, '')
            if tag not in existing:
                record_data[tag_field] = f"[{tag}] {existing}"
        
        return record_data
    
    def build_cleanup_query(self, object_type: str, tag: str) -> str:
        """
        Build a SOQL query to find records with a specific tag.
        
        Args:
            object_type: Salesforce object type
            tag: Tag to search for
        
        Returns:
            SOQL query string
        """
        tag_field = self.get_tag_field(object_type)
        return f"SELECT Id FROM {object_type} WHERE {tag_field} LIKE '%[{tag}]%'"
    
    def parse_tag(self, tag: str) -> Dict[str, Any]:
        """
        Parse a tag to extract its components.
        
        Args:
            tag: Tag string to parse
        
        Returns:
            Dict with parsed tag components
        """
        parts = tag.split('_')
        
        result = {
            'raw': tag,
            'prefix': parts[0] if parts else 'UNKNOWN',
            'type': 'unknown'
        }
        
        # Determine tag type
        if tag.startswith('JOB_'):
            result['type'] = 'job'
            if len(parts) > 1:
                try:
                    result['job_id'] = int(parts[1])
                except:
                    pass
        elif tag.startswith('CI_'):
            result['type'] = 'ci'
            if len(parts) > 1:
                result['pipeline'] = parts[1]
            if len(parts) > 2:
                result['build'] = parts[2]
        elif tag.startswith('SCENARIO_'):
            result['type'] = 'scenario'
            if len(parts) > 1:
                result['scenario'] = '_'.join(parts[1:])
        elif tag.startswith('TEST_'):
            result['type'] = 'test'
        elif tag.startswith('AUTO_'):
            result['type'] = 'automation'
        
        # Try to extract timestamp
        for part in parts:
            if len(part) == 8 and part.isdigit():
                try:
                    result['date'] = datetime.strptime(part, '%Y%m%d').date().isoformat()
                except:
                    pass
        
        return result
    
    def generate_tracking_info(
        self,
        job_id: int,
        scenario: str = None,
        user: str = None,
        ci_info: Dict = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive tracking information for test data.
        
        Args:
            job_id: Execution job ID
            scenario: Scenario name (if applicable)
            user: User identifier
            ci_info: CI/CD pipeline information
        
        Returns:
            Tracking information dictionary
        """
        info = {
            'job_id': job_id,
            'job_tag': self.generate_job_tag(job_id),
            'created_at': datetime.utcnow().isoformat(),
            'tags': []
        }
        
        if scenario:
            info['scenario'] = scenario
            info['tags'].append(f"SCENARIO_{scenario.upper().replace(' ', '_')}")
        
        if user:
            info['user'] = user
            info['tags'].append(f"USER_{user.upper()}")
        
        if ci_info:
            info['ci'] = ci_info
            info['tags'].append(self.generate_ci_tag(
                ci_info.get('pipeline'),
                ci_info.get('build')
            ))
        
        # Always add the job tag
        info['tags'].append(info['job_tag'])
        
        return info


# Global instance
tagging_service = TaggingService()

