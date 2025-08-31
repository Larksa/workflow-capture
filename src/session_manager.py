#!/usr/bin/env python3
"""
Session Library - Manage multiple browser sessions for different services
Allows reusing existing logins for both capture and replay
"""

import json
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
import asyncio
from playwright.async_api import async_playwright


class SessionLibrary:
    def __init__(self, library_dir: str = "saved_sessions"):
        """
        Initialize session library
        
        Args:
            library_dir: Directory to store all session files
        """
        self.library_dir = Path(library_dir)
        self.library_dir.mkdir(exist_ok=True)
        self.profiles_file = self.library_dir / "session_profiles.json"
        self.profiles = self.load_profiles()
        
    def load_profiles(self) -> Dict:
        """Load session profiles metadata"""
        if self.profiles_file.exists():
            try:
                with open(self.profiles_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
        
    def save_profiles(self):
        """Save session profiles metadata"""
        with open(self.profiles_file, 'w') as f:
            json.dump(self.profiles, f, indent=2)
            
    def get_session_file(self, name: str) -> Path:
        """Get path to session file"""
        safe_name = name.replace(' ', '_').replace('/', '_')
        return self.library_dir / f"{safe_name}_session.json"
        
    async def save_session(self, name: str, context, username: str = None, 
                          description: str = None) -> bool:
        """
        Save a browser session with metadata
        
        Args:
            name: Friendly name for the session (e.g., "ActiveCampaign")
            context: Playwright browser context
            username: Optional username/email for this session
            description: Optional description
            
        Returns:
            True if saved successfully
        """
        try:
            # Get current page info
            pages = context.pages
            current_url = ""
            if pages:
                current_url = pages[0].url
                
            # Capture session state
            session_state = await context.storage_state()
            
            # Save session file
            session_file = self.get_session_file(name)
            with open(session_file, 'w') as f:
                json.dump(session_state, f, indent=2)
                
            # Update profiles metadata
            self.profiles[name] = {
                "name": name,
                "username": username or "Unknown",
                "description": description or "",
                "last_used": datetime.now().isoformat(),
                "last_url": current_url,
                "domain": self.extract_domain(current_url),
                "cookies_count": len(session_state.get('cookies', [])),
                "origins_count": len(session_state.get('origins', [])),
                "expires_estimate": (datetime.now() + timedelta(days=30)).isoformat(),
                "file": session_file.name
            }
            self.save_profiles()
            
            print(f"✅ Session '{name}' saved successfully")
            print(f"   Username: {username or 'Unknown'}")
            print(f"   Cookies: {len(session_state.get('cookies', []))}")
            print(f"   Origins: {len(session_state.get('origins', []))}")
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to save session '{name}': {e}")
            return False
            
    def load_session(self, name: str) -> Optional[Dict]:
        """
        Load a saved session by name
        
        Args:
            name: Session name
            
        Returns:
            Session state dict or None if not found/expired
        """
        session_file = self.get_session_file(name)
        
        if not session_file.exists():
            print(f"❌ Session '{name}' not found")
            return None
            
        try:
            with open(session_file, 'r') as f:
                session_state = json.load(f)
                
            # Update last used time
            if name in self.profiles:
                self.profiles[name]['last_used'] = datetime.now().isoformat()
                self.save_profiles()
                
            return session_state
            
        except Exception as e:
            print(f"❌ Failed to load session '{name}': {e}")
            return None
            
    def list_sessions(self, detailed: bool = True) -> List[Dict]:
        """
        List all available sessions
        
        Args:
            detailed: Include full details
            
        Returns:
            List of session information
        """
        sessions = []
        
        for name, profile in self.profiles.items():
            session_info = {
                'name': name,
                'username': profile.get('username', 'Unknown'),
                'status': self.get_session_status(profile),
                'last_used': profile.get('last_used', 'Unknown'),
                'domain': profile.get('domain', 'Unknown')
            }
            
            if detailed:
                session_info.update({
                    'description': profile.get('description', ''),
                    'cookies': profile.get('cookies_count', 0),
                    'expires': profile.get('expires_estimate', 'Unknown'),
                    'file': profile.get('file', '')
                })
                
            sessions.append(session_info)
            
        # Sort by last used (most recent first)
        sessions.sort(key=lambda x: x['last_used'], reverse=True)
        
        return sessions
        
    def get_session_status(self, profile: Dict) -> str:
        """
        Determine session status based on age
        
        Args:
            profile: Session profile metadata
            
        Returns:
            Status emoji and text
        """
        try:
            last_used = datetime.fromisoformat(profile['last_used'])
            age = datetime.now() - last_used
            
            if age < timedelta(hours=24):
                return "✅ Active"
            elif age < timedelta(days=7):
                return "⚠️ May need refresh"
            else:
                return "❌ Likely expired"
        except:
            return "❓ Unknown"
            
    def delete_session(self, name: str) -> bool:
        """
        Delete a saved session
        
        Args:
            name: Session name
            
        Returns:
            True if deleted successfully
        """
        session_file = self.get_session_file(name)
        
        try:
            if session_file.exists():
                session_file.unlink()
                
            if name in self.profiles:
                del self.profiles[name]
                self.save_profiles()
                
            print(f"✅ Session '{name}' deleted")
            return True
            
        except Exception as e:
            print(f"❌ Failed to delete session '{name}': {e}")
            return False
            
    def extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        try:
            from urllib.parse import urlparse
            return urlparse(url).netloc
        except:
            return "Unknown"
            
    def display_session_menu(self) -> Optional[str]:
        """
        Display interactive session selection menu
        
        Returns:
            Selected session name or None
        """
        sessions = self.list_sessions()
        
        print("\n" + "="*60)
        print("📚 SESSION LIBRARY")
        print("="*60)
        
        if not sessions:
            print("No saved sessions available")
            print("\nOptions:")
            print("1. Create new session")
            print("2. Cancel")
            
            choice = input("\nSelect option: ").strip()
            return "NEW" if choice == "1" else None
            
        # Display sessions
        for i, session in enumerate(sessions, 1):
            print(f"\n{i}. {session['name']} ({session['username']})")
            print(f"   Domain: {session['domain']}")
            print(f"   Last used: {session['last_used'][:19]}")
            print(f"   Status: {session['status']}")
            
        # Options
        print(f"\n{len(sessions) + 1}. [+] Create new session")
        print(f"{len(sessions) + 2}. [↻] Refresh existing session")
        print(f"{len(sessions) + 3}. [🗑] Delete session")
        print(f"{len(sessions) + 4}. [❌] Cancel")
        
        # Get choice
        try:
            choice = int(input("\nSelect option: ").strip())
            
            if 1 <= choice <= len(sessions):
                return sessions[choice - 1]['name']
            elif choice == len(sessions) + 1:
                return "NEW"
            elif choice == len(sessions) + 2:
                return "REFRESH"
            elif choice == len(sessions) + 3:
                return "DELETE"
            else:
                return None
                
        except:
            return None
            
    async def capture_current_session(self, page, name: str = None) -> Dict:
        """
        Capture session from currently open page
        
        Args:
            page: Playwright page object
            name: Optional name for the session
            
        Returns:
            Session state dict
        """
        try:
            context = page.context()
            session_state = await context.storage_state()
            
            # Auto-generate name if not provided
            if not name:
                domain = self.extract_domain(await page.url())
                name = domain.replace('.', '_')
                
            # Try to extract username from page
            username = await self.try_extract_username(page)
            
            # Save to library
            await self.save_session(name, context, username)
            
            return session_state
            
        except Exception as e:
            print(f"❌ Failed to capture session: {e}")
            return None
            
    async def try_extract_username(self, page) -> Optional[str]:
        """
        Try to extract username/email from the current page
        
        Args:
            page: Playwright page object
            
        Returns:
            Username/email if found
        """
        try:
            # Common selectors for username/email display
            selectors = [
                '[data-test*="user"]',
                '[data-test*="email"]',
                '.user-email',
                '.username',
                '.account-email',
                '[class*="user-info"]',
                '[class*="account-info"]'
            ]
            
            for selector in selectors:
                element = await page.query_selector(selector)
                if element:
                    text = await element.text_content()
                    if text and '@' in text:
                        return text.strip()
                        
        except:
            pass
            
        return None


# CLI for testing
if __name__ == "__main__":
    library = SessionLibrary()
    
    print("Session Library Test")
    print("="*50)
    
    # Show menu
    selected = library.display_session_menu()
    
    if selected:
        print(f"\nSelected: {selected}")
        
        if selected == "NEW":
            print("Would create new session...")
        elif selected == "REFRESH":
            print("Would refresh session...")
        elif selected == "DELETE":
            # Delete menu
            sessions = library.list_sessions()
            print("\nWhich session to delete?")
            for i, s in enumerate(sessions, 1):
                print(f"{i}. {s['name']}")
            try:
                choice = int(input("Choice: "))
                if 1 <= choice <= len(sessions):
                    library.delete_session(sessions[choice-1]['name'])
            except:
                print("Cancelled")
        else:
            # Load selected session
            session = library.load_session(selected)
            if session:
                print(f"✅ Loaded session with {len(session.get('cookies', []))} cookies")
    else:
        print("\nCancelled")