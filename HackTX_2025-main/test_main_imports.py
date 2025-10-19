#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Test the imports exactly like main.py does
try:
    from parsers.schematic_parser import SchematicParser
    from ai.gemini_client import GeminiClient
    from eda.pcb_generator import PCBGenerator
    print("All imports successful!")
    
    # Test the parser
    parser = SchematicParser()
    components, nets = parser.parse_file('uploads/demo.kicad_sch')
    print(f"Parser test - Components: {len(components)}, Nets: {len(nets)}")
    
    if components:
        print("First component:", components[0])
    
except ImportError as e:
    print(f"Import failed: {e}")
    # Create dummy classes for testing
    class SchematicParser:
        def parse_file(self, file_path): 
            print("Using dummy SchematicParser")
            return [], []
    class GeminiClient:
        async def suggest_footprints(self, components): return {}
    class PCBGenerator:
        def generate_board(self, **kwargs): return "dummy_output.kicad_pcb"
    
    parser = SchematicParser()
    components, nets = parser.parse_file('uploads/demo.kicad_sch')
    print(f"Dummy parser test - Components: {len(components)}, Nets: {len(nets)}")
