#!/usr/bin/env python3
"""
Browser Bridge - Simple WebSocket server for browser extension communication
Receives DOM selectors and element info from browser extension
"""

import asyncio
import websockets
import json
import threading
import queue
from datetime import datetime


class BrowserBridge:
    def __init__(self):
        self.port = 9876
        self.event_queue = queue.Queue()
        self.last_context = None
        self.server = None
        
    def start(self):
        """Start WebSocket server in background"""
        asyncio.set_event_loop(asyncio.new_event_loop())
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self._start_server())
        
    async def _start_server(self):
        """Start the WebSocket server"""
        print(f"Browser bridge starting on ws://localhost:{self.port}")
        async with websockets.serve(self.handle_connection, "localhost", self.port):
            await asyncio.Future()  # Run forever
            
    async def handle_connection(self, websocket, path):
        """Handle browser extension connection"""
        print("Browser extension connected")
        try:
            async for message in websocket:
                data = json.loads(message)
                
                # Store context with timestamp
                data['timestamp'] = datetime.now().isoformat()
                self.last_context = data
                self.event_queue.put(data)
                
                # Send acknowledgment
                await websocket.send(json.dumps({"status": "received"}))
                
        except websockets.exceptions.ConnectionClosed:
            print("Browser extension disconnected")
        except Exception as e:
            print(f"Browser bridge error: {e}")
            
    def get_last_context(self):
        """Get the most recent browser context"""
        return self.last_context
        
    def clear_queue(self):
        """Clear the event queue"""
        while not self.event_queue.empty():
            try:
                self.event_queue.get_nowait()
            except:
                break
        self.last_context = None


# Simple test server
if __name__ == "__main__":
    bridge = BrowserBridge()
    print("Starting browser bridge for testing...")
    bridge.start()