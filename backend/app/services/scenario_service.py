"""
Scenario-Based Generation Service - Task #23
Provides predefined test data scenarios for common testing needs.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import random
import string

# Predefined scenarios for common test data needs
PREDEFINED_SCENARIOS = {
    "basic_account_contact": {
        "name": "Basic Account with Contact",
        "description": "Creates a basic Account with one related Contact",
        "category": "sales",
        "objects": [
            {
                "type": "Account",
                "count": 1,
                "fields": {
                    "Name": "{{faker.company}}",
                    "Industry": "Technology",
                    "Type": "Customer - Direct",
                    "Website": "https://{{faker.domainName}}"
                }
            },
            {
                "type": "Contact",
                "count": 1,
                "fields": {
                    "FirstName": "{{faker.firstName}}",
                    "LastName": "{{faker.lastName}}",
                    "Email": "{{faker.email}}",
                    "Phone": "{{faker.phone}}",
                    "AccountId": "{{Account.Id}}"
                }
            }
        ],
        "execution_order": ["Account", "Contact"]
    },
    
    "sales_opportunity_pipeline": {
        "name": "Sales Opportunity Pipeline",
        "description": "Creates an Account, Contact, and Opportunity with realistic sales data",
        "category": "sales",
        "objects": [
            {
                "type": "Account",
                "count": 1,
                "fields": {
                    "Name": "{{faker.company}} {{index}}",
                    "Industry": "{{random:Technology,Healthcare,Finance,Manufacturing}}",
                    "Type": "Prospect",
                    "AnnualRevenue": "{{random_number:1000000,50000000}}",
                    "NumberOfEmployees": "{{random_number:50,5000}}"
                }
            },
            {
                "type": "Contact",
                "count": 1,
                "fields": {
                    "FirstName": "{{faker.firstName}}",
                    "LastName": "{{faker.lastName}}",
                    "Title": "{{random:CEO,VP Sales,Director,Manager}}",
                    "Email": "{{faker.email}}",
                    "Phone": "{{faker.phone}}",
                    "AccountId": "{{Account.Id}}"
                }
            },
            {
                "type": "Opportunity",
                "count": 1,
                "fields": {
                    "Name": "{{Account.Name}} - New Business",
                    "StageName": "Prospecting",
                    "CloseDate": "{{date:+90d}}",
                    "Amount": "{{random_number:10000,500000}}",
                    "AccountId": "{{Account.Id}}"
                }
            }
        ],
        "execution_order": ["Account", "Contact", "Opportunity"]
    },
    
    "lead_batch": {
        "name": "Lead Batch Generation",
        "description": "Creates multiple leads for testing lead management",
        "category": "marketing",
        "objects": [
            {
                "type": "Lead",
                "count": 10,
                "fields": {
                    "FirstName": "{{faker.firstName}}",
                    "LastName": "{{faker.lastName}}",
                    "Company": "{{faker.company}}",
                    "Email": "{{faker.email}}",
                    "Phone": "{{faker.phone}}",
                    "LeadSource": "{{random:Web,Partner Referral,Phone Inquiry,Email Campaign}}",
                    "Industry": "{{random:Technology,Healthcare,Finance,Retail}}",
                    "Status": "Open - Not Contacted"
                }
            }
        ],
        "execution_order": ["Lead"]
    },
    
    "case_hierarchy": {
        "name": "Case with Parent Account",
        "description": "Creates Account, Contact, and Support Case",
        "category": "service",
        "objects": [
            {
                "type": "Account",
                "count": 1,
                "fields": {
                    "Name": "{{faker.company}}",
                    "Type": "Customer - Direct"
                }
            },
            {
                "type": "Contact",
                "count": 1,
                "fields": {
                    "FirstName": "{{faker.firstName}}",
                    "LastName": "{{faker.lastName}}",
                    "Email": "{{faker.email}}",
                    "AccountId": "{{Account.Id}}"
                }
            },
            {
                "type": "Case",
                "count": 1,
                "fields": {
                    "Subject": "Support Request - {{faker.sentence}}",
                    "Description": "{{faker.paragraph}}",
                    "Status": "New",
                    "Priority": "{{random:High,Medium,Low}}",
                    "Origin": "{{random:Phone,Email,Web}}",
                    "AccountId": "{{Account.Id}}",
                    "ContactId": "{{Contact.Id}}"
                }
            }
        ],
        "execution_order": ["Account", "Contact", "Case"]
    },
    
    "campaign_with_members": {
        "name": "Campaign with Members",
        "description": "Creates a Campaign with Leads as Campaign Members",
        "category": "marketing",
        "objects": [
            {
                "type": "Campaign",
                "count": 1,
                "fields": {
                    "Name": "{{faker.company}} Q{{random:1,2,3,4}} Campaign",
                    "Type": "{{random:Email,Webinar,Conference,Advertisement}}",
                    "Status": "Planned",
                    "StartDate": "{{date:+7d}}",
                    "EndDate": "{{date:+30d}}",
                    "ExpectedRevenue": "{{random_number:50000,500000}}",
                    "BudgetedCost": "{{random_number:5000,50000}}"
                }
            },
            {
                "type": "Lead",
                "count": 5,
                "fields": {
                    "FirstName": "{{faker.firstName}}",
                    "LastName": "{{faker.lastName}}",
                    "Company": "{{faker.company}}",
                    "Email": "{{faker.email}}",
                    "LeadSource": "Partner Referral"
                }
            },
            {
                "type": "CampaignMember",
                "count": 5,
                "fields": {
                    "CampaignId": "{{Campaign.Id}}",
                    "LeadId": "{{Lead.Id[index]}}",
                    "Status": "Sent"
                }
            }
        ],
        "execution_order": ["Campaign", "Lead", "CampaignMember"]
    },
    
    "product_pricebook_entry": {
        "name": "Product with Price Book Entry",
        "description": "Creates Product and adds it to Standard Price Book",
        "category": "cpq",
        "objects": [
            {
                "type": "Product2",
                "count": 1,
                "fields": {
                    "Name": "{{faker.productName}} {{index}}",
                    "Description": "{{faker.paragraph}}",
                    "ProductCode": "PRD-{{random_string:8}}",
                    "IsActive": True,
                    "Family": "{{random:Hardware,Software,Service}}"
                }
            },
            {
                "type": "PricebookEntry",
                "count": 1,
                "fields": {
                    "Pricebook2Id": "{{standardPricebookId}}",
                    "Product2Id": "{{Product2.Id}}",
                    "UnitPrice": "{{random_number:100,10000}}",
                    "IsActive": True
                }
            }
        ],
        "execution_order": ["Product2", "PricebookEntry"]
    },
    
    "negative_test_data": {
        "name": "Negative Test Data",
        "description": "Creates records with edge cases and boundary values",
        "category": "testing",
        "objects": [
            {
                "type": "Account",
                "count": 5,
                "fields": {
                    "Name": "{{sequence:EdgeCase_Empty_,EdgeCase_Special_!@#$%,EdgeCase_Unicode_日本語,EdgeCase_Long_" + "A"*200 + ",EdgeCase_Numbers_12345}}"
                }
            }
        ],
        "execution_order": ["Account"]
    },
    
    "bulk_accounts": {
        "name": "Bulk Account Creation",
        "description": "Creates 100 accounts for bulk testing",
        "category": "performance",
        "objects": [
            {
                "type": "Account",
                "count": 100,
                "fields": {
                    "Name": "Bulk Test Account {{index}}",
                    "Industry": "{{random:Technology,Healthcare,Finance,Manufacturing,Retail,Education}}",
                    "Type": "{{random:Customer,Prospect,Partner}}",
                    "AnnualRevenue": "{{random_number:100000,10000000}}"
                }
            }
        ],
        "execution_order": ["Account"]
    }
}


class ScenarioService:
    """
    Service for managing predefined test data scenarios.
    """
    
    def __init__(self):
        self.scenarios = PREDEFINED_SCENARIOS
    
    def list_scenarios(self, category: str = None) -> List[Dict[str, Any]]:
        """
        List all available scenarios, optionally filtered by category.
        """
        scenarios = []
        for key, scenario in self.scenarios.items():
            if category and scenario.get('category') != category:
                continue
            scenarios.append({
                'id': key,
                'name': scenario['name'],
                'description': scenario['description'],
                'category': scenario.get('category', 'general'),
                'objects': [obj['type'] for obj in scenario.get('objects', [])]
            })
        return scenarios
    
    def get_scenario(self, scenario_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific scenario by ID.
        """
        return self.scenarios.get(scenario_id)
    
    def get_scenario_blueprint(self, scenario_id: str, overrides: Dict = None) -> Dict[str, Any]:
        """
        Get a blueprint from a scenario with optional field overrides.
        
        Args:
            scenario_id: The ID of the predefined scenario
            overrides: Optional dict to override field values
                       Format: {"ObjectType": {"field_name": "value"}}
        """
        scenario = self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario '{scenario_id}' not found")
        
        blueprint = {
            'scenarioName': scenario['name'],
            'description': scenario['description'],
            'objects': scenario['objects'].copy(),
            'execution_order': scenario['execution_order'].copy(),
            'lifecycle': {
                'cleanupTag': f'SCENARIO_{scenario_id.upper()}',
                'autoCleanup': True,
                'cleanupAfterHours': 24
            }
        }
        
        # Apply overrides
        if overrides:
            for obj in blueprint['objects']:
                obj_type = obj['type']
                if obj_type in overrides:
                    obj['fields'].update(overrides[obj_type])
        
        return blueprint
    
    def get_categories(self) -> List[str]:
        """
        Get list of available scenario categories.
        """
        categories = set()
        for scenario in self.scenarios.values():
            categories.add(scenario.get('category', 'general'))
        return sorted(list(categories))
    
    def create_custom_scenario(
        self,
        name: str,
        description: str,
        objects: List[Dict],
        execution_order: List[str],
        category: str = 'custom'
    ) -> str:
        """
        Create a custom scenario at runtime.
        Returns the scenario ID.
        """
        scenario_id = f"custom_{name.lower().replace(' ', '_')}_{random.randint(1000, 9999)}"
        
        self.scenarios[scenario_id] = {
            'name': name,
            'description': description,
            'category': category,
            'objects': objects,
            'execution_order': execution_order,
            'is_custom': True
        }
        
        return scenario_id
    
    def get_negative_test_variations(self, object_type: str, field_name: str, field_type: str) -> List[Dict[str, Any]]:
        """
        Generate negative test data variations for a specific field.
        Useful for boundary testing.
        """
        variations = []
        
        # Common negative test cases based on field type
        if field_type in ['string', 'textarea']:
            variations.extend([
                {'value': '', 'case': 'empty_string'},
                {'value': ' ', 'case': 'whitespace_only'},
                {'value': 'A' * 256, 'case': 'exceeds_length'},
                {'value': '<script>alert("xss")</script>', 'case': 'xss_attempt'},
                {'value': "'; DROP TABLE Account; --", 'case': 'sql_injection'},
                {'value': '日本語テスト', 'case': 'unicode'},
                {'value': '!@#$%^&*()', 'case': 'special_chars'}
            ])
        elif field_type in ['double', 'currency', 'percent']:
            variations.extend([
                {'value': 0, 'case': 'zero'},
                {'value': -1, 'case': 'negative'},
                {'value': 999999999999, 'case': 'very_large'},
                {'value': 0.0001, 'case': 'very_small_decimal'}
            ])
        elif field_type == 'integer':
            variations.extend([
                {'value': 0, 'case': 'zero'},
                {'value': -1, 'case': 'negative'},
                {'value': 2147483647, 'case': 'max_int'},
                {'value': -2147483648, 'case': 'min_int'}
            ])
        elif field_type == 'date':
            variations.extend([
                {'value': '1900-01-01', 'case': 'very_old_date'},
                {'value': '2099-12-31', 'case': 'far_future_date'},
                {'value': '{{date:-365d}}', 'case': 'past_date'}
            ])
        elif field_type == 'email':
            variations.extend([
                {'value': 'invalid', 'case': 'no_at_symbol'},
                {'value': '@invalid.com', 'case': 'no_local_part'},
                {'value': 'test@', 'case': 'no_domain'},
                {'value': 'test@domain', 'case': 'no_tld'}
            ])
        elif field_type == 'phone':
            variations.extend([
                {'value': '', 'case': 'empty'},
                {'value': '123', 'case': 'too_short'},
                {'value': '1' * 50, 'case': 'too_long'}
            ])
        
        return variations


# Global instance
scenario_service = ScenarioService()

