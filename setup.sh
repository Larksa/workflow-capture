#!/bin/bash

# Workflow Capture - Automated Setup Script for macOS
# Version: 1.0

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo ""
echo "=========================================="
echo -e "${BLUE}  Workflow Capture - Setup Script${NC}"
echo "=========================================="
echo ""

# Check if running on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo -e "${RED}❌ This tool is currently for macOS only${NC}"
    exit 1
fi

echo "📍 Checking system requirements..."
echo ""

# Check Python 3
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    echo "Please install Python 3.9+ from python.org"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}✅ Python $PYTHON_VERSION found${NC}"

# Check/Install Homebrew
if ! command -v brew &> /dev/null; then
    echo ""
    echo -e "${YELLOW}📦 Homebrew not found. Installing...${NC}"
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
else
    echo -e "${GREEN}✅ Homebrew installed${NC}"
fi

# Install portaudio
echo ""
echo "📦 Installing system dependencies..."
if ! brew list portaudio &> /dev/null; then
    echo "Installing portaudio (for voice recording)..."
    brew install portaudio
else
    echo -e "${GREEN}✅ portaudio already installed${NC}"
fi

# Create virtual environment
echo ""
echo "🔧 Setting up Python environment..."
if [ -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment exists. Recreating...${NC}"
    rm -rf venv
fi

python3 -m venv venv
source venv/bin/activate
echo -e "${GREEN}✅ Virtual environment created and activated${NC}"

# Install Python packages
echo ""
echo "📦 Installing Python packages..."
pip install --upgrade pip > /dev/null 2>&1

# Create requirements.txt if it doesn't exist
if [ ! -f "requirements.txt" ]; then
    cat > requirements.txt << EOF
pynput==1.8.1
websockets==11.0.3
python-dotenv==1.0.0
openai==1.101.0
SpeechRecognition==3.14.3
PyAudio==0.2.14
pandas==2.3.2
openpyxl==3.1.2
playwright==1.54.0
pyperclip==1.8.2
EOF
fi

pip install -r requirements.txt

# Special handling for PyAudio on Apple Silicon
if [[ $(uname -m) == 'arm64' ]]; then
    echo "Detected Apple Silicon Mac..."
    if ! python -c "import pyaudio" 2>/dev/null; then
        echo "Installing PyAudio for Apple Silicon..."
        CFLAGS="-I/opt/homebrew/include" LDFLAGS="-L/opt/homebrew/lib" pip install PyAudio
    fi
fi

echo -e "${GREEN}✅ Python packages installed${NC}"

# Install Playwright browsers
echo ""
echo "🌐 Installing browser for replay..."
python -m playwright install chromium
echo -e "${GREEN}✅ Playwright browser installed${NC}"

# Setup .env file
echo ""
echo "🔐 Setting up configuration..."
if [ ! -f ".env" ]; then
    cat > .env << EOF
# OpenAI API Configuration (optional - for voice annotations)
# Get your key at: https://platform.openai.com/api-keys
OPENAI_API_KEY=sk-your-api-key-here

# Voice Settings
VOICE_MODEL=whisper-1
VOICE_LANGUAGE=en
EOF
    echo -e "${YELLOW}📝 Created .env file${NC}"
    echo "   To enable voice: Edit .env and add your OpenAI API key"
else
    echo -e "${GREEN}✅ Configuration file exists${NC}"
fi

# Chrome Extension Instructions
echo ""
echo "=========================================="
echo -e "${YELLOW}🌐 Browser Extension Setup${NC}"
echo "=========================================="
echo ""
echo "To capture browser events, install the extension:"
echo ""
echo "  1. Open Chrome or Edge"
echo "  2. Go to: chrome://extensions"
echo "  3. Enable 'Developer mode' (top right)"
echo "  4. Click 'Load unpacked'"
echo -e "  5. Select: ${BLUE}$(pwd)/extension${NC}"
echo ""
read -p "Press Enter after installing the extension (or skip for now)..."

# Test installation
echo ""
echo "🧪 Testing installation..."
cat > test_quick.py << EOF
import sys
try:
    from src.voice_annotator import VoiceAnnotator
    from src.browser_bridge import BrowserBridge
    from src.office_capture import OfficeCapture
    print("✅ All modules load correctly")
    v = VoiceAnnotator()
    if v.enabled:
        print("✅ Voice system ready")
    else:
        print("⚠️  Voice disabled (add API key to enable)")
    print("✅ Installation successful!")
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)
EOF

python test_quick.py
rm test_quick.py

# Final instructions
echo ""
echo "=========================================="
echo -e "${GREEN}✨ Setup Complete!${NC}"
echo "=========================================="
echo ""
echo "To start capturing workflows:"
echo ""
echo -e "  ${BLUE}source venv/bin/activate${NC}"
echo -e "  ${BLUE}python src/capture.py${NC}"
echo ""
echo "Features available:"
echo "  ✅ Browser event capture"
echo "  ✅ Excel data integration"
echo "  ✅ Session management"
if grep -q "sk-" .env 2>/dev/null && ! grep -q "sk-your-api-key-here" .env; then
    echo "  ✅ Voice annotations (RIGHT SHIFT to talk)"
else
    echo "  ⚠️  Voice annotations (add API key to .env)"
fi
echo ""
echo "Need help? Check docs/TROUBLESHOOTING.md"
echo ""
echo -e "${GREEN}Happy capturing! 🎉${NC}"