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
            # Fallback mode: create a simple text-based board representation
            return self._generate_text_board(components, nets, footprint_suggestions, board_name)
        
        try:
            # Initialize wx application (required for pcbnew)
            if not wx.GetApp():
                app = wx.App(False)
            
            # Create new board
            self.board = pcbnew.BOARD()
            self.board.SetTitle(board_name)
            
            # Set board properties
            self._setup_board_properties()
            
            # Add components to board
            self._add_components(components, footprint_suggestions)
            
            # Add nets to board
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
            
            f.write(f"\nNets ({len(nets)}):\n")
            f.write("-" * 30 + "\n")
            for net in nets:
                f.write(f"  {net.get('name', 'N/A')} (Code: {net.get('code', 'N/A')})\n")
                if net.get('type') == 'label':
                    f.write(f"    Type: Label\n")
                else:
                    f.write(f"    Points: {net.get('start_point', 'N/A')} -> {net.get('end_point', 'N/A')}\n")
            
            f.write(f"\nFootprint Suggestions:\n")
            f.write("-" * 30 + "\n")
            for ref, footprint in footprint_suggestions.items():
                f.write(f"  {ref}: {footprint}\n")
            
            f.write(f"\nNote: This is a text representation because KiCad Python modules are not available.\n")
            f.write(f"To generate actual PCB files, install KiCad and its Python bindings.\n")
        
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
        """Add components to the board"""
        if not KICAD_AVAILABLE:
            return
            
        for comp in components:
            ref = comp.get('ref', '')
            value = comp.get('value', '')
            
            # Get suggested footprint
            footprint_name = footprint_suggestions.get(ref, 'Resistor_SMD:R_0603')
            
            try:
                # Create footprint
                footprint = pcbnew.FOOTPRINT(self.board)
                footprint.SetFPID(pcbnew.LIB_ID(footprint_name))
                footprint.SetReference(ref)
                footprint.SetValue(value)
                
                # Add to board
                self.board.Add(footprint)
                
            except Exception as e:
                print(f"Warning: Failed to add component {ref}: {str(e)}")
                continue
    
    def _add_nets(self, nets: List[Dict]):
        """Add nets to the board"""
        if not KICAD_AVAILABLE:
            return
            
        for net_info in nets:
            net_name = net_info.get('name', '')
            net_code = net_info.get('code', 0)
            
            try:
                # Create net
                net = pcbnew.NETINFO_ITEM(self.board, net_name, net_code)
                self.board.Add(net)
                
            except Exception as e:
                print(f"Warning: Failed to add net {net_name}: {str(e)}")
                continue
    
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
        if not KICAD_AVAILABLE:
            return Path("dummy.kicad_pcb")
            
        filename = f"{board_name}.kicad_pcb"
        output_path = self.output_dir / filename
        
        try:
            # Save board
            pcbnew.SaveBoard(str(output_path), self.board)
            return output_path
            
        except Exception as e:
            raise Exception(f"Failed to save board: {str(e)}")
    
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
    
    def optimize_placement(self):
        """Simple placement optimization (placeholder for future enhancement)"""
        # This is a placeholder for more sophisticated placement algorithms
        # For now, we use the simple grid layout
        pass
