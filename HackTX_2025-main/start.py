#!/usr/bin/env python3
"""
AutoPCB Startup Script
Simple script to start the AutoPCB server with proper configuration
"""

import os
import sys
import subprocess
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        return False
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    # Check if required packages are installed
    required_packages = [
        'fastapi',
        'uvicorn',
        'google-generativeai'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package} is installed")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} is not installed")
    
    if missing_packages:
        print(f"\n📦 Installing missing packages: {', '.join(missing_packages)}")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing_packages)
            print("✅ All packages installed successfully")
        except subprocess.CalledProcessError:
            print("❌ Failed to install packages")
            return False
    
    return True

def check_environment():
    """Check environment configuration"""
    print("\n🔧 Checking environment configuration...")
    
    # Check if .env file exists
    env_file = Path('.env')
    if not env_file.exists():
        print("⚠️  .env file not found")
        print("📝 Creating .env file from template...")
        
        env_example = Path('env.example')
        if env_example.exists():
            with open(env_example, 'r') as f:
                content = f.read()
            with open(env_file, 'w') as f:
                f.write(content)
            print("✅ .env file created from template")
            print("⚠️  Please edit .env and add your Gemini API key")
        else:
            print("❌ env.example template not found")
            return False
    
    # Check Gemini API key
    gemini_key = os.getenv('GEMINI_API_KEY')
    if not gemini_key or gemini_key == 'your_gemini_api_key_here':
        print("⚠️  GEMINI_API_KEY not set in .env file")
        print("📝 Please edit .env and add your Gemini API key")
        print("🔗 Get your API key from: https://makersuite.google.com/app/apikey")
    else:
        print("✅ GEMINI_API_KEY is configured")
    
    return True

def check_kicad():
    """Check if KiCad is available"""
    print("\n🔧 Checking KiCad installation...")
    
    try:
        import pcbnew
        print("✅ KiCad Python API (pcbnew) is available")
        return True
    except ImportError:
        print("❌ KiCad Python API (pcbnew) not found")
        print("📝 Please install KiCad with Python API support")
        print("🔗 Download from: https://www.kicad.org/download/")
        return False

def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    directories = ['uploads', 'outputs']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ {directory}/ directory ready")
    
    return True

def start_server():
    """Start the FastAPI server"""
    print("\n🚀 Starting AutoPCB server...")
    
    try:
        # Load environment variables
        from dotenv import load_dotenv
        load_dotenv()
        
        # Start the server
        import uvicorn
        from main import app
        
        host = os.getenv('HOST', '0.0.0.0')
        port = int(os.getenv('PORT', 8000))
        
        print(f"🌐 Server starting at http://{host}:{port}")
        print("📚 API documentation available at:")
        print(f"   - Swagger UI: http://{host}:{port}/docs")
        print(f"   - ReDoc: http://{host}:{port}/redoc")
        print("\n🛑 Press Ctrl+C to stop the server")
        
        uvicorn.run(app, host=host, port=port, reload=True)
        
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return False
    
    return True

def main():
    """Main startup function"""
    print("🎯 AutoPCB - AI-Powered PCB Layout Generator")
    print("=" * 60)
    
    # Run checks
    checks = [
        check_dependencies,
        check_environment,
        check_kicad,
        create_directories
    ]
    
    for check in checks:
        if not check():
            print("\n❌ Setup incomplete. Please fix the issues above and try again.")
            return False
    
    print("\n✅ All checks passed!")
    
    # Start the server
    return start_server()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
