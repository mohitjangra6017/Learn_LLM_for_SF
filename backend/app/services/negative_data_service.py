"""
Negative Data Generation Service - Task #34
Generates edge cases, boundary values, and invalid data for testing.
"""

from typing import Dict, Any, List, Optional
import random
import string


class NegativeDataService:
    """
    Service for generating negative test data including:
    - Edge cases
    - Boundary values
    - Invalid data patterns
    - XSS/SQL injection test strings
    - Unicode edge cases
    """
    
    # Standard negative test strings
    EDGE_CASE_STRINGS = {
        'empty': '',
        'whitespace': '   ',
        'single_char': 'A',
        'max_length': 'A' * 255,
        'over_max_length': 'B' * 300,
        'unicode_basic': '日本語テスト',
        'unicode_emoji': '🔥💯✅❌',
        'unicode_rtl': 'مرحبا بالعالم',
        'unicode_mixed': 'Hello世界مرحبا',
        'special_chars': '!@#$%^&*()_+-=[]{}|;:\'",.<>?/\\',
        'html_tags': '<script>alert("xss")</script>',
        'sql_injection': "'; DROP TABLE Account; --",
        'crlf_injection': 'Line1\r\nLine2\r\n',
        'null_byte': 'Test\x00String',
        'tabs_newlines': 'Tab\tHere\nNewline',
        'leading_spaces': '   Leading Spaces',
        'trailing_spaces': 'Trailing Spaces   ',
        'numeric_string': '12345',
        'float_string': '123.456',
        'negative_string': '-12345',
        'scientific': '1.23e10',
        'url': 'https://malicious-site.com?param=<script>',
        'email_like': 'not-an-email@',
        'path_traversal': '../../../etc/passwd'
    }
    
    # Numeric edge cases
    NUMERIC_EDGE_CASES = {
        'zero': 0,
        'negative_one': -1,
        'positive_one': 1,
        'max_int': 2147483647,
        'min_int': -2147483648,
        'large_positive': 999999999999,
        'large_negative': -999999999999,
        'small_decimal': 0.00001,
        'negative_decimal': -0.00001,
        'pi': 3.14159265359,
        'negative_pi': -3.14159265359,
        'infinity_approx': 1e308,
        'near_zero': 1e-308
    }
    
    # Date edge cases
    DATE_EDGE_CASES = {
        'epoch': '1970-01-01',
        'pre_epoch': '1969-12-31',
        'y2k': '2000-01-01',
        'y2k_eve': '1999-12-31',
        'far_future': '2099-12-31',
        'far_past': '1900-01-01',
        'leap_year': '2024-02-29',
        'invalid_leap': '2023-02-29',  # Invalid - not a leap year
        'month_end': '2024-01-31',
        'month_30': '2024-04-30'
    }
    
    # Phone number edge cases
    PHONE_EDGE_CASES = {
        'valid_us': '+1-555-123-4567',
        'valid_international': '+44-20-7946-0958',
        'too_short': '123',
        'too_long': '1' * 50,
        'letters': 'abc-def-ghij',
        'special': '(555) 123-4567',
        'extension': '+1-555-123-4567 x1234',
        'all_zeros': '000-000-0000',
        'all_nines': '999-999-9999'
    }
    
    # Email edge cases  
    EMAIL_EDGE_CASES = {
        'valid': 'test@example.com',
        'valid_subdomain': 'test@mail.example.com',
        'no_at': 'testexample.com',
        'no_domain': 'test@',
        'no_local': '@example.com',
        'no_tld': 'test@example',
        'double_at': 'test@@example.com',
        'spaces': 'test @example.com',
        'unicode': 'tëst@example.com',
        'plus_sign': 'test+filter@example.com',
        'very_long': 'a' * 100 + '@example.com'
    }
    
    def generate_negative_blueprint(
        self,
        object_type: str,
        target_fields: List[str] = None,
        categories: List[str] = None
    ) -> Dict[str, Any]:
        """
        Generates a blueprint with negative test data for specified object/fields.
        
        Args:
            object_type: Salesforce object type (e.g., 'Account')
            target_fields: Specific fields to target (None = all applicable)
            categories: Categories of negative data (strings, numbers, dates, etc.)
        
        Returns:
            Blueprint with negative test data variations
        """
        variations = []
        categories = categories or ['strings', 'numbers', 'dates', 'emails', 'phones']
        
        # Generate string variations
        if 'strings' in categories:
            for case_name, case_value in self.EDGE_CASE_STRINGS.items():
                variations.append({
                    'name': f'string_{case_name}',
                    'category': 'string',
                    'test_case': case_name,
                    'fields': {field: case_value for field in (target_fields or ['Name'])}
                })
        
        # Generate numeric variations
        if 'numbers' in categories:
            for case_name, case_value in self.NUMERIC_EDGE_CASES.items():
                variations.append({
                    'name': f'numeric_{case_name}',
                    'category': 'numeric',
                    'test_case': case_name,
                    'fields': {'AnnualRevenue': case_value, 'NumberOfEmployees': case_value}
                })
        
        blueprint = {
            'scenarioName': f'Negative Testing - {object_type}',
            'summary': f'Negative test data variations for {object_type}',
            'objects': [],
            'execution_order': [object_type],
            'lifecycle': {
                'cleanupTag': 'NEGATIVE_TEST_DATA',
                'autoCleanup': True,
                'cleanupAfterHours': 2
            },
            'variations': variations
        }
        
        return blueprint
    
    def get_edge_cases_for_field_type(self, field_type: str) -> List[Dict[str, Any]]:
        """
        Get appropriate edge cases for a specific field type.
        """
        cases = []
        
        if field_type in ['string', 'textarea', 'url', 'picklist']:
            for name, value in self.EDGE_CASE_STRINGS.items():
                cases.append({'name': name, 'value': value, 'type': 'string'})
        
        elif field_type in ['double', 'currency', 'percent', 'int', 'integer']:
            for name, value in self.NUMERIC_EDGE_CASES.items():
                cases.append({'name': name, 'value': value, 'type': 'numeric'})
        
        elif field_type in ['date', 'datetime']:
            for name, value in self.DATE_EDGE_CASES.items():
                cases.append({'name': name, 'value': value, 'type': 'date'})
        
        elif field_type == 'email':
            for name, value in self.EMAIL_EDGE_CASES.items():
                cases.append({'name': name, 'value': value, 'type': 'email'})
        
        elif field_type == 'phone':
            for name, value in self.PHONE_EDGE_CASES.items():
                cases.append({'name': name, 'value': value, 'type': 'phone'})
        
        return cases
    
    def generate_boundary_test_record(
        self,
        object_type: str,
        field_lengths: Dict[str, int],
        boundary_type: str = 'max'
    ) -> Dict[str, Any]:
        """
        Generate a record that tests field length boundaries.
        
        Args:
            object_type: Salesforce object type
            field_lengths: Dict of field names to their max lengths
            boundary_type: 'max', 'over_max', 'near_max'
        """
        fields = {}
        
        for field_name, max_length in field_lengths.items():
            if boundary_type == 'max':
                # Exactly at max length
                fields[field_name] = 'X' * max_length
            elif boundary_type == 'over_max':
                # Over max length (should fail)
                fields[field_name] = 'Y' * (max_length + 10)
            elif boundary_type == 'near_max':
                # Near max length (max - 1)
                fields[field_name] = 'Z' * (max_length - 1)
        
        return {
            'type': object_type,
            'count': 1,
            'fields': fields,
            'metadata': {
                'boundary_type': boundary_type,
                'expected_result': 'failure' if boundary_type == 'over_max' else 'success'
            }
        }
    
    def generate_xss_test_strings(self) -> List[str]:
        """
        Generate common XSS test strings.
        """
        return [
            '<script>alert("XSS")</script>',
            '<img src="x" onerror="alert(\'XSS\')">',
            '<svg onload="alert(\'XSS\')">',
            'javascript:alert("XSS")',
            '<body onload="alert(\'XSS\')">',
            '<iframe src="javascript:alert(\'XSS\')">',
            '"><script>alert("XSS")</script>',
            "'-alert('XSS')-'",
            '<img src=x onerror=alert(1)>',
            '{{constructor.constructor("alert(1)")()}}'
        ]
    
    def generate_sql_injection_test_strings(self) -> List[str]:
        """
        Generate common SQL injection test strings.
        """
        return [
            "' OR '1'='1",
            "'; DROP TABLE users; --",
            "1; DELETE FROM users",
            "' UNION SELECT * FROM users --",
            "admin'--",
            "1' OR '1' = '1'/*",
            "' OR 1=1 --",
            "'; EXEC xp_cmdshell('dir'); --",
            "1 AND 1=1",
            "' AND ''='"
        ]
    
    def generate_unicode_test_strings(self) -> List[str]:
        """
        Generate Unicode edge case strings.
        """
        return [
            '日本語',  # Japanese
            '中文测试',  # Chinese
            'العربية',  # Arabic (RTL)
            'עברית',  # Hebrew (RTL)
            'Ελληνικά',  # Greek
            'Кириллица',  # Cyrillic
            '한국어',  # Korean
            'ไทย',  # Thai
            '🎉🔥💯✅❌',  # Emoji
            'Ã©Ã¨Ã ',  # Double-encoded UTF-8
            '\u0000',  # Null byte
            '\uFEFF',  # BOM
            '\u202E',  # Right-to-left override
        ]


# Global instance
negative_data_service = NegativeDataService()

