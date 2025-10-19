"""
AutoPCB - AI-powered PCB layout generator
Main FastAPI application entry point
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import tempfile
import shutil
from pathlib import Path

# Import modules conditionally to avoid KiCad dependency issues during testing
try:
    from parsers.schematic_parser import SchematicParser
    from ai.gemini_client import GeminiClient
    from eda.pcb_generator import PCBGenerator
    print("DEBUG: Successfully imported all modules")
except ImportError as e:
    print(f"Warning: Some modules could not be imported: {e}")
    # Create dummy classes for testing
    class SchematicParser:
        def parse_file(self, file_path): 
            print("DEBUG: Using dummy SchematicParser")
            return [], []
    class GeminiClient:
        async def suggest_footprints(self, components): return {}
    class PCBGenerator:
        def generate_board(self, **kwargs): return "dummy_output.kicad_pcb"

app = FastAPI(
    title="AutoPCB API",
    description="AI-powered PCB layout generator from KiCad schematics",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
schematic_parser = SchematicParser()
gemini_client = GeminiClient()
pcb_generator = PCBGenerator()

# Temporary storage for uploaded files and generated PCBs
UPLOAD_DIR = Path("uploads")
OUTPUT_DIR = Path("outputs")
STATIC_DIR = Path("static")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    """Serve the main web interface"""
    return FileResponse("static/index.html")

@app.post("/upload")
async def upload_schematic(file: UploadFile = File(...)):
    """Upload a KiCad schematic (.kicad_sch) or netlist (.net) file"""
    try:
        # Validate file type
        if not file.filename.endswith(('.kicad_sch', '.net')):
            raise HTTPException(status_code=400, detail="Only .kicad_sch and .net files are supported")
        
        # Save uploaded file
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return {
            "message": "File uploaded successfully",
            "filename": file.filename,
            "file_path": str(file_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/analyze")
async def analyze_schematic(file_path: str):
    """Parse schematic/netlist and extract components and nets"""
    try:
        components, nets = schematic_parser.parse_file(file_path)
        return {
            "components": components,
            "nets": nets,
            "component_count": len(components),
            "net_count": len(nets)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/suggest_footprints")
async def suggest_footprints(components: list):
    """Use Gemini AI to suggest footprints for components"""
    try:
        suggestions = await gemini_client.suggest_footprints(components)
        return {
            "footprint_suggestions": suggestions,
            "suggestions_count": len(suggestions)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Footprint suggestion failed: {str(e)}")

@app.post("/generate_pcb")
async def generate_pcb_layout(
    components: list,
    nets: list,
    footprint_suggestions: dict,
    board_name: str = "auto_generated_board"
):
    """Generate PCB layout using KiCad's pcbnew API"""
    try:
        output_path = pcb_generator.generate_board(
            components=components,
            nets=nets,
            footprint_suggestions=footprint_suggestions,
            board_name=board_name
        )
        return {
            "message": "PCB generated successfully",
            "output_path": output_path,
            "download_url": f"/download/{Path(output_path).name}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PCB generation failed: {str(e)}")

@app.post("/process")
async def process_schematic(file: UploadFile = File(...), footprints: str = ""):
    """Complete workflow: upload -> analyze -> suggest -> generate -> return download link"""
    try:
        # Validate file type
        if not file.filename.endswith('.kicad_sch'):
            raise HTTPException(status_code=400, detail="Only .kicad_sch files are supported")
        
        # Step 1: Save uploaded file
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Step 2: Parse schematic
        print(f"DEBUG: Parsing file: {file_path}")
        components, nets = schematic_parser.parse_file(str(file_path))
        print(f"DEBUG: Found {len(components)} components and {len(nets)} nets")
        
        # Step 3: Parse user-provided footprints
        user_footprints = {}
        if footprints.strip():
            try:
                for line in footprints.strip().split('\n'):
                    line = line.strip()
                    if ':' in line:
                        ref, footprint = line.split(':', 1)
                        user_footprints[ref.strip()] = footprint.strip()
                print(f"DEBUG: Parsed {len(user_footprints)} user-provided footprints")
            except Exception as e:
                print(f"Warning: Failed to parse footprints: {e}")
        
        # Step 4: Get AI suggestions and merge with user footprints
        ai_suggestions = await gemini_client.suggest_footprints(components)
        # User footprints take priority over AI suggestions
        suggestions = {**ai_suggestions, **user_footprints}
        
        # Step 5: Generate PCB
        try:
            board_name = f"auto_{Path(file.filename).stem}"
            output_path = pcb_generator.generate_board(
                components=components,
                nets=nets,
                footprint_suggestions=suggestions,
                board_name=board_name
            )
            
            filename = Path(output_path).name
            
            return {
                "success": True,
                "message": "PCB generated successfully",
                "download_url": f"/download/{filename}",
                "filename": filename,
                "components_processed": len(components),
                "nets_processed": len(nets)
            }
        except Exception as pcb_error:
            # If PCB generation fails, return analysis results anyway
            return {
                "success": True,
                "message": f"Analysis complete, but PCB generation failed: {str(pcb_error)}",
                "download_url": None,
                "filename": None,
                "components_processed": len(components),
                "nets_processed": len(nets),
                "components": components,
                "footprint_suggestions": suggestions
            }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

@app.get("/download/{filename}")
async def download_pcb(filename: str):
    """Download generated PCB file"""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/octet-stream'
    )

if __name__ == "__main__":
    import uvicorn
    import socket
    
    def find_free_port(start_port=8000, max_attempts=10):
        """Find a free port starting from start_port"""
        for port in range(start_port, start_port + max_attempts):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(('0.0.0.0', port))
                    return port
            except OSError:
                continue
        raise RuntimeError(f"Could not find a free port starting from {start_port}")
    
    # Try to use port 8000, fallback to finding a free port
    try:
        port = find_free_port(8000)
        print(f"Starting server on port {port}")
        uvicorn.run(app, host="0.0.0.0", port=port)
    except RuntimeError as e:
        print(f"Error: {e}")
        print("Please check if any processes are using ports 8000-8009")
