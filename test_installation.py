#!/usr/bin/env python3
"""Quick installation test for Workflow Capture"""

import sys
import os

print("\n🧪 Testing Workflow Capture Installation")
print("=" * 40)

# Test imports
try:
    sys.path.insert(0, 'src')
    
    from capture import SessionCapture
    from voice_annotator import VoiceAnnotator
    from browser_bridge import BrowserBridge
    from office_capture import OfficeCapture
    from exporter import Exporter
    from session_manager import SessionLibrary
    
    print("✅ All core modules import successfully")
    
    # Test initialization
    capture = SessionCapture()
    print("✅ Capture system initializes")
    
    # Check voice
    if capture.voice.enabled:
        print("✅ Voice system enabled")
    else:
        print("⚠️  Voice disabled (add OpenAI API key to enable)")
    
    print("\n✅ Installation successful!")
    print("\nTo start capturing:")
    print("  python src/capture.py")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\nPlease run: ./setup.sh")
    sys.exit(1)