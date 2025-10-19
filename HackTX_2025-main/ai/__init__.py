"""
Gemini AI client for footprint suggestions
"""

import json
import os
from typing import List, Dict, Any
import google.generativeai as genai

class GeminiClient:
    """Client for interacting with Google's Gemini AI API"""
    
    def __init__(self):
        self.api_key = os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-pro')
    
    async def suggest_footprints(self, components: List[Dict]) -> Dict[str, str]:
        """Suggest footprints for a list of components using Gemini AI"""
        
        # Prepare component information for AI
        component_info = []
        for comp in components:
            info = {
                'reference': comp.get('ref', ''),
                'value': comp.get('value', ''),
                'description': comp.get('description', ''),
                'current_footprint': comp.get('footprint', '')
            }
            component_info.append(info)
        
        # Create prompt for Gemini
        prompt = self._create_footprint_prompt(component_info)
        
        try:
            # Call Gemini API
            response = self.model.generate_content(prompt)
            
            # Parse response
            suggestions = self._parse_footprint_response(response.text)
            
            return suggestions
            
        except Exception as e:
            raise Exception(f"Gemini API call failed: {str(e)}")
    
    def _create_footprint_prompt(self, components: List[Dict]) -> str:
        """Create a prompt for Gemini to suggest footprints"""
        
        prompt = f"""
You are an expert PCB designer. I need you to suggest appropriate KiCad footprints for the following electronic components.

For each component, suggest a footprint that:
1. Matches the component's physical package type
2. Is commonly used in modern PCB design
3. Follows KiCad footprint naming conventions
4. Is appropriate for the component's value/specifications

Components to analyze:
{json.dumps(components, indent=2)}

Please respond with a JSON object where:
- Keys are component references (e.g., "R1", "U1", "C1")
- Values are KiCad footprint names (e.g., "Resistor_SMD:R_0603", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")

Example response format:
{{
    "R1": "Resistor_SMD:R_0603",
    "R2": "Resistor_SMD:R_0805",
    "C1": "Capacitor_SMD:C_0603",
    "U1": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "LED1": "LED_SMD:LED_0603"
}}

Common footprint patterns:
- Resistors: Resistor_SMD:R_0603, Resistor_SMD:R_0805, Resistor_SMD:R_1206
- Capacitors: Capacitor_SMD:C_0603, Capacitor_SMD:C_0805, Capacitor_SMD:C_1206
- ICs: Package_SO:SOIC-8_3.9x4.9mm_P1.27mm, Package_QFP:TQFP-32_7x7mm_P0.8mm
- LEDs: LED_SMD:LED_0603, LED_SMD:LED_0805
- Connectors: Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical

Respond only with the JSON object, no additional text.
"""
        
        return prompt
    
    def _parse_footprint_response(self, response_text: str) -> Dict[str, str]:
        """Parse Gemini's response and extract footprint suggestions"""
        
        try:
            # Clean the response text
            cleaned_text = response_text.strip()
            
            # Remove any markdown formatting if present
            if cleaned_text.startswith('```json'):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.endswith('```'):
                cleaned_text = cleaned_text[:-3]
            
            # Parse JSON
            suggestions = json.loads(cleaned_text)
            
            # Validate that it's a dictionary with string values
            if not isinstance(suggestions, dict):
                raise ValueError("Response is not a dictionary")
            
            for key, value in suggestions.items():
                if not isinstance(value, str):
                    raise ValueError(f"Value for {key} is not a string")
            
            return suggestions
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON response: {str(e)}")
        except Exception as e:
            raise ValueError(f"Failed to parse response: {str(e)}")
    
    def get_footprint_suggestions_for_component(self, component: Dict) -> str:
        """Get footprint suggestion for a single component"""
        
        prompt = f"""
Suggest a KiCad footprint for this electronic component:

Reference: {component.get('ref', 'Unknown')}
Value: {component.get('value', 'Unknown')}
Description: {component.get('description', 'Unknown')}
Current Footprint: {component.get('footprint', 'None')}

Respond with only the footprint name (e.g., "Resistor_SMD:R_0603").
"""
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            raise Exception(f"Failed to get footprint suggestion: {str(e)}")
