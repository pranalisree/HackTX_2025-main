#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from parsers.schematic_parser import SchematicParser
from pathlib import Path

# Test with the exact same logic as the API
UPLOAD_DIR = Path("uploads")
file_path = UPLOAD_DIR / "demo.kicad_sch"

print(f"Testing with file path: {file_path}")
print(f"File exists: {file_path.exists()}")

parser = SchematicParser()
components, nets = parser.parse_file(str(file_path))
print(f"Components: {len(components)}, Nets: {len(nets)}")

if components:
    print("First component:", components[0])
else:
    print("No components found!")
