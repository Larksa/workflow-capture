#!/usr/bin/env python3
"""
Voice Annotator - Push-to-talk voice annotations for process capture
Hold spacebar to record voice annotations that explain what you're doing
"""

import os
import threading
import queue
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from openai import OpenAI
import tempfile
import wave

# Try to import PyAudio, but make it optional
try:
    import pyaudio
    import speech_recognition as sr
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    print("⚠️  PyAudio not available - voice annotations disabled")

# Load environment variables
load_dotenv()

class VoiceAnnotator:
    """Push-to-talk voice annotation system"""
    
    def __init__(self):
        # Check PyAudio availability first
        if not PYAUDIO_AVAILABLE:
            self.enabled = False
            self.client = None
            self.audio = None
            return
        
        # Check API key
        self.api_key = os.getenv('OPENAI_API_KEY')
        if not self.api_key or self.api_key == 'your-api-key-here':
            print("⚠️ Warning: Valid OPENAI_API_KEY not found in .env file")
            self.enabled = False
            self.client = None
        else:
            self.client = OpenAI(api_key=self.api_key)
            self.enabled = True
            print("✅ Voice annotation ready (hold RIGHT SHIFT to annotate)")
        
        # Audio setup
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.frames = []
        self.is_recording = False
        self.recording_thread = None
        
        # Audio parameters
        self.chunk = 1024
        self.format = pyaudio.paInt16
        self.channels = 1
        self.rate = 16000  # 16kHz for Whisper
        
        # Annotation queue
        self.annotation_queue = queue.Queue()
        
    def start_recording(self):
        """Start recording audio when spacebar is pressed"""
        if not self.enabled or self.is_recording:
            return
        
        self.is_recording = True
        self.frames = []
        
        # Open audio stream
        self.stream = self.audio.open(
            format=self.format,
            channels=self.channels,
            rate=self.rate,
            input=True,
            frames_per_buffer=self.chunk
        )
        
        # Start recording in background thread
        self.recording_thread = threading.Thread(target=self._record_audio, daemon=True)
        self.recording_thread.start()
        
        return True
    
    def _record_audio(self):
        """Background thread to record audio"""
        while self.is_recording:
            try:
                data = self.stream.read(self.chunk, exception_on_overflow=False)
                self.frames.append(data)
            except Exception as e:
                print(f"Recording error: {e}")
                break
    
    def stop_recording(self) -> Optional[Dict[str, Any]]:
        """Stop recording and transcribe the audio"""
        if not self.is_recording:
            return None
        
        self.is_recording = False
        time.sleep(0.1)  # Let recording thread finish
        
        # Close audio stream
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        
        if not self.frames:
            return None
        
        # Save audio to temporary WAV file
        temp_file = None
        try:
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                wf = wave.open(temp_file.name, 'wb')
                wf.setnchannels(self.channels)
                wf.setsampwidth(self.audio.get_sample_size(self.format))
                wf.setframerate(self.rate)
                wf.writeframes(b''.join(self.frames))
                wf.close()
                
                # Transcribe with Whisper
                transcription = self._transcribe_audio(temp_file.name)
                
                if transcription:
                    annotation = {
                        "text": transcription,
                        "timestamp": datetime.now().isoformat(),
                        "duration": len(self.frames) * self.chunk / self.rate,
                        "confidence": 0.95  # Whisper doesn't provide confidence scores
                    }
                    
                    # Add to queue
                    self.annotation_queue.put(annotation)
                    
                    return annotation
                
        except Exception as e:
            print(f"Error processing recording: {e}")
        finally:
            # Clean up temp file
            if temp_file and os.path.exists(temp_file.name):
                os.unlink(temp_file.name)
        
        return None
    
    def _transcribe_audio(self, audio_file_path: str) -> Optional[str]:
        """Transcribe audio file using Whisper API"""
        if not self.client:
            return None
        
        try:
            with open(audio_file_path, "rb") as audio_file:
                transcript = self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language="en"
                )
            
            return transcript.text.strip()
            
        except Exception as e:
            print(f"Transcription error: {e}")
            return None
    
    def get_latest_annotation(self) -> Optional[Dict[str, Any]]:
        """Get the most recent annotation from the queue"""
        try:
            return self.annotation_queue.get_nowait()
        except queue.Empty:
            return None
    
    def cleanup(self):
        """Clean up audio resources"""
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        if self.audio:
            self.audio.terminate()


def test_voice_annotator():
    """Test the voice annotator independently"""
    from pynput import keyboard
    
    print("\n🎤 Voice Annotator Test")
    print("=" * 40)
    print("Hold RIGHT SHIFT to record an annotation")
    print("Press ESC to exit\n")
    
    annotator = VoiceAnnotator()
    
    if not annotator.enabled:
        print("❌ Voice annotation disabled - check API key")
        return
    
    shift_pressed = False
    
    def on_press(key):
        nonlocal shift_pressed
        if key == keyboard.Key.shift_r and not shift_pressed:
            shift_pressed = True
            print("🎤 LISTENING... (release RIGHT SHIFT to stop)")
            annotator.start_recording()
        elif key == keyboard.Key.esc:
            return False
    
    def on_release(key):
        nonlocal shift_pressed
        if key == keyboard.Key.shift_r and shift_pressed:
            shift_pressed = False
            print("⏹️  Processing...")
            annotation = annotator.stop_recording()
            if annotation:
                print(f"✅ Annotation: \"{annotation['text']}\"")
                print(f"   Duration: {annotation['duration']:.1f}s")
            else:
                print("❌ No annotation captured")
    
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()
    
    annotator.cleanup()
    print("\n👋 Test complete!")


if __name__ == "__main__":
    test_voice_annotator()