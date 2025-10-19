"""
Schematic parser for KiCad files
Handles .sch and .net file parsing
"""

import os
import re
from pathlib import Path
from typing import List, Dict, Tuple, Any

class SchematicParser:
    """Parser for KiCad schematic and netlist files"""
    
    def __init__(self):
        self.components = []
        self.nets = []
    
    def parse_file(self, file_path: str) -> Tuple[List[Dict], List[Dict]]:
        """Parse a KiCad schematic or netlist file"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if file_path.suffix == '.net':
            return self._parse_netlist(file_path)
        elif file_path.suffix == '.sch':
            return self._parse_schematic(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_path.suffix}")
    
    def _parse_netlist(self, file_path: Path) -> Tuple[List[Dict], List[Dict]]:
        """Parse KiCad netlist file (.net)"""
        components = []
        nets = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse components section
            comp_section = re.search(r'\(components\s+(.*?)\)', content, re.DOTALL)
            if comp_section:
                comp_text = comp_section.group(1)
                components = self._extract_components_from_netlist(comp_text)
            
            # Parse nets section
            nets_section = re.search(r'\(nets\s+(.*?)\)', content, re.DOTALL)
            if nets_section:
                nets_text = nets_section.group(1)
                nets = self._extract_nets_from_netlist(nets_text)
            
        except Exception as e:
            raise Exception(f"Failed to parse netlist: {str(e)}")
        
        return components, nets
    
    def _parse_schematic(self, file_path: Path) -> Tuple[List[Dict], List[Dict]]:
        """Parse KiCad schematic file (.sch)"""
        components = []
        nets = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract components from schematic
            components = self._extract_components_from_schematic(content)
            
            # Extract nets from schematic
            nets = self._extract_nets_from_schematic(content)
            
        except Exception as e:
            raise Exception(f"Failed to parse schematic: {str(e)}")
        
        return components, nets
    
    def _extract_components_from_netlist(self, comp_text: str) -> List[Dict]:
        """Extract components from netlist component section"""
        components = []
        
        # Pattern to match component entries
        comp_pattern = r'\(comp\s+\(ref\s+(\w+)\)\s+\(value\s+([^)]+)\)\s+\(footprint\s+([^)]+)\)\s+\(datasheet\s+([^)]+)\)\s+\(tstamp\s+([^)]+)\)\s+\(at\s+([^)]+)\)\s+\(path\s+([^)]+)\)\s+\(libsource\s+\(lib\s+([^)]+)\)\s+\(part\s+([^)]+)\)\s+\(description\s+([^)]+)\)\)\)'
        
        matches = re.findall(comp_pattern, comp_text)
        
        for match in matches:
            component = {
                'ref': match[0],
                'value': match[1],
                'footprint': match[2],
                'datasheet': match[3],
                'tstamp': match[4],
                'position': match[5],
                'path': match[6],
                'library': match[7],
                'part': match[8],
                'description': match[9]
            }
            components.append(component)
        
        return components
    
    def _extract_nets_from_netlist(self, nets_text: str) -> List[Dict]:
        """Extract nets from netlist nets section"""
        nets = []
        
        # Pattern to match net entries
        net_pattern = r'\(net\s+\(code\s+(\d+)\)\s+\(name\s+([^)]+)\)\s+\(node\s+(.*?)\)\)'
        
        matches = re.findall(net_pattern, nets_text, re.DOTALL)
        
        for match in matches:
            net_code = int(match[0])
            net_name = match[1]
            nodes_text = match[2]
            
            # Extract nodes from net
            nodes = []
            node_pattern = r'\(ref\s+(\w+)\)\s+\(pin\s+([^)]+)\)'
            node_matches = re.findall(node_pattern, nodes_text)
            
            for node_match in node_matches:
                nodes.append({
                    'ref': node_match[0],
                    'pin': node_match[1]
                })
            
            net = {
                'code': net_code,
                'name': net_name,
                'nodes': nodes
            }
            nets.append(net)
        
        return nets
    
    def _extract_components_from_schematic(self, content: str) -> List[Dict]:
        """Extract components from schematic file content"""
        components = []
        
        # Pattern to match component symbols
        comp_pattern = r'\(symbol\s+\(lib_id\s+([^)]+)\)\s+\(at\s+([^)]+)\)\s+\(unit\s+(\d+)\)\s+\(in_bom\s+yes\)\s+\(on_board\s+yes\)\s+\(uuid\s+([^)]+)\)\s+\(property\s+"Reference"\s+"([^"]+)"\s+\(at\s+([^)]+)\)\s+\(uuid\s+([^)]+)\)\)\s+\(property\s+"Value"\s+"([^"]+)"\s+\(at\s+([^)]+)\)\s+\(uuid\s+([^)]+)\)\)\s+\(property\s+"Footprint"\s+"([^"]+)"\s+\(at\s+([^)]+)\)\s+\(uuid\s+([^)]+)\)\)\s+\(property\s+"Datasheet"\s+"([^"]+)"\s+\(at\s+([^)]+)\)\s+\(uuid\s+([^)]+)\)\)\s+\(property\s+"ki_keywords"\s+"([^"]+)"\s+\(at\s+([^)]+)\)\s+\(uuid\s+([^)]+)\)\)\s+\(property\s+"ki_description"\s+"([^"]+)"\s+\(at\s+([^)]+)\)\s+\(uuid\s+([^)]+)\)\)\)'
        
        matches = re.findall(comp_pattern, content)
        
        for match in matches:
            component = {
                'lib_id': match[0],
                'position': match[1],
                'unit': int(match[2]),
                'uuid': match[3],
                'ref': match[4],
                'value': match[7],
                'footprint': match[10],
                'datasheet': match[13],
                'keywords': match[16],
                'description': match[19]
            }
            components.append(component)
        
        return components
    
    def _extract_nets_from_schematic(self, content: str) -> List[Dict]:
        """Extract nets from schematic file content"""
        nets = []
        
        # Pattern to match wire connections
        wire_pattern = r'\(wire\s+\(pts\s+\(xy\s+([^)]+)\)\s+\(xy\s+([^)]+)\)\)\s+\(stroke\s+\(width\s+0\)\s+\(type\s+default\)\s+\(color\s+0\s+0\s+0\s+0\)\)\s+\(uuid\s+([^)]+)\)\)'
        
        matches = re.findall(wire_pattern, content)
        
        for i, match in enumerate(matches):
            net = {
                'code': i + 1,
                'name': f'Net-{i+1}',
                'start_point': match[0],
                'end_point': match[1],
                'uuid': match[2]
            }
            nets.append(net)
        
        return nets
