#!/usr/bin/env python3
"""
Workflow Capture - Main capture tool
Record workflows with voice annotations, browser events, and Excel data
"""

import json
import time
from datetime import datetime
import os
import sys
import asyncio
import threading
import queue
import websockets
from pynput import keyboard, mouse
from playwright.async_api import async_playwright

# Add src directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from session_manager import SessionLibrary
from office_capture import OfficeCapture
from exporter import Exporter
from voice_annotator import VoiceAnnotator


class SessionCapture:
    def __init__(self):
        self.events = []
        self.is_recording = False
        self.session_library = SessionLibrary()
        self.browser = None
        self.context = None
        self.page = None
        self.current_session_name = None
        self.space_pressed = False  # Track spacebar for voice
        
        # Time tracking for gaps between events
        self.last_event_time = None
        
        # Screenshot watching
        self.screenshot_watcher_thread = None
        self.known_screenshots = set()
        
        # Helpers
        self.office = OfficeCapture()
        self.exporter = Exporter()
        self.voice = VoiceAnnotator()
        
        # Keyboard/mouse tracking
        self.current_modifiers = set()
        
        # WebSocket for browser extension
        self.connected_clients = set()
        self.event_queue = queue.Queue()
        self.last_browser_event = None
        self.ws_loop = None  # Store the WebSocket event loop
        
    async def start_browser(self):
        """Start browser with session management"""
        print("\n" + "="*60)
        print("🌐 BROWSER SESSION SETUP")
        print("="*60)
        
        # Show session menu
        selected = self.session_library.display_session_menu()
        
        if not selected:
            print("❌ No session selected, exiting...")
            return False
            
        # Start Playwright
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=False)
        
        if selected == "NEW":
            # Create new session
            print("\n📝 Creating new session...")
            self.context = await self.browser.new_context()
            self.page = await self.context.new_page()
            
            # Get session details
            url = input("Enter starting URL (or press Enter for blank): ").strip()
            if url:
                await self.page.goto(url)
                
            print("\n⚠️  Please log in to your application")
            print("When logged in, we'll save the session for future use")
            
            # Wait for user to indicate login complete
            input("\nPress Enter when you're logged in and ready to save session...")
            
            # Save the session
            name = input("Name for this session (e.g., 'ActiveCampaign'): ").strip()
            if not name:
                name = f"Session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                
            username = input("Username/email for this session (optional): ").strip()
            
            # Save session
            success = await self.session_library.save_session(
                name, self.context, username
            )
            
            if success:
                self.current_session_name = name
                print(f"\n✅ Session '{name}' saved and ready for capture!")
            else:
                print("\n⚠️  Failed to save session, continuing anyway...")
                
        elif selected == "REFRESH":
            # Refresh existing session
            sessions = self.session_library.list_sessions()
            print("\nWhich session to refresh?")
            for i, s in enumerate(sessions, 1):
                print(f"{i}. {s['name']} ({s['username']})")
                
            try:
                choice = int(input("Choice: "))
                if 1 <= choice <= len(sessions):
                    session_name = sessions[choice-1]['name']
                    
                    # Load existing session
                    saved_session = self.session_library.load_session(session_name)
                    if saved_session:
                        self.context = await self.browser.new_context(storage_state=saved_session)
                        self.page = await self.context.new_page()
                        
                        print(f"\n✅ Loaded session '{session_name}'")
                        print("Please verify you're still logged in...")
                        
                        # Navigate to verify
                        if sessions[choice-1].get('domain'):
                            url = f"https://{sessions[choice-1]['domain']}"
                            await self.page.goto(url)
                            
                        input("\nPress Enter when verified and ready to update session...")
                        
                        # Update session
                        username = sessions[choice-1].get('username', '')
                        await self.session_library.save_session(
                            session_name, self.context, username
                        )
                        
                        self.current_session_name = session_name
                        print(f"✅ Session '{session_name}' refreshed!")
            except:
                print("❌ Invalid choice")
                return False
                
        else:
            # Use existing session
            print(f"\n📂 Loading session '{selected}'...")
            saved_session = self.session_library.load_session(selected)
            
            if not saved_session:
                print("❌ Failed to load session")
                return False
                
            # Create context with saved session
            self.context = await self.browser.new_context(storage_state=saved_session)
            self.page = await self.context.new_page()
            
            self.current_session_name = selected
            
            # Get session info
            profile = self.session_library.profiles.get(selected, {})
            
            print(f"\n✅ Session loaded successfully!")
            print(f"   User: {profile.get('username', 'Unknown')}")
            print(f"   Domain: {profile.get('domain', 'Unknown')}")
            print(f"   Cookies: {profile.get('cookies_count', 0)}")
            
            # Navigate to last URL if available
            last_url = profile.get('last_url')
            if last_url and last_url != 'about:blank':
                print(f"\n📍 Navigating to {last_url}...")
                try:
                    await self.page.goto(last_url)
                except:
                    print("⚠️  Could not navigate to last URL")
                    
        print("\n" + "="*60)
        print("✅ BROWSER READY FOR CAPTURE")
        print("="*60)
        print(f"Session: {self.current_session_name}")
        print("\nYou can now:")
        print("1. Navigate to any page")
        print("2. Start recording your workflow")
        print("3. Session will be maintained throughout")
        
        # Start WebSocket server for browser extension
        self.start_websocket_server()
        
        # Start event processor
        self.start_event_processor()
        
        return True
        
    def start_websocket_server(self):
        """Start WebSocket server for browser extension"""
        def run_server():
            self.ws_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.ws_loop)
            self.ws_loop.run_until_complete(self.websocket_handler())
            
        server_thread = threading.Thread(target=run_server, daemon=True)
        server_thread.start()
        print("\n🔌 WebSocket server started on port 9876")
        print("⏳ Waiting for browser extension to connect...")
        print("   (Make sure extension is installed in Chrome/Edge)\n")
        
        # Give WebSocket server time to start
        time.sleep(0.5)
        
    async def websocket_handler(self):
        """Handle WebSocket connections from browser extension"""
        async def handle_client(websocket, path):
            # Only show connection message for first connection
            if not self.connected_clients:
                print("✅ Browser extension connected - ready to capture DOM!")
            self.connected_clients.add(websocket)
            
            try:
                async for message in websocket:
                    try:
                        data = json.loads(message)
                        event_type = data.get('type', 'unknown')
                        
                        # Only show actual captured events when recording
                        if self.is_recording:
                            if event_type == 'browser_click':
                                selector = data.get('selector', '')[:40]
                                text = data.get('text', '')[:20]
                                print(f"  🌐 Click: {selector} '{text}'")
                        
                        # Queue the browser event
                        self.event_queue.put(('browser', data))
                        
                        # Send acknowledgment
                        await websocket.send(json.dumps({"status": "received"}))
                    except json.JSONDecodeError as e:
                        print(f"  [ERROR] Invalid JSON from extension: {e}")
                        print(f"  [ERROR] Raw message: {message[:100]}")
                    
            except websockets.exceptions.ConnectionClosed:
                pass  # Silent disconnect
            except Exception as e:
                if "closed" not in str(e).lower():
                    print(f"\n❌ WebSocket error: {e}")
            finally:
                self.connected_clients.discard(websocket)
        
        try:
            async with websockets.serve(handle_client, "localhost", 9876):
                await asyncio.Future()
        except Exception as e:
            print(f"❌ Failed to start WebSocket server: {e}")
            print("   Check if port 9876 is already in use")
            
    def start_event_processor(self):
        """Process events from queue in background"""
        def process_events():
            print("[DEBUG] Event processor started")
            while True:
                try:
                    event_type, data = self.event_queue.get(timeout=0.1)
                    
                    # Debug: Show queued event
                    print(f"[DEBUG] Processing {event_type} event from queue")
                    
                    if not self.is_recording:
                        print(f"[DEBUG] Skipping event - not recording")
                        continue
                        
                    if event_type == 'browser':
                        self.process_browser_event(data)
                    elif event_type == 'office':
                        self.process_office_event(data)
                        
                except queue.Empty:
                    continue
                except Exception as e:
                    print(f"❌ Event processor error: {e}")
                    import traceback
                    traceback.print_exc()
                    
        processor_thread = threading.Thread(target=process_events, daemon=True)
        processor_thread.start()
        
    def process_browser_event(self, data):
        """Process browser events from extension"""
        self.last_browser_event = data
        event_type = data.get('type', '')
        
        if event_type == 'browser_click':
            event = {
                "type": "browser_click",
                "selector": data.get('selector', ''),
                "text": data.get('text', '').strip()[:100],
                "url": data.get('url', ''),
                "xpath": data.get('xpath', ''),
                "tagName": data.get('tagName', ''),
                "timestamp": datetime.now().isoformat()
            }
            
            # Clean empty fields
            event = {k: v for k, v in event.items() if v}
            
            self.record_event(event)
            print(f"  🖱️ Captured browser click: {event.get('selector', 'element')}")
            print(f"     URL: {event.get('url', 'unknown')[:50]}...")
        
        elif event_type == 'browser_input':
            event = {
                "type": "browser_input",
                "selector": data.get('selector', ''),
                "value": data.get('value', ''),
                "inputType": data.get('inputType', ''),
                "name": data.get('name', ''),
                "timestamp": datetime.now().isoformat()
            }
            
            # Clean empty fields
            event = {k: v for k, v in event.items() if v}
            
            self.record_event(event)
            print(f"  ⌨️ Captured input: {event.get('selector', 'field')} = '{event.get('value', '')}'")
            
    def process_office_event(self, data):
        """Process Office context events"""
        if data:
            self.events[-1]['office_context'] = data
        
    async def inject_capture_script(self):
        """Inject capture script into the page"""
        try:
            await self.page.evaluate("""
                // Capture click events with selectors
                document.addEventListener('click', (e) => {
                    const target = e.target;
                    const selector = target.id ? `#${target.id}` : 
                                   target.className ? `.${target.className.split(' ')[0]}` : 
                                   target.tagName.toLowerCase();
                    
                    window.__capturedEvents = window.__capturedEvents || [];
                    window.__capturedEvents.push({
                        type: 'click',
                        selector: selector,
                        text: target.textContent?.substring(0, 100),
                        timestamp: new Date().toISOString()
                    });
                }, true);
                
                // Capture input events
                document.addEventListener('input', (e) => {
                    const target = e.target;
                    const selector = target.id ? `#${target.id}` : 
                                   target.className ? `.${target.className.split(' ')[0]}` : 
                                   target.tagName.toLowerCase();
                    
                    window.__capturedEvents = window.__capturedEvents || [];
                    window.__capturedEvents.push({
                        type: 'input',
                        selector: selector,
                        value: target.value,
                        timestamp: new Date().toISOString()
                    });
                }, true);
            """)
            
            # Monitor for navigation
            self.page.on('load', lambda: asyncio.create_task(self.inject_capture_script()))
            
        except Exception as e:
            print(f"⚠️  Could not inject capture script: {e}")
            
    async def get_browser_events(self):
        """Get captured browser events"""
        try:
            events = await self.page.evaluate("window.__capturedEvents || []")
            if events:
                # Clear the events
                await self.page.evaluate("window.__capturedEvents = []")
            return events
        except:
            return []
            
    def record_event(self, event_data):
        """Record an event with time since last event"""
        current_time = time.time()
        
        # Add time since last event
        if self.last_event_time:
            event_data['time_since_last'] = round(current_time - self.last_event_time, 3)
        else:
            event_data['time_since_last'] = 0
        
        self.last_event_time = current_time
        self.events.append(event_data)
        
    def watch_screenshots(self):
        """Watch for new screenshots on Desktop"""
        from pathlib import Path
        desktop = Path.home() / "Desktop"
        recording_start_time = time.time()  # Capture when recording started
        
        while self.is_recording:
            try:
                for file in desktop.glob("Screenshot*.png"):
                    # Only process if created after recording started
                    if file.stat().st_birthtime > recording_start_time:
                        if file not in self.known_screenshots:
                            self.known_screenshots.add(file)
                            # Record screenshot event
                            self.record_event({
                                "type": "screenshot",
                                "timestamp": datetime.now().isoformat(),
                                "file": str(file),
                                "filename": file.name
                            })
                            print(f"📸 Screenshot captured: {file.name}")
            except Exception as e:
                print(f"Screenshot watcher error: {e}")
            
            time.sleep(0.5)  # Check twice per second
    
    def start_recording(self):
        """Start recording user actions"""
        print("\n" + "="*40)
        print("🔴 RECORDING STARTED")
        print("="*40)
        print("Capturing:")
        print("  • Browser clicks and inputs")
        print("  • Keyboard shortcuts (copy/paste)")
        print("  • Excel/Word operations")
        print("  • Screenshots (automatic detection)")
        print("  • Time gaps between all actions")
        if self.voice.enabled:
            print("  • Hold RIGHT SHIFT to add voice annotation")
        print("\nPress 'q' to stop recording")
        print("="*40 + "\n")
        
        self.is_recording = True
        self.events = []
        self.last_event_time = None
        self.known_screenshots = set()  # Clear any previous screenshots
        
        # Start screenshot watcher thread
        self.screenshot_watcher_thread = threading.Thread(target=self.watch_screenshots)
        self.screenshot_watcher_thread.daemon = True
        self.screenshot_watcher_thread.start()
        
        # Notify browser extension that recording started
        # Use thread-safe method to broadcast
        if self.connected_clients and self.ws_loop:
            msg = json.dumps({"command": "start_recording"})
            for client in self.connected_clients.copy():
                try:
                    asyncio.run_coroutine_threadsafe(
                        client.send(msg),
                        self.ws_loop
                    )
                except Exception as e:
                    print(f"   ⚠️ Could not send to extension: {e}")
        
        # Add start event
        self.record_event({
            "type": "recording_started",
            "session": self.current_session_name,
            "timestamp": datetime.now().isoformat()
        })
        
        # Start keyboard listener
        self.keyboard_listener = keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release
        )
        self.keyboard_listener.start()
        
    async def broadcast_to_extension(self, message):
        """Broadcast message to connected browser extensions"""
        if self.connected_clients:
            msg = json.dumps(message)
            disconnected = set()
            for client in self.connected_clients:
                try:
                    await client.send(msg)
                except:
                    disconnected.add(client)
            # Remove disconnected clients
            self.connected_clients -= disconnected
    
    def stop_recording(self):
        """Stop recording"""
        self.is_recording = False
        
        # Notify browser extension that recording stopped
        # Use thread-safe method to broadcast
        if self.connected_clients and self.ws_loop:
            msg = json.dumps({"command": "stop_recording"})
            for client in self.connected_clients.copy():
                try:
                    asyncio.run_coroutine_threadsafe(
                        client.send(msg),
                        self.ws_loop
                    )
                except Exception as e:
                    print(f"   ⚠️ Could not send to extension: {e}")
                
        self.record_event({
            "type": "recording_stopped",
            "timestamp": datetime.now().isoformat()
        })
        
        print("\n" + "="*40)
        print("⏹ RECORDING STOPPED")
        print("="*40)
        print(f"Captured {len(self.events)} events")
        
        # Stop listener
        if hasattr(self, 'keyboard_listener'):
            self.keyboard_listener.stop()
            
    def on_key_press(self, key):
        """Handle key press"""
        # Special handling for right shift (voice annotation)
        if key == keyboard.Key.shift_r:
            if not self.space_pressed and self.is_recording and self.voice.enabled:
                self.space_pressed = True  # Keep variable name for compatibility
                self.voice.start_recording()
                print("  🎤 LISTENING... (release RIGHT SHIFT to stop)")
            return  # Don't interfere with shift functionality
        
        try:
            # Check for quit
            if hasattr(key, 'char') and key.char == 'q':
                if self.is_recording:
                    self.stop_recording()
                    return False  # Stop listener
                    
            # Track modifiers
            key_name = str(key).replace('Key.', '')
            if 'cmd' in key_name or 'ctrl' in key_name:
                self.current_modifiers.add('cmd')
                
            # Detect copy
            if hasattr(key, 'char') and key.char == 'c':
                if 'cmd' in self.current_modifiers:
                    # Capture Office context in background (non-blocking)
                    def capture_office():
                        office_ctx = self.office.get_context()
                        if office_ctx and len(self.events) > 0:
                            # Add office context to the last copy event
                            for event in reversed(self.events):
                                if event.get('type') == 'copy' and 'office_context' not in event:
                                    event['office_context'] = office_ctx
                                    break
                    
                    event = {
                        "type": "copy",
                        "timestamp": datetime.now().isoformat()
                    }
                    self.record_event(event)
                    
                    # Start thread to get Office context (non-blocking)
                    threading.Thread(target=capture_office, daemon=True).start()
                    
                    print("  📋 Captured copy operation")
                    
            # Detect paste
            elif hasattr(key, 'char') and key.char == 'v':
                if 'cmd' in self.current_modifiers:
                    event = {
                        "type": "paste",
                        "timestamp": datetime.now().isoformat()
                    }
                    # Add browser context if available
                    if self.last_browser_event:
                        event["browser_context"] = {
                            "url": self.last_browser_event.get('url', ''),
                            "selector": self.last_browser_event.get('selector', '')
                        }
                    self.record_event(event)
                    print("  📋 Captured paste operation")
                    
        except:
            pass
            
    def on_key_release(self, key):
        """Handle key release"""
        # Special handling for right shift release (stop voice recording)
        if key == keyboard.Key.shift_r and self.space_pressed:
            self.space_pressed = False
            if self.voice.enabled:
                print("  ⏹️  Processing voice annotation...")
                annotation = self.voice.stop_recording()
                if annotation:
                    # Add voice annotation to events
                    voice_event = {
                        "type": "voice_annotation",
                        "text": annotation['text'],
                        "timestamp": annotation['timestamp'],
                        "duration": annotation['duration']
                    }
                    self.record_event(voice_event)
                    print(f"  ✅ Voice: \"{annotation['text'][:50]}...\"" if len(annotation['text']) > 50 else f"  ✅ Voice: \"{annotation['text']}\"")
            return
            
        try:
            key_name = str(key).replace('Key.', '')
            if 'cmd' in key_name or 'ctrl' in key_name:
                self.current_modifiers.discard('cmd')
        except:
            pass
            
    async def run(self):
        """Main capture loop"""
        # Start browser with session
        if not await self.start_browser():
            return
            
        # Inject capture script
        await self.inject_capture_script()
        
        # Wait for user commands
        print("\nCommands:")
        print("  r - Start/stop recording")
        print("  e - Export captured events")
        print("  s - Save/update current session")
        print("  q - Quit")
        
        while True:
            command = input("\n> ").strip().lower()
            
            if command == 'r':
                if not self.is_recording:
                    self.start_recording()
                else:
                    self.stop_recording()
                    
            elif command == 'e':
                self.export_events()
                
            elif command == 's':
                # Save/update session
                if self.context:
                    name = self.current_session_name or input("Session name: ").strip()
                    username = input("Username (optional): ").strip()
                    await self.session_library.save_session(name, self.context, username)
                    
            elif command == 'q':
                print("Exiting...")
                break
                
        # Cleanup
        if self.voice.enabled:
            self.voice.cleanup()
        if self.browser:
            await self.browser.close()
        if hasattr(self, 'playwright'):
            await self.playwright.stop()
            
    def export_events(self):
        """Export captured events with optional naming"""
        if not self.events:
            print("No events to export")
            return
        
        # Calculate recording duration
        start_time = None
        end_time = None
        for event in self.events:
            if event.get('type') == 'recording_started':
                start_time = event.get('timestamp')
            elif event.get('type') == 'recording_stopped':
                end_time = event.get('timestamp')
        
        duration = None
        if start_time and end_time:
            from datetime import datetime as dt
            start = dt.fromisoformat(start_time)
            end = dt.fromisoformat(end_time)
            duration_seconds = (end - start).total_seconds()
            duration = f"{int(duration_seconds // 60)}m {int(duration_seconds % 60)}s"
        
        # Prompt for recording name
        print("\n" + "="*50)
        print("📝 EXPORT RECORDING")
        print("="*50)
        
        recording_name = input("\nEnter recording name (or press Enter for timestamp): ").strip()
        description = input("Optional description: ").strip()
        
        # Create filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date_folder = datetime.now().strftime("%Y-%m-%d")
        
        if recording_name:
            # Clean the name (remove special chars that could cause issues)
            clean_name = "".join(c for c in recording_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            clean_name = clean_name.replace(' ', '_')
            filename = f"{clean_name}.json"
        else:
            filename = f"capture_{timestamp}.json"
        
        # Create date folder if using it
        use_date_folders = input("\nOrganize by date? (y/n, default: n): ").strip().lower() == 'y'
        
        if use_date_folders:
            folder_path = os.path.join("recordings", date_folder)
            os.makedirs(folder_path, exist_ok=True)
            filepath = os.path.join(folder_path, filename)
        else:
            folder_path = "recordings"
            os.makedirs(folder_path, exist_ok=True)
            filepath = os.path.join(folder_path, filename)
        
        # Check if file exists and handle duplicates
        if os.path.exists(filepath):
            overwrite = input(f"\n⚠️  File '{filename}' already exists. Overwrite? (y/n): ").strip().lower()
            if overwrite != 'y':
                # Add timestamp to make unique
                base_name = filename.rsplit('.', 1)[0]
                filename = f"{base_name}_{timestamp}.json"
                filepath = os.path.join(folder_path, filename)
        
        # Count event types
        event_summary = {}
        for event in self.events:
            event_type = event.get('type', 'unknown')
            event_summary[event_type] = event_summary.get(event_type, 0) + 1
        
        # Prepare export data with metadata
        export_data = {
            "metadata": {
                "name": recording_name or f"capture_{timestamp}",
                "description": description,
                "timestamp": datetime.now().isoformat(),
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M:%S"),
                "duration": duration,
                "session": self.current_session_name,
                "events_count": len(self.events),
                "event_summary": event_summary
            },
            "session": self.current_session_name,
            "session_file": str(self.session_library.get_session_file(self.current_session_name)),
            "events": self.events
        }
        
        # Save the file
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        # Print summary
        print("\n" + "="*50)
        print("✅ RECORDING EXPORTED SUCCESSFULLY")
        print("="*50)
        print(f"📁 File: {filepath}")
        print(f"📝 Name: {recording_name or 'Unnamed'}")
        if description:
            print(f"📄 Description: {description}")
        print(f"🕐 Duration: {duration or 'Unknown'}")
        print(f"📊 Events: {len(self.events)}")
        print("\nEvent Summary:")
        for event_type, count in event_summary.items():
            if event_type not in ['recording_started', 'recording_stopped']:
                print(f"  • {event_type}: {count}")
        print("="*50)


def main():
    """Main entry point"""
    print("="*60)
    print("PROCESS CAPTURE WITH SESSION MANAGEMENT")
    print("="*60)
    print("\nThis tool allows you to:")
    print("1. Use existing saved sessions (no login needed)")
    print("2. Create and save new sessions")
    print("3. Capture workflows with session context")
    
    capture = SessionCapture()
    asyncio.run(capture.run())


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nStopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")