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
        elif file_path.suffix == '.kicad_sch':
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
            
            # Parse components section - need to handle nested parentheses
            comp_start = content.find('(components')
            if comp_start != -1:
                # Find the matching closing parenthesis
                paren_count = 0
                comp_end = comp_start
                for i, char in enumerate(content[comp_start:], comp_start):
                    if char == '(':
                        paren_count += 1
                    elif char == ')':
                        paren_count -= 1
                        if paren_count == 0:
                            comp_end = i + 1
                            break
                
                comp_text = content[comp_start:comp_end]
                components = self._extract_components_from_netlist(comp_text)
            
            # Parse nets section - need to handle nested parentheses
            nets_start = content.find('(nets')
            if nets_start != -1:
                # Find the matching closing parenthesis
                paren_count = 0
                nets_end = nets_start
                for i, char in enumerate(content[nets_start:], nets_start):
                    if char == '(':
                        paren_count += 1
                    elif char == ')':
                        paren_count -= 1
                        if paren_count == 0:
                            nets_end = i + 1
                            break
                
                nets_text = content[nets_start:nets_end]
                nets = self._extract_nets_from_netlist(nets_text)
            
        except Exception as e:
            raise Exception(f"Failed to parse netlist: {str(e)}")
        
        return components, nets
    
    def _parse_schematic(self, file_path: Path) -> Tuple[List[Dict], List[Dict]]:
        """Parse KiCad schematic file (.kicad_sch)"""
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
        
        # More flexible pattern to match component entries
        comp_pattern = r'\(comp\s+\(ref\s+([^)]+)\)\s+\(value\s+([^)]+)\)\s+\(footprint\s+([^)]+)\)\s+\(datasheet\s+([^)]+)\)\s+\(tstamp\s+([^)]+)\)\s+\(at\s+([^)]+)\)\s+\(path\s+([^)]+)\)\s+\(libsource\s+\(lib\s+([^)]+)\)\s+\(part\s+([^)]+)\)\s+\(description\s+([^)]+)\)\)\)'
        
        matches = re.findall(comp_pattern, comp_text)
        
        for match in matches:
            component = {
                'ref': match[0].strip('"'),
                'value': match[1].strip('"'),
                'footprint': match[2].strip('"'),
                'datasheet': match[3].strip('"'),
                'tstamp': match[4].strip('"'),
                'position': match[5].strip('"'),
                'path': match[6].strip('"'),
                'library': match[7].strip('"'),
                'part': match[8].strip('"'),
                'description': match[9].strip('"')
            }
            components.append(component)
        
        return components
    
    def _extract_nets_from_netlist(self, nets_text: str) -> List[Dict]:
        """Extract nets from netlist nets section"""
        nets = []
        
        # Find all net entries by looking for (net ...) patterns
        net_start = 0
        while True:
            net_start = nets_text.find('(net ', net_start)
            if net_start == -1:
                break
                
            # Find the matching closing parenthesis for this net
            paren_count = 0
            net_end = net_start
            for i, char in enumerate(nets_text[net_start:], net_start):
                if char == '(':
                    paren_count += 1
                elif char == ')':
                    paren_count -= 1
                    if paren_count == 0:
                        net_end = i + 1
                        break
            
            net_text = nets_text[net_start:net_end]
            
            # Extract net information
            code_match = re.search(r'\(code\s+(\d+)\)', net_text)
            name_match = re.search(r'\(name\s+([^)]+)\)', net_text)
            
            if code_match and name_match:
                net_code = int(code_match.group(1))
                net_name = name_match.group(1).strip('"')
                
                # Extract all nodes
                nodes = []
                node_matches = re.findall(r'\(ref\s+([^)]+)\)\s+\(pin\s+([^)]+)\)', net_text)
                
                for node_match in node_matches:
                    nodes.append({
                        'ref': node_match[0].strip('"'),
                        'pin': node_match[1].strip('"')
                    })
                
                net = {
                    'code': net_code,
                    'name': net_name,
                    'nodes': nodes
                }
                nets.append(net)
            
            net_start = net_end
        
        return nets
    
    def _extract_components_from_schematic(self, content: str) -> List[Dict]:
        """Extract components from schematic file content"""
        components = []
        
        # Find all symbol blocks by looking for (symbol ...) patterns
        symbol_start = 0
        while True:
            symbol_start = content.find('(symbol ', symbol_start)
            if symbol_start == -1:
                break
                
            # Find the matching closing parenthesis for this symbol
            paren_count = 0
            symbol_end = symbol_start
            for i, char in enumerate(content[symbol_start:], symbol_start):
                if char == '(':
                    paren_count += 1
                elif char == ')':
                    paren_count -= 1
                    if paren_count == 0:
                        symbol_end = i + 1
                        break
            
            symbol_text = content[symbol_start:symbol_end]
            
            # Extract properties from this symbol
            component = self._extract_symbol_properties(symbol_text)
            if component:
                components.append(component)
            
            symbol_start = symbol_end
        
        return components
    
    def _extract_symbol_properties(self, symbol_text: str) -> Dict:
        """Extract properties from a single symbol block"""
        component = {
            'lib_id': '',
            'ref': '',
            'value': '',
            'footprint': '',
            'datasheet': '',
            'position': '',
            'unit': 1,
            'uuid': ''
        }
        
        # Extract lib_id
        lib_id_match = re.search(r'\(lib_id\s+([^)]+)\)', symbol_text)
        if lib_id_match:
            component['lib_id'] = lib_id_match.group(1).strip('"')
        
        # Extract Reference property
        ref_match = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', symbol_text)
        if ref_match:
            component['ref'] = ref_match.group(1)
        
        # Extract Value property
        value_match = re.search(r'\(property\s+"Value"\s+"([^"]+)"', symbol_text)
        if value_match:
            component['value'] = value_match.group(1)
        
        # Extract Footprint property
        footprint_match = re.search(r'\(property\s+"Footprint"\s+"([^"]+)"', symbol_text)
        if footprint_match:
            component['footprint'] = footprint_match.group(1)
        
        # Extract Datasheet property
        datasheet_match = re.search(r'\(property\s+"Datasheet"\s+"([^"]+)"', symbol_text)
        if datasheet_match:
            component['datasheet'] = datasheet_match.group(1)
        
        # Extract position
        pos_match = re.search(r'\(at\s+([^)]+)\)', symbol_text)
        if pos_match:
            component['position'] = pos_match.group(1)
        
        # Extract unit
        unit_match = re.search(r'\(unit\s+(\d+)\)', symbol_text)
        if unit_match:
            component['unit'] = int(unit_match.group(1))
        
        # Extract UUID
        uuid_match = re.search(r'\(uuid\s+([^)]+)\)', symbol_text)
        if uuid_match:
            component['uuid'] = uuid_match.group(1)
        
        # Only return component if it has a reference (valid component)
        return component if component['ref'] else None
    
    def _extract_nets_from_schematic(self, content: str) -> List[Dict]:
        """Extract nets from schematic file content"""
        nets = []
        net_counter = 1
        
        # Extract net labels (named nets) first
        label_pattern = r'\(label\s+"([^"]+)"[^)]*?\)'
        label_matches = re.findall(label_pattern, content, re.DOTALL)
        
        # Create nets for labels
        for label_name in label_matches:
            net = {
                'code': net_counter,
                'name': label_name,
                'start_point': '',
                'end_point': '',
                'uuid': '',
                'type': 'label',
                'nodes': []  # Will be populated later if we can find connections
            }
            nets.append(net)
            net_counter += 1
        
        # Extract wire connections
        wire_pattern = r'\(wire[^)]*?\)'
        wire_matches = re.findall(wire_pattern, content, re.DOTALL)
        
        for wire_text in wire_matches:
            # Extract wire points
            pts_pattern = r'\(pts\s+\(xy\s+([^)]+)\)\s+\(xy\s+([^)]+)\)\)'
            pts_match = re.search(pts_pattern, wire_text)
            
            if pts_match:
                net = {
                    'code': net_counter,
                    'name': f'Net-{net_counter}',
                    'start_point': pts_match.group(1),
                    'end_point': pts_match.group(2),
                    'uuid': '',
                    'type': 'wire',
                    'nodes': []
                }
                
                # Extract UUID if present
                uuid_match = re.search(r'\(uuid\s+([^)]+)\)', wire_text)
                if uuid_match:
                    net['uuid'] = uuid_match.group(1)
                
                nets.append(net)
                net_counter += 1
        
        # Extract junction connections (these connect wires)
        junction_pattern = r'\(junction\s+\(at\s+([^)]+)\)[^)]*?\)'
        junction_matches = re.findall(junction_pattern, content, re.DOTALL)
        
        # Create nets for junctions
        for junction_pos in junction_matches:
            net = {
                'code': net_counter,
                'name': f'Net-{net_counter}',
                'start_point': junction_pos,
                'end_point': junction_pos,
                'uuid': '',
                'type': 'junction',
                'nodes': []
            }
            nets.append(net)
            net_counter += 1
        
        return nets
