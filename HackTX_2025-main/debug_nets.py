#!/usr/bin/env python3
"""
Debug nets parsing
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import re

def debug_nets():
    with open('example_netlist.net', 'r') as f:
        content = f.read()
    
    # Find nets section
    nets_start = content.find('(nets')
    if nets_start != -1:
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
        print("Nets section:")
        print(nets_text)
        
        # Test net pattern
        net_pattern = r'\(net\s+\(code\s+(\d+)\)\s+\(name\s+([^)]+)\)\s+\(node\s+(.*?)\)\)'
        matches = re.findall(net_pattern, nets_text, re.DOTALL)
        print(f"\nNet matches found: {len(matches)}")
        
        for i, match in enumerate(matches):
            print(f"\nNet {i+1}:")
            print(f"  Code: {match[0]}")
            print(f"  Name: {match[1]}")
            print(f"  Nodes text: {match[2][:100]}...")
            
            # Test node pattern
            node_matches = re.findall(r'\(ref\s+([^)]+)\)\s+\(pin\s+([^)]+)\)', match[2])
            print(f"  Node matches: {len(node_matches)}")
            for j, node_match in enumerate(node_matches):
                print(f"    Node {j+1}: {node_match[0]} pin {node_match[1]}")

if __name__ == "__main__":
    debug_nets()
