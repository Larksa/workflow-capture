# Setup Guide

## System Requirements

- **macOS**: 10.15 (Catalina) or later
- **Python**: 3.9 or later
- **Browser**: Chrome or Edge
- **RAM**: 4GB minimum

## Installation Steps

### 1. Quick Setup (Recommended)

```bash
# Run the automated setup script
./setup.sh
```

This script will:
- Install Homebrew (if needed)
- Install system dependencies (portaudio)
- Create Python virtual environment
- Install all Python packages
- Set up the browser extension
- Create configuration files

### 2. Manual Setup

If the automated setup fails, follow these steps:

#### Install System Dependencies

```bash
# Install Homebrew
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install portaudio (required for voice recording)
brew install portaudio
```

#### Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

#### Install Browser Extension

1. Open Chrome or Edge
2. Navigate to `chrome://extensions` or `edge://extensions`
3. Enable "Developer mode" (toggle in top right)
4. Click "Load unpacked"
5. Select the `extension` folder from this project

#### Configure API Keys (Optional)

For voice annotations:

```bash
# Copy template
cp .env.template .env

# Edit and add your OpenAI API key
nano .env
# Add: OPENAI_API_KEY=sk-your-actual-key
```

## macOS Permissions

Grant these permissions when prompted:

### Accessibility
- **Required for**: Keyboard and mouse capture
- **Settings**: System Preferences → Security & Privacy → Privacy → Accessibility
- **Add**: Terminal or your IDE

### Microphone
- **Required for**: Voice annotations
- **Settings**: System Preferences → Security & Privacy → Privacy → Microphone
- **Add**: Terminal or Python

### Screen Recording (Optional)
- **Required for**: Screenshot detection
- **Settings**: System Preferences → Security & Privacy → Privacy → Screen Recording

## Verify Installation

Run the test script:

```bash
source venv/bin/activate
python test_installation.py
```

Expected output:
```
✅ Python 3.9+
✅ Virtual environment active
✅ All packages installed
✅ Voice system ready
✅ Browser extension ready
```

## Troubleshooting

### PyAudio Installation Failed

For Intel Macs:
```bash
pip install --global-option='build_ext' \
  --global-option='-I/usr/local/include' \
  --global-option='-L/usr/local/lib' PyAudio
```

For Apple Silicon (M1/M2):
```bash
CFLAGS="-I/opt/homebrew/include" \
LDFLAGS="-L/opt/homebrew/lib" \
pip install PyAudio
```

### Module Not Found Errors

Always activate the virtual environment first:
```bash
source venv/bin/activate
```

### Browser Events Not Captured

1. Verify extension is installed
2. Check that WebSocket server is running (port 9876)
3. Refresh the web page you're capturing

## Next Steps

Once setup is complete:

1. **Test the tool**: `python src/capture.py`
2. **Read the documentation**: See main README
3. **Try the examples**: Check the `examples` folder
4. **Start capturing**: Record your first workflow!

## Getting Help

- Check [Troubleshooting Guide](TROUBLESHOOTING.md)
- Open an issue on GitHub
- Review example recordings in `examples/`