# AutoPCB Quick Start Guide

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.8+
- KiCad 6.0+ with Python API
- Google Gemini API key

### 2. Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
cp env.example .env
# Edit .env and add your Gemini API key
```

### 3. Test Installation
```bash
python test_autopcb.py
```

### 4. Start Server
```bash
python start.py
```

## 📁 Project Structure

```
AutoPCB/
├── main.py                 # FastAPI app entry point
├── start.py               # Easy startup script
├── test_autopcb.py        # Test suite
├── requirements.txt       # Dependencies
├── env.example           # Environment template
├── example_netlist.net   # Test netlist file
├── README.md             # Full documentation
├── parsers/              # Schematic parsing
│   ├── __init__.py
│   └── schematic_parser.py
├── ai/                   # AI integration
│   ├── __init__.py
│   └── gemini_client.py
├── eda/                  # EDA tools
│   ├── __init__.py
│   └── pcb_generator.py
├── routes/               # API routes
│   └── __init__.py
├── uploads/              # Uploaded files
└── outputs/              # Generated PCBs
```

## 🔧 API Endpoints

- `POST /upload` - Upload schematic/netlist file (.kicad_sch or .net)
- `POST /analyze` - Parse components and nets
- `POST /suggest_footprints` - Get AI footprint suggestions
- `POST /generate_pcb` - Generate PCB layout
- `GET /download/{filename}` - Download generated PCB

## 🧪 Testing

Use the provided test netlist:
```bash
# Test with example file
curl -X POST "http://localhost:8000/analyze" \
  -H "Content-Type: application/json" \
  -d '{"file_path": "example_netlist.net"}'
```

## 🎯 Next Steps

1. **Get Gemini API Key**: Visit https://makersuite.google.com/app/apikey
2. **Configure Environment**: Edit `.env` file with your API key
3. **Test Installation**: Run `python test_autopcb.py`
4. **Start Server**: Run `python start.py`
5. **Visit API Docs**: http://localhost:8000/docs

## 🆘 Troubleshooting

- **KiCad Import Error**: Ensure KiCad is installed with Python API
- **Gemini API Error**: Check your API key in `.env` file
- **File Upload Issues**: Check file permissions and disk space

## 🎉 Success!

Your AutoPCB server is now running! Upload a KiCad schematic and watch the AI generate an optimized PCB layout.
