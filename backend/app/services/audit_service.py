"""
Audit Logging Service - Task #38
Provides comprehensive audit trail for all operations.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import hashlib


class AuditEntry:
    """Represents a single audit log entry."""
    
    def __init__(
        self,
        action: str,
        entity_type: str,
        entity_id: str = None,
        user: str = None,
        details: Dict = None,
        status: str = 'success'
    ):
        self.timestamp = datetime.utcnow()
        self.action = action
        self.entity_type = entity_type
        self.entity_id = entity_id
        self.user = user or 'system'
        self.details = details or {}
        self.status = status
        self.entry_id = self._generate_entry_id()
    
    def _generate_entry_id(self) -> str:
        """Generate a unique entry ID."""
        data = f"{self.timestamp.isoformat()}{self.action}{self.entity_type}"
        return hashlib.md5(data.encode()).hexdigest()[:12]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert entry to dictionary."""
        return {
            'entry_id': self.entry_id,
            'timestamp': self.timestamp.isoformat(),
            'action': self.action,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'user': self.user,
            'status': self.status,
            'details': self.details
        }


class AuditService:
    """
    Service for audit logging of all system operations.
    Maintains an in-memory audit trail (can be extended to database/external logging).
    """
    
    # Action types
    ACTIONS = {
        # Job actions
        'JOB_CREATED': 'Job Created',
        'JOB_STARTED': 'Job Started',
        'JOB_COMPLETED': 'Job Completed',
        'JOB_FAILED': 'Job Failed',
        'JOB_CLEANUP': 'Job Cleanup',
        'JOB_ROLLBACK': 'Job Rollback',
        
        # Data actions
        'RECORD_CREATED': 'Record Created',
        'RECORD_DELETED': 'Record Deleted',
        'BULK_CREATE': 'Bulk Create',
        
        # Blueprint actions
        'BLUEPRINT_GENERATED': 'Blueprint Generated',
        'BLUEPRINT_VALIDATED': 'Blueprint Validated',
        'BLUEPRINT_EXECUTED': 'Blueprint Executed',
        
        # Template actions
        'TEMPLATE_CREATED': 'Template Created',
        'TEMPLATE_USED': 'Template Used',
        'TEMPLATE_DELETED': 'Template Deleted',
        
        # Scenario actions
        'SCENARIO_EXECUTED': 'Scenario Executed',
        
        # Auth actions
        'AUTH_SUCCESS': 'Authentication Success',
        'AUTH_FAILURE': 'Authentication Failure',
        
        # System actions
        'CACHE_CLEARED': 'Cache Cleared',
        'LIMITS_CHECKED': 'Limits Checked',
        'ERROR': 'Error Occurred'
    }
    
    def __init__(self, max_entries: int = 10000):
        self._entries: List[AuditEntry] = []
        self.max_entries = max_entries
    
    def log(
        self,
        action: str,
        entity_type: str,
        entity_id: str = None,
        user: str = None,
        details: Dict = None,
        status: str = 'success'
    ) -> AuditEntry:
        """
        Log an audit entry.
        
        Args:
            action: Action type (from ACTIONS)
            entity_type: Type of entity (Job, Record, Template, etc.)
            entity_id: ID of the entity
            user: User who performed the action
            details: Additional details
            status: Status (success, failure, warning)
        
        Returns:
            The created audit entry
        """
        entry = AuditEntry(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user=user,
            details=details,
            status=status
        )
        
        self._entries.append(entry)
        
        # Rotate entries if max reached
        if len(self._entries) > self.max_entries:
            self._entries = self._entries[-self.max_entries:]
        
        return entry
    
    def log_job_created(self, job_id: int, prompt: str = None, user: str = None):
        """Log job creation."""
        return self.log(
            action='JOB_CREATED',
            entity_type='Job',
            entity_id=str(job_id),
            user=user,
            details={'prompt': prompt[:200] if prompt else None}
        )
    
    def log_job_completed(self, job_id: int, records_created: int = 0, user: str = None):
        """Log job completion."""
        return self.log(
            action='JOB_COMPLETED',
            entity_type='Job',
            entity_id=str(job_id),
            user=user,
            details={'records_created': records_created}
        )
    
    def log_job_failed(self, job_id: int, error: str = None, user: str = None):
        """Log job failure."""
        return self.log(
            action='JOB_FAILED',
            entity_type='Job',
            entity_id=str(job_id),
            user=user,
            status='failure',
            details={'error': error[:500] if error else None}
        )
    
    def log_record_created(
        self,
        object_type: str,
        record_id: str,
        job_id: int = None,
        user: str = None
    ):
        """Log record creation."""
        return self.log(
            action='RECORD_CREATED',
            entity_type=object_type,
            entity_id=record_id,
            user=user,
            details={'job_id': job_id}
        )
    
    def log_record_deleted(
        self,
        object_type: str,
        record_id: str,
        reason: str = None,
        user: str = None
    ):
        """Log record deletion."""
        return self.log(
            action='RECORD_DELETED',
            entity_type=object_type,
            entity_id=record_id,
            user=user,
            details={'reason': reason}
        )
    
    def log_error(self, error: str, context: Dict = None, user: str = None):
        """Log an error."""
        return self.log(
            action='ERROR',
            entity_type='System',
            user=user,
            status='failure',
            details={'error': error, 'context': context}
        )
    
    def get_entries(
        self,
        action: str = None,
        entity_type: str = None,
        entity_id: str = None,
        status: str = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get audit entries with optional filtering.
        
        Args:
            action: Filter by action type
            entity_type: Filter by entity type
            entity_id: Filter by entity ID
            status: Filter by status
            limit: Maximum entries to return
            offset: Offset for pagination
        
        Returns:
            List of audit entry dictionaries
        """
        filtered = self._entries
        
        if action:
            filtered = [e for e in filtered if e.action == action]
        if entity_type:
            filtered = [e for e in filtered if e.entity_type == entity_type]
        if entity_id:
            filtered = [e for e in filtered if e.entity_id == entity_id]
        if status:
            filtered = [e for e in filtered if e.status == status]
        
        # Sort by timestamp descending (newest first)
        filtered = sorted(filtered, key=lambda e: e.timestamp, reverse=True)
        
        # Apply pagination
        filtered = filtered[offset:offset + limit]
        
        return [e.to_dict() for e in filtered]
    
    def get_job_audit_trail(self, job_id: int) -> List[Dict]:
        """Get complete audit trail for a job."""
        return self.get_entries(entity_id=str(job_id), entity_type='Job')
    
    def get_stats(self) -> Dict[str, Any]:
        """Get audit log statistics."""
        stats = {
            'total_entries': len(self._entries),
            'by_action': {},
            'by_status': {},
            'by_entity_type': {},
            'recent_errors': []
        }
        
        for entry in self._entries:
            # Count by action
            stats['by_action'][entry.action] = stats['by_action'].get(entry.action, 0) + 1
            
            # Count by status
            stats['by_status'][entry.status] = stats['by_status'].get(entry.status, 0) + 1
            
            # Count by entity type
            stats['by_entity_type'][entry.entity_type] = stats['by_entity_type'].get(entry.entity_type, 0) + 1
        
        # Get recent errors
        errors = [e for e in self._entries if e.status == 'failure']
        stats['recent_errors'] = [e.to_dict() for e in errors[-10:]]
        
        return stats
    
    def clear(self, before: datetime = None) -> int:
        """
        Clear audit entries.
        
        Args:
            before: If provided, only clear entries before this timestamp
        
        Returns:
            Number of entries cleared
        """
        if before:
            original_count = len(self._entries)
            self._entries = [e for e in self._entries if e.timestamp >= before]
            return original_count - len(self._entries)
        else:
            count = len(self._entries)
            self._entries = []
            return count
    
    def export_json(self, filepath: str = None) -> str:
        """Export audit log to JSON."""
        data = {
            'exported_at': datetime.utcnow().isoformat(),
            'total_entries': len(self._entries),
            'entries': [e.to_dict() for e in self._entries]
        }
        
        json_str = json.dumps(data, indent=2)
        
        if filepath:
            with open(filepath, 'w') as f:
                f.write(json_str)
        
        return json_str


# Global instance
audit_service = AuditService()

