# Workflow Capture

A simple, powerful tool for capturing and replaying workflows with voice annotations.

## ✨ Features

- 🎤 **Voice Annotations** - Hold RIGHT SHIFT to explain what you're doing
- 🌐 **Browser Automation** - Capture clicks, inputs, and navigation with DOM selectors
- 📊 **Excel Integration** - Copy data from Excel and use it in web forms
- 🔐 **Session Management** - Save logins once, reuse for 30+ days
- 📸 **Screenshot Detection** - Automatically capture screenshots during workflow
- 🔄 **Export & Replay** - Generate automation code (Playwright, Selenium, Python)

## 🚀 Quick Start

### Installation (Mac)

```bash
# Clone the repository
git clone https://github.com/yourusername/workflow-capture.git
cd workflow-capture

# Run automated setup
./setup.sh

# Add your OpenAI API key for voice (optional)
echo "OPENAI_API_KEY=sk-your-key" > .env
```

### Basic Usage

```bash
# Start capturing
python src/capture.py

# The tool will guide you through:
# 1. Creating or selecting a session
# 2. Recording your workflow (press 'r')
# 3. Adding voice notes (hold RIGHT SHIFT)
# 4. Exporting the recording (press 'e')
```

## 📖 How It Works

1. **Session Management**: Log into websites once, save the session for future use
2. **Workflow Recording**: Captures all interactions across browser and desktop
3. **Voice Context**: Add explanations while recording to document the "why"
4. **Smart Export**: Generates clean automation code with your annotations as comments

## 🎯 Use Cases

- **Data Entry Automation**: Record filling forms once, replay with Excel data
- **Testing Workflows**: Capture test scenarios with explanations
- **Training Documentation**: Record processes with voice explanations
- **Web Scraping**: Capture navigation patterns for automated extraction

## 📂 Project Structure

```
workflow-capture/
├── src/                # Core application
│   ├── capture.py     # Main capture tool
│   └── ...           # Supporting modules
├── replay/            # Replay tools
├── extension/         # Chrome/Edge extension
├── docs/             # Documentation
└── examples/         # Sample files
```

## 🔧 Requirements

- macOS 10.15 or later
- Python 3.9+
- Chrome or Edge browser
- OpenAI API key (optional, for voice)

## 📚 Documentation

- [Setup Guide](docs/SETUP.md) - Detailed installation instructions
- [Troubleshooting](docs/TROUBLESHOOTING.md) - Common issues and solutions

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests.

## 📄 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments

Built with:
- [Playwright](https://playwright.dev/) - Browser automation
- [pynput](https://github.com/moses-palmer/pynput) - Keyboard/mouse capture
- [OpenAI Whisper](https://openai.com/research/whisper) - Voice transcription

---

*For questions or support, please open an issue on GitHub.*