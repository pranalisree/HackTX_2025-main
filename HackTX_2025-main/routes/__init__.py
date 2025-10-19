"""
Route handlers for AutoPCB API endpoints
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
import os
import shutil
from pathlib import Path

router = APIRouter()

@router.post("/upload")
async def upload_schematic(file: UploadFile = File(...)):
    """Upload a KiCad schematic (.sch) or netlist (.net) file"""
    try:
        # Validate file type
        if not file.filename.endswith(('.sch', '.net')):
            raise HTTPException(status_code=400, detail="Only .sch and .net files are supported")
        
        # Save uploaded file
        upload_dir = Path("uploads")
        upload_dir.mkdir(exist_ok=True)
        file_path = upload_dir / file.filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return {
            "message": "File uploaded successfully",
            "filename": file.filename,
            "file_path": str(file_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.post("/analyze")
async def analyze_schematic(file_path: str):
    """Parse schematic/netlist and extract components and nets"""
    from parsers.schematic_parser import SchematicParser
    
    try:
        parser = SchematicParser()
        components, nets = parser.parse_file(file_path)
        return {
            "components": components,
            "nets": nets,
            "component_count": len(components),
            "net_count": len(nets)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.post("/suggest_footprints")
async def suggest_footprints(components: list):
    """Use Gemini AI to suggest footprints for components"""
    from ai.gemini_client import GeminiClient
    
    try:
        gemini = GeminiClient()
        suggestions = await gemini.suggest_footprints(components)
        return {
            "footprint_suggestions": suggestions,
            "suggestions_count": len(suggestions)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Footprint suggestion failed: {str(e)}")

@router.post("/generate_pcb")
async def generate_pcb_layout(
    components: list,
    nets: list,
    footprint_suggestions: dict,
    board_name: str = "auto_generated_board"
):
    """Generate PCB layout using KiCad's pcbnew API"""
    from eda.pcb_generator import PCBGenerator
    
    try:
        generator = PCBGenerator()
        output_path = generator.generate_board(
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

@router.get("/download/{filename}")
async def download_pcb(filename: str):
    """Download generated PCB file"""
    output_dir = Path("outputs")
    file_path = output_dir / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/octet-stream'
    )
