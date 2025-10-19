"""
PCB generator using KiCad's pcbnew API
"""

import os
import sys
from pathlib import Path
from typing import List, Dict, Any

# Try to import KiCad modules, fallback to dummy implementations if not available
try:
    import pcbnew
    import wx
    KICAD_AVAILABLE = True
except ImportError:
    KICAD_AVAILABLE = False
    print("Warning: KiCad Python modules not available. PCB generation will be limited.")

class PCBGenerator:
    """Generator for creating PCB layouts using KiCad's pcbnew API"""
    
    def __init__(self):
        self.board = None
        self.output_dir = Path("outputs")
        self.output_dir.mkdir(exist_ok=True)
    
    def generate_board(self, components: List[Dict], nets: List[Dict], 
                      footprint_suggestions: Dict[str, str], 
                      board_name: str = "auto_generated_board") -> str:
        """Generate a PCB board with components placed"""
        
        if not KICAD_AVAILABLE:
            # Create a minimal .kicad_pcb file when KiCad is not available
            filename = f"{board_name}.kicad_pcb"
            output_path = self.output_dir / filename
            self._create_minimal_pcb_file(output_path, components, nets, footprint_suggestions)
            return str(output_path)
        
        try:
            # Initialize wx application (required for pcbnew)
            if not wx.GetApp():
                app = wx.App(False)
            
            # Create new board
            self.board = pcbnew.BOARD()
            self.board.SetTitle(board_name)
            
            # Set board properties
            self._setup_board_properties()
            
            # Add components to board (must happen before net assignment)
            self._add_components(components, footprint_suggestions)
            
            # Add nets to board AND wire the components (CRITICAL FIX)
            self._add_nets(nets)
            
            # Place components in a simple grid layout
            self._place_components_grid()
            
            # Save board
            output_path = self._save_board(board_name)
            
            return str(output_path)
            
        except Exception as e:
            raise Exception(f"PCB generation failed: {str(e)}")
    
    def _generate_text_board(self, components: List[Dict], nets: List[Dict], 
                           footprint_suggestions: Dict[str, str], board_name: str) -> str:
        """Generate a text-based board representation when KiCad is not available"""
        
        # Create a simple text file with board information
        filename = f"{board_name}_board_info.txt"
        output_path = self.output_dir / filename
        
        with open(output_path, 'w') as f:
            f.write(f"PCB Board: {board_name}\n")
            f.write("=" * 50 + "\n\n")
            
            f.write(f"Components ({len(components)}):\n")
            f.write("-" * 30 + "\n")
            for comp in components:
                f.write(f"  {comp.get('ref', 'N/A')}: {comp.get('value', 'N/A')} ({comp.get('lib_id', 'N/A')})\n")
                if comp.get('footprint'):
                    f.write(f"    Footprint: {comp['footprint']}\n")
                elif comp.get('ref') in footprint_suggestions:
                    f.write(f"    Suggested Footprint: {footprint_suggestions[comp.get('ref')]}\n")
                else:
                    # Show what footprint would be used
                    default_footprint = self._get_default_footprint(comp.get('value', ''), comp.get('lib_id', ''))
                    f.write(f"    Default Footprint: {default_footprint}\n")
            
            f.write(f"\nNets ({len(nets)}):\n")
            f.write("-" * 30 + "\n")
            for net in nets:
                f.write(f"  {net.get('name', 'N/A')} (Code: {net.get('code', 'N/A')})\n")
                if net.get('type') == 'label':
                    f.write(f"    Type: Label\n")
                elif net.get('type') == 'wire':
                    f.write(f"    Type: Wire\n")
                elif net.get('type') == 'junction':
                    f.write(f"    Type: Junction\n")
                else:
                    f.write(f"    Points: {net.get('start_point', 'N/A')} -> {net.get('end_point', 'N/A')}\n")
                
                # Show nodes if available
                if net.get('nodes'):
                    f.write(f"    Connected to: ")
                    node_refs = [f"{node['ref']}.{node['pin']}" for node in net['nodes']]
                    f.write(", ".join(node_refs) + "\n")
            
            f.write(f"\nFootprint Suggestions:\n")
            f.write("-" * 30 + "\n")
            for ref, footprint in footprint_suggestions.items():
                f.write(f"  {ref}: {footprint}\n")
            
            f.write(f"\nNote: This is a text representation because KiCad Python modules are not available.\n")
            f.write(f"To generate actual PCB files, install KiCad and its Python bindings.\n")
            f.write(f"\nInstallation instructions:\n")
            f.write(f"1. Install KiCad from https://kicad.org/download/\n")
            f.write(f"2. Ensure Python bindings are installed\n")
            f.write(f"3. Restart the application\n")
        
        return str(output_path)
    
    def _setup_board_properties(self):
        """Set up basic board properties"""
        if not KICAD_AVAILABLE:
            return
            
        # Set board size (100mm x 100mm)
        board_width = pcbnew.FromMM(100)
        board_height = pcbnew.FromMM(100)
        
        # Create board outline
        outline = pcbnew.SHAPE_POLY_SET()
        outline.NewOutline()
        outline.Append(pcbnew.VECTOR2I(0, 0))
        outline.Append(pcbnew.VECTOR2I(board_width, 0))
        outline.Append(pcbnew.VECTOR2I(board_width, board_height))
        outline.Append(pcbnew.VECTOR2I(0, board_height))
        outline.Append(pcbnew.VECTOR2I(0, 0))
        
        # Add outline to board
        self.board.SetBoardPolygon(outline)
    
    def _add_components(self, components: List[Dict], footprint_suggestions: Dict[str, str]):
        """Add components (footprints) to the board"""
        if not KICAD_AVAILABLE:
            return
            
        for comp in components:
            ref = comp.get('ref', '')
            value = comp.get('value', '')
            
            # Priority order for footprint selection:
            # 1. Footprint from schematic (if specified)
            # 2. AI suggestion
            # 3. Default based on component type
            footprint_name = None
            
            # First check if footprint is specified in the schematic
            if comp.get('footprint') and comp.get('footprint').strip():
                footprint_name = comp.get('footprint').strip()
            # Then check AI suggestions
            elif ref in footprint_suggestions:
                footprint_name = footprint_suggestions[ref]
            # Finally use intelligent defaults based on component type
            else:
                footprint_name = self._get_default_footprint(value, comp.get('lib_id', ''))
            
            try:
                # Create footprint
                footprint = pcbnew.FOOTPRINT(self.board)
                footprint.SetFPID(pcbnew.LIB_ID(footprint_name))
                footprint.SetReference(ref)
                footprint.SetValue(value)
                
                # Add to board
                self.board.Add(footprint)
                
            except Exception as e:
                print(f"Warning: Failed to add component {ref} with footprint {footprint_name}: {str(e)}")
                # Try with a basic default footprint
                try:
                    footprint = pcbnew.FOOTPRINT(self.board)
                    footprint.SetFPID(pcbnew.LIB_ID('Resistor_SMD:R_0603'))
                    footprint.SetReference(ref)
                    footprint.SetValue(value)
                    self.board.Add(footprint)
                    print(f"Added component {ref} with fallback footprint")
                except Exception as e2:
                    print(f"Failed to add component {ref} even with fallback: {str(e2)}")
                    continue
    
    def _add_nets(self, nets: List[Dict]):
        """
        Add nets to the board's netlist AND assign component pads to them.
        This is the fixed implementation for electrical connectivity.
        """
        if not KICAD_AVAILABLE:
            return
            
        net_objects = {}
        
        # Pass 1: Create all NETINFO_ITEM objects and a net name lookup dictionary
        for net_info in nets:
            net_name = net_info.get('name', '')
            net_code = net_info.get('code', 0)
            
            if not net_name or net_name.startswith('Net-'): # Skip auto-generated net names if actual names exist
                continue

            try:
                net = pcbnew.NETINFO_ITEM(self.board, net_name, net_code)
                self.board.Add(net)
                net_objects[net_name] = net
            except Exception as e:
                print(f"Warning: Failed to create net {net_name}: {str(e)}")
                continue
                
        # Handle 'Net-' wires from schematic for unconnected tracks that still need a net object
        for i, net_info in enumerate(nets):
            net_name = net_info.get('name', f'Net-{i+1}')
            if net_name not in net_objects:
                try:
                    # Create net object if it's new (even if auto-named)
                    net = pcbnew.NETINFO_ITEM(self.board, net_name, net_info.get('code', i + 1))
                    self.board.Add(net)
                    net_objects[net_name] = net
                except Exception as e:
                    print(f"Warning: Failed to create temporary net {net_name}: {str(e)}")
                    continue


        # Pass 2: Iterate over the parsed nets data to perform the wiring
        all_footprints = self.board.GetFootprints()
        footprint_map = {fp.GetReference(): fp for fp in all_footprints}
        
        for net_info in nets:
            net_name = net_info.get('name', '')
            nodes = net_info.get('nodes', [])
            net_object = net_objects.get(net_name)

            if not net_object:
                continue

            for node in nodes:
                ref = node['ref']
                pin = node['pin']
                
                footprint = footprint_map.get(ref)
                if not footprint:
                    continue

                # KiCad uses pad name (string) to identify pins on the footprint object
                pad = footprint.FindPadByName(pin)
                
                if pad:
                    # Crucial step: Set the net on the physical pad object
                    pad.SetNet(net_object)
                else:
                    print(f"Warning: Pin '{pin}' not found on component {ref} for net {net_name}")
    
    def _place_components_grid(self):
        """Place components in a simple grid layout"""
        if not KICAD_AVAILABLE:
            return
            
        components = self.board.GetFootprints()
        if not components:
            return
        
        # Grid parameters
        grid_spacing = pcbnew.FromMM(10)  # 10mm spacing
        start_x = pcbnew.FromMM(10)       # Start 10mm from edge
        start_y = pcbnew.FromMM(10)       # Start 10mm from edge
        
        # Calculate grid dimensions
        num_components = len(components)
        cols = int(num_components ** 0.5) + 1
        rows = (num_components + cols - 1) // cols
        
        # Place components
        for i, footprint in enumerate(components):
            row = i // cols
            col = i % cols
            
            x = start_x + col * grid_spacing
            y = start_y + row * grid_spacing
            
            # Set position
            footprint.SetPosition(pcbnew.VECTOR2I(x, y))
            
            # Set orientation (random for now)
            orientation = (i * 90) % 360
            footprint.SetOrientationDegrees(orientation)
    
    def _save_board(self, board_name: str) -> Path:
        """Save the board to a file"""
        filename = f"{board_name}.kicad_pcb"
        output_path = self.output_dir / filename
        
        if not KICAD_AVAILABLE:
            # Create a minimal .kicad_pcb file structure when KiCad is not available
            self._create_minimal_pcb_file(output_path)
            return output_path
            
        try:
            # Save board
            pcbnew.SaveBoard(str(output_path), self.board)
            return output_path
            
        except Exception as e:
            raise Exception(f"Failed to save board: {str(e)}")
    
    def _create_minimal_pcb_file(self, output_path: Path, components: List[Dict], nets: List[Dict], footprint_suggestions: Dict[str, str]):
        """Create a minimal .kicad_pcb file when KiCad is not available"""
        try:
            with open(output_path, 'w') as f:
                # Write a very simple, minimal PCB file that KiCad can definitely parse
                f.write('(kicad_pcb (version 20211014) (generator pcbnew)\n')
                f.write('  (general\n')
                f.write('    (thickness 1.6)\n')
                f.write('  )\n')
                f.write('  (paper "A4")\n')
                f.write('  (layers\n')
                f.write('    (0 "F.Cu" signal)\n')
                f.write('    (31 "B.Cu" signal)\n')
                f.write('    (32 "B.Adhes" user "B.Adhesive")\n')
                f.write('    (33 "F.Adhes" user "F.Adhesive")\n')
                f.write('    (34 "B.Paste" user)\n')
                f.write('    (35 "F.Paste" user)\n')
                f.write('    (36 "B.SilkS" user "B.Silkscreen")\n')
                f.write('    (37 "F.SilkS" user "F.Silkscreen")\n')
                f.write('    (38 "B.Mask")\n')
                f.write('    (39 "F.Mask")\n')
                f.write('    (40 "Dwgs.User" user "User.Drawings")\n')
                f.write('    (41 "Cmts.User" user "User.Comments")\n')
                f.write('    (42 "Eco1.User" user "User.Eco1")\n')
                f.write('    (43 "Eco2.User" user "User.Eco2")\n')
                f.write('    (44 "Edge.Cuts")\n')
                f.write('    (45 "Margin")\n')
                f.write('    (46 "B.CrtYd" user "B.Courtyard")\n')
                f.write('    (47 "F.CrtYd" user "F.Courtyard")\n')
                f.write('    (48 "B.Fab" user)\n')
                f.write('    (49 "F.Fab" user)\n')
                f.write('  )\n')
                f.write('  (setup\n')
                f.write('    (stackup\n')
                f.write('      (layer "F.Cu" (type "copper") (thickness 0.035))\n')
                f.write('      (layer "dielectric 1" (type "core") (thickness 1.53) (material "FR4") (epsilon_r 4.5) (loss_tan 0.02))\n')
                f.write('      (layer "B.Cu" (type "copper") (thickness 0.035))\n')
                f.write('    )\n')
                f.write('    (pad_to_mask_clearance 0)\n')
                f.write('    (pad_to_paste_clearance 0)\n')
                f.write('    (pad_to_paste_clearance_override 0)\n')
                f.write('    (aux_axis_origin 0 0)\n')
                f.write('    (grid_origin 0 0)\n')
                f.write('    (plot\n')
                f.write('      (plot_on_all_layers_selection 0x0000000_ffffffff)\n')
                f.write('      (disableapertmacros no)\n')
                f.write('      (usegerberextensions no)\n')
                f.write('      (usegerberattributes yes)\n')
                f.write('      (usegerberadvancedattributes yes)\n')
                f.write('      (creategerberjobfile yes)\n')
                f.write('      (dashed_line_dash_ratio 12.000000)\n')
                f.write('      (dashed_line_gap_ratio 3.000000)\n')
                f.write('      (svgprecision 4)\n')
                f.write('      (plotframeref no)\n')
                f.write('      (viasonmask no)\n')
                f.write('      (mode 1)\n')
                f.write('      (useauxorigin no)\n')
                f.write('      (hpglpennumber 1)\n')
                f.write('      (hpglpenspeed 20)\n')
                f.write('      (hpglpendiameter 15.000000)\n')
                f.write('      (pdf_front_fp_property_popups yes)\n')
                f.write('      (pdf_back_fp_property_popups yes)\n')
                f.write('      (dxfpolygonmode yes)\n')
                f.write('      (dxfimperialunits yes)\n')
                f.write('      (dxfusepcbnewfont yes)\n')
                f.write('      (psnegative no)\n')
                f.write('      (psa4output no)\n')
                f.write('      (plotreference yes)\n')
                f.write('      (plotvalue yes)\n')
                f.write('      (plotfptext yes)\n')
                f.write('      (plotinvisibletext no)\n')
                f.write('      (sketchpadsonfab no)\n')
                f.write('      (subtractmaskfromsilk no)\n')
                f.write('      (outputformat 1)\n')
                f.write('      (mirror no)\n')
                f.write('      (drillshape 1)\n')
                f.write('      (scaleselection 1)\n')
                f.write('      (outputdirectory "")\n')
                f.write('    )\n')
                f.write('  )\n')
                
                # Add nets
                f.write('  (net 0 "")\n')
                for i, net in enumerate(nets):
                    net_name = net.get('name', f'Net-{i+1}')
                    f.write(f'  (net {i+1} "{net_name}")\n')
                
                # For now, create a minimal PCB without footprints to test basic structure
                # TODO: Add proper footprint generation later
                
                f.write(')\n')
        except Exception as e:
            raise Exception(f"Failed to create minimal PCB file: {str(e)}")
    
    def _add_basic_pads(self, f, ref: str, value: str, footprint_name: str, component_index: int):
        """Add basic pads to a footprint based on component type"""
        value_lower = value.lower()
        ref_lower = ref.lower()
        
        # Determine component type and add appropriate pads
        if 'resistor' in footprint_name.lower() or ref_lower.startswith('r'):
            # Resistor: 2 pads
            f.write(f'    (pad "1" smd rect (at -1000000 0) (size 1000000 1500000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
            f.write(f'    (pad "2" smd rect (at 1000000 0) (size 1000000 1500000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
        elif 'capacitor' in footprint_name.lower() or ref_lower.startswith('c'):
            # Capacitor: 2 pads
            f.write(f'    (pad "1" smd rect (at -1000000 0) (size 1000000 1500000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
            f.write(f'    (pad "2" smd rect (at 1000000 0) (size 1000000 1500000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
        elif 'soic' in footprint_name.lower() or ref_lower.startswith('u'):
            # IC/SOIC: 8 pads
            for pin in range(1, 9):
                if pin <= 4:
                    x = -2000000
                    y = -1500000 + (pin - 1) * 1000000
                else:
                    x = 2000000
                    y = 1500000 - (pin - 5) * 1000000
                f.write(f'    (pad "{pin}" smd rect (at {x} {y}) (size 1000000 500000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
        elif 'sot' in footprint_name.lower():
            # SOT: 3 pads
            f.write(f'    (pad "1" smd rect (at -1000000 -1000000) (size 1000000 1000000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
            f.write(f'    (pad "2" smd rect (at 0 0) (size 1000000 1000000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
            f.write(f'    (pad "3" smd rect (at 1000000 -1000000) (size 1000000 1000000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
        else:
            # Default: 2 pads
            f.write(f'    (pad "1" smd rect (at -1000000 0) (size 1000000 1500000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
            f.write(f'    (pad "2" smd rect (at 1000000 0) (size 1000000 1500000) (layers "F.Cu" "F.Paste" "F.Mask") (tstamp 00000000-0000-0000-0000-00000000000{component_index:02d}))\n')
    
    def get_board_info(self) -> Dict[str, Any]:
        """Get information about the current board"""
        
        if not KICAD_AVAILABLE or not self.board:
            return {
                'title': 'No board available',
                'component_count': 0,
                'net_count': 0,
                'board_size': {'width': 0, 'height': 0}
            }
        
        components = self.board.GetFootprints()
        nets = self.board.GetNetsByName()
        
        return {
            'title': self.board.GetTitle(),
            'component_count': len(components),
            'net_count': len(nets),
            'board_size': {
                'width': pcbnew.ToMM(self.board.GetBoardEdgesBoundingBox().GetWidth()),
                'height': pcbnew.ToMM(self.board.GetBoardEdgesBoundingBox().GetHeight())
            }
        }
    
    def _get_default_footprint(self, value: str, lib_id: str) -> str:
        """Get intelligent default footprint based on component value and library ID"""
        value_lower = value.lower()
        lib_id_lower = lib_id.lower()
        
        # Resistor defaults
        if 'resistor' in lib_id_lower or value_lower.startswith(('r', 'res')):
            if any(size in value_lower for size in ['0805', '1206', '1210']):
                return 'Resistor_SMD:R_0805_2012Metric'
            elif any(size in value_lower for size in ['0603']):
                return 'Resistor_SMD:R_0603_1608Metric'
            else:
                return 'Resistor_SMD:R_0805_2012Metric'  # Default to 0805
        
        # Capacitor defaults
        elif 'capacitor' in lib_id_lower or value_lower.startswith(('c', 'cap')):
            if any(size in value_lower for size in ['0805', '1206', '1210']):
                return 'Capacitor_SMD:C_0805_2012Metric'
            elif any(size in value_lower for size in ['0603']):
                return 'Capacitor_SMD:C_0603_1608Metric'
            else:
                return 'Capacitor_SMD:C_0805_2012Metric'  # Default to 0805
        
        # Inductor defaults
        elif 'inductor' in lib_id_lower or value_lower.startswith(('l', 'ind')):
            return 'Inductor_SMD:L_0805_2012Metric'
        
        # Diode defaults
        elif 'diode' in lib_id_lower or value_lower.startswith(('d', 'led')):
            if 'led' in value_lower:
                return 'LED_SMD:LED_0805_2012Metric'
            else:
                return 'Diode_SMD:D_0805_2012Metric'
        
        # Transistor defaults
        elif 'transistor' in lib_id_lower or value_lower.startswith(('q', 't')):
            return 'Package_TO_SOT_SMD:SOT-23'
        
        # IC defaults
        elif 'amplifier' in lib_id_lower or 'opamp' in lib_id_lower:
            return 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
        elif 'ic' in lib_id_lower or value_lower.startswith(('u', 'ic')):
            return 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
        
        # Connector defaults
        elif 'connector' in lib_id_lower or value_lower.startswith(('j', 'con')):
            return 'Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical'
        
        # Crystal defaults
        elif 'crystal' in lib_id_lower or 'xtal' in value_lower:
            return 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm'
        
        # Default fallback
        else:
            return 'Resistor_SMD:R_0805_2012Metric'
    
    def optimize_placement(self):
        """Simple placement optimization (placeholder for future enhancement)"""
        # This is a placeholder for more sophisticated placement algorithms
        # For now, we use the simple grid layout
        pass

