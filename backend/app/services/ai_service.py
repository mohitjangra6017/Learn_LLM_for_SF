try:
    import google.generativeai as genai
except ImportError:
    genai = None
except AttributeError:
    # Python 3.9 compatibility (importlib issue)
    genai = None

from typing import Dict, Any
import json
import os
from openai import OpenAI
from app.models.blueprint import Blueprint

class AIService:
    def __init__(self):
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.gemini_key = os.getenv("GEMINI_API_KEY")
        self.client_type = None
        
        # Initialize both clients if available (for fallback support)
        if self.gemini_key and genai:
            genai.configure(api_key=self.gemini_key)
            self.gemini_model = genai.GenerativeModel('gemini-flash-latest')
            self.client_type = "GEMINI"
        
        if self.openai_key:
            self.client = OpenAI(api_key=self.openai_key)
            # Only set as primary if Gemini not available
            if not self.client_type:
                self.client_type = "OPENAI"

    def generate_blueprint(self, user_prompt: str, org_metadata: Dict[str, Any], template_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Generates a Data Blueprint connecting User Prompt + Org Metadata.
        Supports OpenAI and Gemini with automatic fallback.
        """
        if not self.client_type:
            raise Exception("AI Intelligence Unavailable: Please provide OPENAI_API_KEY or GEMINI_API_KEY in the environment.")

        system_prompt = self._build_system_prompt(org_metadata, template_data)
        
        # Try Gemini first if available, fallback to OpenAI on quota/rate limit errors
        if self.client_type == "GEMINI":
            try:
                return self._generate_gemini(system_prompt, user_prompt)
            except Exception as e:
                error_msg = str(e)
                # Check for quota/rate limit errors
                if "429" in error_msg or "quota" in error_msg.lower() or "rate limit" in error_msg.lower() or "insufficient_quota" in error_msg.lower():
                    # Fallback to OpenAI if available
                    if self.openai_key:
                        print("⚠️  Gemini quota exceeded, falling back to OpenAI...")
                        try:
                            return self._generate_openai(system_prompt, user_prompt)
                        except Exception as openai_error:
                            openai_error_msg = str(openai_error)
                            # Check if OpenAI also has quota issues
                            if "429" in openai_error_msg or "quota" in openai_error_msg.lower() or "insufficient_quota" in openai_error_msg.lower():
                                raise Exception("Both AI providers (Gemini and OpenAI) have exceeded their quotas. Please wait and try again later, or check your API billing/usage limits.")
                            # Re-raise other OpenAI errors
                            raise
                    else:
                        raise Exception(f"Gemini quota exceeded. Please wait or add OPENAI_API_KEY for fallback. Error: {error_msg}")
                # Re-raise other errors
                raise
        else:
            return self._generate_openai(system_prompt, user_prompt)

    def _generate_openai(self, system_prompt, user_prompt):
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o", 
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2
            )
            content = response.choices[0].message.content
            blueprint_json = json.loads(content)
            
            # Validate schema
            blueprint = Blueprint(**blueprint_json)
            validation_result = blueprint.validate_schema_strict()
            
            if not validation_result["valid"]:
                errors = "; ".join(validation_result["errors"])
                raise Exception(f"Blueprint schema validation failed: {errors}")
            
            if validation_result["warnings"]:
                warnings = "; ".join(validation_result["warnings"])
                print(f"⚠️  Blueprint validation warnings: {warnings}")
            
            return blueprint.dict()
        except json.JSONDecodeError as e:
            raise Exception(f"Failed to parse AI response as JSON: {str(e)}. Response: {content[:200]}")
        except Exception as e:
            error_str = str(e)
            # Preserve quota/rate limit errors for fallback logic
            if "429" in error_str or "quota" in error_str.lower() or "insufficient_quota" in error_str.lower() or "rate limit" in error_str.lower():
                raise Exception(f"OpenAI quota/rate limit exceeded: {error_str}")
            raise Exception(f"OpenAI generation failed: {error_str}")

    def _generate_gemini(self, system_prompt, user_prompt):
        try:
            # Gemini specific handling
            full_prompt = f"{system_prompt}\n\nUSER REQUEST: {user_prompt}\n\nPlease output ONLY valid JSON."
            
            response = self.gemini_model.generate_content(
                full_prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            
            result_text = response.text
            if result_text.startswith("```json"):
                result_text = result_text[7:]
            if result_text.endswith("```"):
                result_text = result_text[:-3]
                
            blueprint_json = json.loads(result_text)
            
            # Validate schema
            blueprint = Blueprint(**blueprint_json)
            validation_result = blueprint.validate_schema_strict()
            
            if not validation_result["valid"]:
                errors = "; ".join(validation_result["errors"])
                raise Exception(f"Blueprint schema validation failed: {errors}")
            
            if validation_result["warnings"]:
                warnings = "; ".join(validation_result["warnings"])
                print(f"⚠️  Blueprint validation warnings: {warnings}")
            
            return blueprint.dict()
        except json.JSONDecodeError as e:
            raise Exception(f"Failed to parse Gemini response as JSON: {str(e)}. Response: {result_text[:200]}")
        except Exception as e:
            error_str = str(e)
            # Preserve quota/rate limit errors for fallback logic
            if "429" in error_str or "quota" in error_str.lower() or "rate limit" in error_str.lower():
                raise Exception(f"Gemini quota/rate limit exceeded: {error_str}")
            raise Exception(f"Gemini generation failed: {error_str}")

    def correct_data_error(self, obj_type: str, record_data: Dict[str, Any], error_msg: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Uses AI to correct a data creation error.
        Returns corrected record data or None if correction fails.
        """
        if not self.client_type:
            return None
        
        prompt = f"""
        A Salesforce data creation error occurred.
        
        Error Message: {error_msg}
        
        Object Type: {obj_type}
        Original Record Data: {json.dumps(record_data, indent=2)}
        
        Instructions:
        - Identify the root cause of the error
        - Modify only the minimum required fields to fix the issue
        - Preserve all other field values
        - Ensure validation rules are satisfied
        - Use only valid picklist values
        - Return ONLY the corrected record data as JSON object with field-value pairs
        
        Output format (JSON only, no explanation):
        {{"FieldName": "CorrectedValue", "OtherField": "Value"}}
        """
        
        try:
            if self.client_type == "GEMINI":
                full_prompt = f"{prompt}\n\nPlease output ONLY valid JSON."
                response = self.gemini_model.generate_content(
                    full_prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                result_text = response.text
                if result_text.startswith("```json"):
                    result_text = result_text[7:]
                if result_text.endswith("```"):
                    result_text = result_text[:-3]
                corrected = json.loads(result_text)
                return corrected
            else:
                response = self.client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "You are a Salesforce data correction expert. Return only valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.1
                )
                content = response.choices[0].message.content
                corrected = json.loads(content)
                return corrected
        except Exception as e:
            print(f"AI correction failed: {str(e)}")
            return None

    def _build_system_prompt(self, metadata: Any, template_data: Dict[str, Any] = None) -> str:
        """
        Creates the System Prompt injecting standard instructions + Org Schema + Relationships + Validation Rules.
        Optimized per Phase 6: AI Prompt Engineering Guide.
        'metadata' can be a single object describe or a list of describes.
        """
        if isinstance(metadata, dict):
            metadatas = [metadata]
        else:
            metadatas = metadata

        context_parts = []
        required_fields_context = []
        validation_rules_context = []
        picklist_context_parts = []
        picklist_dependencies_context = []
        relationship_context = []
        
        for meta in metadatas:
            obj_name = meta.get("name", "UnknownObject")
            fields_list = meta.get("fields", [])
            
            # Separate required and optional fields
            required_fields = []
            optional_fields = []
            picklist_fields = {}
            reference_fields = []
            
            for f in fields_list:
                field_name = f['name']
                field_type = f.get('type', '')
                is_createable = f.get('createable', True)
                is_nillable = f.get('nillable', True)
                is_default = f.get('defaultedOnCreate', False)
                
                if not is_createable:
                    continue
                    
                # Track relationships
                if field_type == 'reference':
                    ref_to = f.get('referenceTo', [])
                    if ref_to:
                        reference_fields.append({
                            'field': field_name,
                            'referenceTo': ref_to[0] if len(ref_to) == 1 else ref_to,
                            'required': not is_nillable and not is_default
                        })
                
                # Track picklist values
                if field_type in ['picklist', 'multipicklist']:
                    values = [pv.get('value') for pv in f.get('picklistValues', []) if pv.get('active', True)]
                    if values:
                        picklist_fields[field_name] = values[:15]  # Limit to 15 values for context
                
                # Categorize required vs optional
                if not is_nillable and not is_default and is_createable:
                    required_fields.append(field_name)
                elif is_createable:
                    optional_fields.append(field_name)
            
            # Build field summary with more detail
            context_parts.append(f"### Object: {obj_name}\n- Required Fields: {', '.join(required_fields[:20]) if required_fields else 'None'}\n- Key Optional Fields: {', '.join(optional_fields[:15])}...")
            
            if required_fields:
                required_fields_context.append(f"**{obj_name}** requires: {', '.join(required_fields)}")
            
            if picklist_fields:
                picklist_text = []
                for pf_name, pf_values in list(picklist_fields.items())[:10]:
                    picklist_text.append(f"  - {pf_name}: [{', '.join(pf_values[:8])}{'...' if len(pf_values) > 8 else ''}]")
                picklist_context_parts.append(f"**{obj_name}** Picklists:\n" + "\n".join(picklist_text))
            
            if reference_fields:
                ref_text = []
                for rf in reference_fields:
                    req_mark = "(required)" if rf['required'] else "(optional)"
                    ref_text.append(f"  - {rf['field']} -> {rf['referenceTo']} {req_mark}")
                relationship_context.append(f"**{obj_name}** Relationships:\n" + "\n".join(ref_text))
            
            # Include validation rules if available
            if "validationRules" in meta and meta["validationRules"]:
                rules = meta["validationRules"]
                rules_text = []
                for rule in rules[:10]:  # Limit rules for context
                    if rule.get("active", True):
                        rule_name = rule.get('fullName', 'Unknown')
                        error_msg = rule.get('errorMessage', 'No message')
                        formula = rule.get('errorConditionFormula', '')[:100]  # Truncate formula
                        rules_text.append(f"  - **{rule_name}**: {error_msg}")
                        if formula:
                            rules_text.append(f"    Condition: `{formula}...`")
                if rules_text:
                    validation_rules_context.append(f"**{obj_name}** Validation Rules:\n" + "\n".join(rules_text))
            
            # Include picklist dependencies if available
            if "picklistDependencies" in meta and meta["picklistDependencies"]:
                deps = meta["picklistDependencies"]
                deps_text = []
                for dep_field, dep_info in list(deps.items())[:5]:  # Limit dependencies
                    controlling_field = dep_info.get("controllingField")
                    dependency_map = dep_info.get("dependencyMap", {})
                    if controlling_field and dependency_map:
                        deps_text.append(f"  - {dep_field} depends on {controlling_field}:")
                        for ctrl_value, dep_values in list(dependency_map.items())[:5]:
                            deps_text.append(f"    - When {controlling_field}='{ctrl_value}': [{', '.join(dep_values[:5])}{'...' if len(dep_values) > 5 else ''}]")
                if deps_text:
                    picklist_dependencies_context.append(f"**{obj_name}** Dependencies:\n" + "\n".join(deps_text))

        schema_context = "\n\n".join(context_parts)
        
        required_context = ""
        if required_fields_context:
            required_context = f"\n\n### REQUIRED FIELDS (MUST be populated):\n" + "\n".join(required_fields_context) + "\n"
        
        validation_context = ""
        if validation_rules_context:
            validation_context = f"\n\n### VALIDATION RULES (Data MUST satisfy these):\n" + "\n\n".join(validation_rules_context) + "\n"
        
        picklist_context = ""
        if picklist_context_parts:
            picklist_context = f"\n\n### PICKLIST VALUES (Use ONLY these values):\n" + "\n\n".join(picklist_context_parts) + "\n"
        
        dep_context = ""
        if picklist_dependencies_context:
            dep_context = f"\n\n### PICKLIST DEPENDENCIES (Value combinations MUST match):\n" + "\n\n".join(picklist_dependencies_context) + "\n"
        
        rel_context = ""
        if relationship_context:
            rel_context = f"\n\n### RELATIONSHIPS:\n" + "\n\n".join(relationship_context) + "\n"
        
        template_context = ""
        if template_data:
            template_context = f"\n\n### REFERENCE TEMPLATE (Base your data on this pattern):\n```json\n{json.dumps(template_data, indent=2)}\n```\n"

        # Optimized prompt per Phase 6 guidelines
        prompt = f"""# ROLE
You are an expert Salesforce Data Architect specializing in test data generation.
Your task is to generate a valid JSON Data Blueprint that can create Salesforce records.

# ORG METADATA
{schema_context}
{required_context}
{validation_context}
{picklist_context}
{dep_context}
{rel_context}
{template_context}

# RELATIONSHIP RULES (CRITICAL)
1. **Parent-First Order**: Parent objects MUST appear before children in execution_order
2. **Reference Syntax**: Use `{{{{ObjectType.Id}}}}` to reference parent record IDs
   - Example: `"AccountId": "{{{{Account.Id}}}}"`
3. **Index Matching**: When count > 1, child records link to parent by index
   - 3 Accounts + 3 Contacts = Contact[0]->Account[0], Contact[1]->Account[1], etc.

# DATA GENERATION RULES
1. **Required Fields**: All required fields MUST have values
2. **Picklist Values**: Use ONLY the picklist values listed above
3. **Validation Rules**: Generated data MUST satisfy all validation rules
4. **Dependent Picklists**: Match controlling field values with valid dependent values
5. **Unique Values**: Use `{{{{index}}}}` placeholder for unique values (e.g., "Test {{{{index}}}}")
6. **Realistic Data**: Use realistic, professional test data values
7. **Email Format**: Use valid email format (e.g., test{{{{index}}}}@example.com)
8. **Phone Format**: Use valid phone format (e.g., +1-555-0100)

# OUTPUT SCHEMA (Strict JSON)
```json
{{
  "scenarioName": "Brief scenario description",
  "summary": "Detailed description of what will be created",
  "objects": [
    {{
      "type": "SObjectAPIName",
      "count": 1,
      "fields": {{
        "FieldAPIName": "Value or {{{{template}}}}"
      }}
    }}
  ],
  "execution_order": ["ParentObject", "ChildObject"],
  "lifecycle": {{
    "cleanupTag": "TEST_DATA_TAG",
    "autoCleanup": true,
    "cleanupAfterHours": 24
  }},
  "execution": {{
    "rollbackOnFailure": false
  }}
}}
```

# GUARDRAILS
- Output ONLY valid JSON (no markdown, no explanation)
- All object types must exist in the org metadata
- All fields must be createable
- All picklist values must be from the allowed list
- Execution order must respect parent-child dependencies
- Count must be a positive integer
"""
        return prompt
