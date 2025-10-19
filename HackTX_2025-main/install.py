#!/usr/bin/env python3
"""
AutoPCB Installation Script
Installs dependencies and sets up the environment
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"📦 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        if e.stdout:
            print(f"Output: {e.stdout}")
        if e.stderr:
            print(f"Error: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    print("🐍 Checking Python version...")
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def install_dependencies():
    """Install Python dependencies"""
    print("\n📦 Installing Python dependencies...")
    
    # Upgrade pip first
    if not run_command(f"{sys.executable} -m pip install --upgrade pip", "Upgrading pip"):
        return False
    
    # Install requirements
    if not run_command(f"{sys.executable} -m pip install -r requirements.txt", "Installing requirements"):
        return False
    
    return True

def create_env_file():
    """Create .env file from template"""
    print("\n🔧 Setting up environment...")
    
    env_file = Path('.env')
    env_example = Path('env.example')
    
    if env_file.exists():
        print("✅ .env file already exists")
        return True
    
    if not env_example.exists():
        print("❌ env.example template not found")
        return False
    
    # Copy template to .env
    try:
        with open(env_example, 'r') as f:
            content = f.read()
        with open(env_file, 'w') as f:
            f.write(content)
        print("✅ .env file created from template")
        print("⚠️  Please edit .env and add your Gemini API key")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    directories = ['uploads', 'outputs']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ {directory}/ directory created")
    
    return True

def check_kicad():
    """Check if KiCad is available"""
    print("\n🔧 Checking KiCad installation...")
    
    try:
        import pcbnew
        print("✅ KiCad Python API (pcbnew) is available")
        return True
    except ImportError:
        print("⚠️  KiCad Python API (pcbnew) not found")
        print("📝 Please install KiCad:")
        print("   Windows: Download from https://www.kicad.org/download/")
        print("   macOS: brew install kicad")
        print("   Linux: sudo apt install kicad kicad-libraries")
        return False

def main():
    """Main installation function"""
    print("🎯 AutoPCB Installation Script")
    print("=" * 50)
    
    # Run installation steps
    steps = [
        ("Python Version Check", check_python_version),
        ("Install Dependencies", install_dependencies),
        ("Create Environment File", create_env_file),
        ("Create Directories", create_directories),
        ("Check KiCad", check_kicad)
    ]
    
    success_count = 0
    total_steps = len(steps)
    
    for step_name, step_function in steps:
        print(f"\n🔄 {step_name}")
        if step_function():
            success_count += 1
        else:
            print(f"⚠️  {step_name} failed, but continuing...")
    
    print("\n" + "=" * 50)
    print(f"Installation Results: {success_count}/{total_steps} steps completed")
    
    if success_count >= 3:  # At least core dependencies should be installed
        print("\n🎉 Installation mostly complete!")
        print("\n📝 Next steps:")
        print("1. Edit .env file and add your Gemini API key")
        print("2. Run: python test_autopcb.py")
        print("3. Run: python start.py")
    else:
        print("\n❌ Installation failed. Please check the errors above.")
    
    return success_count >= 3

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
