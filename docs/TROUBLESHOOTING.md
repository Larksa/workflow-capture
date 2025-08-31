# Troubleshooting Guide

## Common Issues and Solutions

### Installation Issues

#### "No module named 'pyaudio'"
**Problem**: PyAudio not installed correctly
**Solution**:
```bash
# Ensure portaudio is installed first
brew install portaudio

# Then reinstall PyAudio
pip uninstall pyaudio
pip install pyaudio
```

#### "Command not found: python3"
**Problem**: Python not installed
**Solution**: Install Python from [python.org](https://python.org) or via Homebrew:
```bash
brew install python@3.9
```

### Voice Annotation Issues

#### Voice not recording
**Problem**: Missing API key or microphone permissions
**Solutions**:
1. Check `.env` file has valid OpenAI API key
2. Grant microphone permission in System Preferences
3. Test with: `python src/voice_annotator.py`

#### "API key not found"
**Problem**: `.env` file missing or incorrect
**Solution**:
```bash
echo "OPENAI_API_KEY=sk-your-key-here" > .env
```

### Browser Capture Issues

#### No browser events captured
**Problem**: Extension not installed or not connected
**Solutions**:
1. Install extension from `extension/` folder
2. Verify WebSocket server is running (port 9876)
3. Refresh the webpage being captured
4. Check Chrome Developer Console for errors

#### "WebSocket connection failed"
**Problem**: Port 9876 already in use
**Solution**:
```bash
# Find and kill process using port 9876
lsof -i :9876
kill -9 <PID>
```

### Session Management Issues

#### "Session expired"
**Problem**: Saved session is older than 30 days
**Solution**: Create a new session through the capture tool

#### Can't save session
**Problem**: Permissions issue with saved_sessions folder
**Solution**:
```bash
chmod 755 saved_sessions
```

### Excel Integration Issues

#### Excel data not captured
**Problem**: Excel not active during copy
**Solutions**:
1. Ensure Excel is the active application when copying
2. Use Cmd+C to copy (not right-click)
3. Wait for confirmation message in terminal

#### "No Excel context"
**Problem**: AppleScript timeout
**Solution**: This is normal - the tool has a 0.5s timeout to prevent freezing

### Replay Issues

#### Replay fails immediately
**Problem**: Missing dependencies or session
**Solutions**:
1. Install Playwright: `pip install playwright`
2. Install browser: `python -m playwright install chromium`
3. Ensure session file exists

#### Elements not found during replay
**Problem**: Website structure changed
**Solution**: Record a new workflow with updated selectors

## macOS Permission Issues

### "Terminal would like to control this computer"
**Required for**: Keyboard and mouse capture
**Fix**: System Preferences → Security & Privacy → Accessibility → Add Terminal

### "Python would like to access the microphone"
**Required for**: Voice recording
**Fix**: System Preferences → Security & Privacy → Microphone → Allow

### Screenshots not detected
**Required permission**: Screen Recording
**Fix**: System Preferences → Security & Privacy → Screen Recording → Add Terminal

## Performance Issues

### Tool running slowly
**Solutions**:
1. Close unnecessary browser tabs
2. Reduce Excel file size
3. Restart the capture tool
4. Check CPU usage: `top` or Activity Monitor

### High memory usage
**Solutions**:
1. Clear old recordings from `recordings/` folder
2. Restart Python: Exit and restart capture tool
3. Close unused browser contexts

## Debug Mode

To get more detailed error information:

```bash
# Set debug environment variable
export DEBUG=1

# Run with verbose output
python src/capture.py --verbose
```

## Log Files

Check logs for detailed error information:
- Application logs: `workflow_capture.log`
- Browser extension: Chrome Developer Console
- WebSocket: Terminal output

## Quick Fixes

### Reset Everything
```bash
# Clean all temporary files
rm -rf saved_sessions/*.json
rm -rf recordings/*.json
rm -rf __pycache__
rm -rf src/__pycache__

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Test Individual Components
```bash
# Test voice system
python -c "from src.voice_annotator import VoiceAnnotator; v = VoiceAnnotator(); print('Voice:', v.enabled)"

# Test browser connection
python -c "from src.browser_bridge import BrowserBridge; b = BrowserBridge(); b.start()"

# Test Office capture
python -c "from src.office_capture import OfficeCapture; o = OfficeCapture(); print(o.get_context())"
```

## Still Having Issues?

1. **Check the examples**: Review `examples/sample_recording.json`
2. **Run tests**: `python test_installation.py`
3. **GitHub Issues**: Open an issue with:
   - Your macOS version
   - Python version
   - Error messages
   - Steps to reproduce

## FAQ

**Q: Do I need an OpenAI API key?**
A: Only if you want voice annotations. The tool works without it.

**Q: Can I use this on Windows/Linux?**
A: Currently optimized for macOS. Windows/Linux support is planned.

**Q: How long do sessions last?**
A: Typically 7-30 days depending on the website.

**Q: Is my data secure?**
A: All data is stored locally. Never commit `.env` or `saved_sessions/` to git.

**Q: Can I capture multiple browser tabs?**
A: Currently captures the active tab only.

---

*If your issue isn't listed here, please open a GitHub issue.*