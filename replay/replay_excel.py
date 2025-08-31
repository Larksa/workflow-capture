#!/usr/bin/env python3
"""
Excel Replay - Automated form filling from Excel data
Uses saved sessions to skip login and process Excel rows
"""

import asyncio
import json
import sys
import os
import pandas as pd
from pathlib import Path
from playwright.async_api import async_playwright
import time

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

from session_manager import SessionLibrary


class SessionExcelReplay:
    def __init__(self, excel_file):
        """
        Initialize replay with Excel file
        
        Args:
            excel_file: Path to Excel file with data
        """
        self.excel_file = excel_file
        self.session_library = SessionLibrary()
        self.contacts = []
        self.capture_data = None
        
    def load_excel(self):
        """Load data from Excel file"""
        try:
            df = pd.read_excel(self.excel_file)
            self.contacts = df.to_dict('records')
            
            print(f"📊 Loaded {len(df)} rows from Excel")
            print(f"   Columns: {', '.join(df.columns.tolist())}")
            
            # Preview
            print("\n📋 Data preview:")
            for i, contact in enumerate(self.contacts[:3], 1):
                print(f"   {i}. {contact}")
            if len(self.contacts) > 3:
                print(f"   ... and {len(self.contacts) - 3} more rows")
                
            return True
            
        except Exception as e:
            print(f"❌ Error loading Excel: {e}")
            return False
            
    def load_capture(self, capture_file):
        """Load a capture file to understand the workflow"""
        try:
            with open(capture_file, 'r') as f:
                self.capture_data = json.load(f)
                
            events = self.capture_data.get('events', [])
            session_name = self.capture_data.get('session', 'Unknown')
            
            print(f"📝 Loaded capture file")
            print(f"   Session: {session_name}")
            print(f"   Events: {len(events)}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error loading capture: {e}")
            return False
            
    async def add_contact(self, page, contact):
        """Add a single contact (ActiveCampaign example)"""
        try:
            # Click Add Contact button
            await page.click('.create', timeout=5000)
            await page.wait_for_timeout(1000)
            
            # Fill fields
            first_name = contact.get('First Name') or contact.get('first_name') or ''
            if first_name:
                await page.fill('#add-contact-first-name', str(first_name))
                
            last_name = contact.get('Last Name') or contact.get('last_name') or ''
            if last_name:
                await page.fill('#add-contact-last-name', str(last_name))
                
            email = contact.get('Email') or contact.get('email') or ''
            if email:
                await page.fill('#add-contact-email', str(email))
            else:
                await page.keyboard.press('Escape')
                return False
                
            phone = contact.get('Phone') or contact.get('phone') or ''
            if phone:
                phone_field = await page.query_selector('#add-contact-phone')
                if phone_field:
                    await page.fill('#add-contact-phone', str(phone))
                    
            company = contact.get('Company') or contact.get('company') or ''
            if company:
                company_field = await page.query_selector('#add-contact-orgname')
                if company_field:
                    await page.fill('#add-contact-orgname', str(company))
                    
            # Submit
            await page.click('button:has-text("Add"), text="Add"')
            await page.wait_for_timeout(2000)
            
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            try:
                await page.keyboard.press('Escape')
            except:
                pass
            return False
            
    async def run(self):
        """Run the replay with session library"""
        if not self.contacts:
            print("❌ No data loaded from Excel")
            return
            
        print("\n" + "="*60)
        print("🚀 REPLAY WITH SESSION LIBRARY")
        print("="*60)
        
        # Select session from library
        selected_session = self.session_library.display_session_menu()
        
        if not selected_session or selected_session in ["NEW", "REFRESH", "DELETE"]:
            print("❌ Please select an existing session for replay")
            return
            
        # Load the session
        print(f"\n📂 Loading session '{selected_session}'...")
        session_state = self.session_library.load_session(selected_session)
        
        if not session_state:
            print("❌ Failed to load session")
            return
            
        # Get session profile
        profile = self.session_library.profiles.get(selected_session, {})
        
        print(f"\n✅ Session loaded!")
        print(f"   User: {profile.get('username', 'Unknown')}")
        print(f"   Domain: {profile.get('domain', 'Unknown')}")
        print(f"   Last used: {profile.get('last_used', 'Unknown')[:19]}")
        
        # Start browser with session
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            
            # Create context with saved session (automatic login!)
            context = await browser.new_context(storage_state=session_state)
            page = await context.new_page()
            
            print("\n🌐 Browser started with saved session")
            print("✅ Already logged in - no authentication needed!")
            
            # Navigate to target page
            target_url = profile.get('last_url', '')
            if not target_url or target_url == 'about:blank':
                target_url = input("\nEnter target URL (e.g., https://app.com/contacts): ").strip()
                
            if target_url:
                print(f"\n📍 Navigating to {target_url}...")
                try:
                    await page.goto(target_url)
                    await page.wait_for_timeout(3000)
                except Exception as e:
                    print(f"⚠️  Navigation error: {e}")
                    
            # Check if we're logged in
            print("\n🔍 Verifying session is still valid...")
            
            # Look for common logged-in indicators
            logged_in = True
            login_indicators = ['input[type="password"]', '.login-form', '#login']
            for indicator in login_indicators:
                if await page.query_selector(indicator):
                    logged_in = False
                    break
                    
            if not logged_in:
                print("⚠️  Session expired - manual login may be required")
                print("Please log in manually if needed...")
                input("Press Enter when ready to continue...")
                
                # Update session after manual login
                print("💾 Updating session for next time...")
                await self.session_library.save_session(
                    selected_session, context, profile.get('username')
                )
            else:
                print("✅ Session valid - ready to process data!")
                
            # Process Excel data
            print(f"\n📋 Processing {len(self.contacts)} rows from Excel...")
            print("="*60)
            
            success_count = 0
            for i, contact in enumerate(self.contacts, 1):
                name = f"{contact.get('First Name', '')} {contact.get('Last Name', '')}".strip()
                email = contact.get('Email', 'No email')
                
                print(f"\n🔄 Row {i}/{len(self.contacts)}: {name}")
                print(f"   Email: {email}")
                
                if await self.add_contact(page, contact):
                    success_count += 1
                    print(f"   ✅ Added successfully")
                else:
                    print(f"   ❌ Failed to add")
                    
                # Delay between entries
                if i < len(self.contacts):
                    await page.wait_for_timeout(1000)
                    
            # Summary
            print("\n" + "="*60)
            print(f"✅ COMPLETED!")
            print(f"   Processed: {success_count}/{len(self.contacts)} rows")
            print(f"   Session: {selected_session}")
            
            # Update session for next use
            print("\n💾 Updating session for next run...")
            await self.session_library.save_session(
                selected_session, context, profile.get('username')
            )
            
            print("="*60)
            
            # Keep browser open briefly
            print("\n🔍 Browser will close in 5 seconds...")
            await page.wait_for_timeout(5000)
            
            await browser.close()


