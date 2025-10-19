#!/usr/bin/env python3
"""
Debug the schematic parser
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from parsers.schematic_parser import SchematicParser
import re

def debug_parser():
    parser = SchematicParser()
    
    # Read the file content
    with open('example_netlist.net', 'r') as f:
        content = f.read()
    
    print("File content preview:")
    print(content[:500])
    print("...")
    
    # Test the regex patterns
    comp_section = re.search(r'\(components\s+(.*?)\)', content, re.DOTALL)
    if comp_section:
        comp_text = comp_section.group(1)
        print(f"\nComponents section found: {len(comp_text)} characters")
        print("Components section preview:")
        print(comp_text[:200])
        
        # Test component pattern
        comp_pattern = r'\(comp\s+\(ref\s+([^)]+)\)\s+\(value\s+([^)]+)\)\s+\(footprint\s+([^)]+)\)\s+\(datasheet\s+([^)]+)\)\s+\(tstamp\s+([^)]+)\)\s+\(at\s+([^)]+)\)\s+\(path\s+([^)]+)\)\s+\(libsource\s+\(lib\s+([^)]+)\)\s+\(part\s+([^)]+)\)\s+\(description\s+([^)]+)\)\)\)'
        matches = re.findall(comp_pattern, comp_text)
        print(f"\nComponent matches found: {len(matches)}")
        for i, match in enumerate(matches):
            print(f"  Match {i+1}: {match[0]} = {match[1]}")
    else:
        print("\nNo components section found!")

if __name__ == "__main__":
    debug_parser()