def main():
    """Main function"""
    print("="*60)
    print("EXCEL REPLAY WITH SESSION LIBRARY")
    print("="*60)
    print("\nThis tool:")
    print("1. Uses saved sessions (no login needed!)")
    print("2. Processes data from Excel")
    print("3. Updates sessions for future use")
    
    # Get Excel file
    excel_path = input("\n📊 Enter Excel file path: ").strip()
    excel_path = excel_path.strip('"').strip("'")
    
    # Check for sample file
    if not excel_path and Path("sample_contacts_20250822.xlsx").exists():
        use_sample = input("Use sample_contacts_20250822.xlsx? (y/n): ").lower()
        if use_sample == 'y':
            excel_path = "sample_contacts_20250822.xlsx"
            
    if not Path(excel_path).exists():
        print(f"❌ File not found: {excel_path}")
        return
        
    # Optional: Load capture file for workflow reference
    use_capture = input("\n📝 Load capture file for workflow? (y/n): ").lower()
    capture_file = None
    if use_capture == 'y':
        capture_file = input("Capture file path: ").strip().strip('"').strip("'")
        
    # Create replay instance
    replay = SessionExcelReplay(excel_path)
    
    # Load Excel
    if not replay.load_excel():
        return
        
    # Load capture if provided
    if capture_file:
        replay.load_capture(capture_file)
        
    # Confirm
    print("\n" + "="*60)
    print("Ready to replay with Excel data")
    print("="*60)
    print(f"Excel rows: {len(replay.contacts)}")
    print("Session: Will select from library")
    
    confirm = input("\n▶️  Start replay? (y/n): ").lower()
    if confirm != 'y':
        print("Cancelled")
        return
        
    # Run replay
    asyncio.run(replay.run())
    

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹ Stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")