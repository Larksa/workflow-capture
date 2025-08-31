#!/usr/bin/env python3
"""
Excel Replay with Session Persistence
Saves login session after first run, reuses for subsequent runs
Supports both Chrome (with existing cookies) and Chromium
"""

import asyncio
import json
import pandas as pd
from pathlib import Path
from playwright.async_api import async_playwright
from session_manager import SessionManager
import time


class SessionReplay:
    def __init__(self, excel_file, use_chrome=False):
        """
        Initialize with Excel file and browser preference
        
        Args:
            excel_file: Path to Excel file with contact data
            use_chrome: If True, use actual Chrome browser; if False, use Chromium
        """
        self.excel_file = excel_file
        self.use_chrome = use_chrome
        self.contacts = []
        self.session_manager = SessionManager()
        self.domain = "autismspectrumelearning.activehosted.com"
        
    def load_excel(self):
        """Load contacts from Excel file"""
        try:
            df = pd.read_excel(self.excel_file)
            print(f"📊 Loaded {len(df)} rows from Excel")
            print(f"   Columns: {', '.join(df.columns.tolist())}")
            
            self.contacts = df.to_dict('records')
            
            print("\n📋 Preview of contacts:")
            for i, contact in enumerate(self.contacts[:3], 1):
                name = f"{contact.get('First Name', '')} {contact.get('Last Name', '')}".strip()
                email = contact.get('Email', 'No email')
                print(f"   {i}. {name} ({email})")
            if len(self.contacts) > 3:
                print(f"   ... and {len(self.contacts) - 3} more")
                
            return True
            
        except Exception as e:
            print(f"❌ Error loading Excel: {e}")
            return False
            
    async def add_contact(self, page, contact):
        """Add a single contact to ActiveCampaign"""
        try:
            # Click "Add a contact" button
            await page.click('.create', timeout=5000)
            await page.wait_for_timeout(1000)
            
            # Fill First Name
            first_name = contact.get('First Name') or contact.get('first_name') or ''
            if first_name:
                await page.fill('#add-contact-first-name', str(first_name))
                
            # Fill Last Name
            last_name = contact.get('Last Name') or contact.get('last_name') or ''
            if last_name:
                await page.fill('#add-contact-last-name', str(last_name))
                
            # Fill Email (required)
            email = contact.get('Email') or contact.get('email') or ''
            if email:
                await page.fill('#add-contact-email', str(email))
            else:
                print(f"   ⚠️  No email found, skipping...")
                await page.keyboard.press('Escape')
                return False
                
            # Fill Phone if available
            phone = contact.get('Phone') or contact.get('phone') or ''
            if phone:
                phone_field = await page.query_selector('#add-contact-phone')
                if phone_field:
                    await page.fill('#add-contact-phone', str(phone))
                    
            # Fill Company if available
            company = contact.get('Company') or contact.get('company') or ''
            if company:
                company_field = await page.query_selector('#add-contact-orgname')
                if company_field:
                    await page.fill('#add-contact-orgname', str(company))
                    
            # Click Add button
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
        """Run the replay with session management"""
        if not self.contacts:
            print("❌ No contacts loaded")
            return
            
        print("\n" + "="*60)
        print("🚀 STARTING BROWSER AUTOMATION")
        print("="*60)
        
        if self.use_chrome:
            print("🌐 Using Chrome browser (with your existing cookies)")
        else:
            print("🌐 Using Chromium browser (with saved session)")
            
        async with async_playwright() as p:
            # Browser setup
            if self.use_chrome:
                # Use actual Chrome with existing profile
                print("📱 Connecting to Chrome...")
                browser = await p.chromium.launch(
                    channel='chrome',  # Use actual Chrome
                    headless=False
                )
                context = await browser.new_context()
            else:
                # Use Chromium with session management
                print("📱 Launching Chromium...")
                browser = await p.chromium.launch(headless=False)
                
                # Try to load saved session
                saved_session = self.session_manager.load_session(self.domain)
                
                if saved_session:
                    print("🔐 Loading saved session...")
                    context = await browser.new_context(storage_state=saved_session)
                else:
                    print("🔓 No saved session, will save after login")
                    context = await browser.new_context()
                    
            page = await context.new_page()
            
            try:
                # Navigate to ActiveCampaign
                print(f"\n📍 Navigating to {self.domain}...")
                await page.goto(f'https://{self.domain}/app/contacts')
                
                # Check if login is needed
                await page.wait_for_timeout(3000)
                
                # Look for login form
                login_needed = await page.query_selector('input[type="password"], #password')
                
                if login_needed:
                    if self.use_chrome:
                        print("\n⚠️  Chrome requires login (cookies might be different profile)")
                    else:
                        print("\n🔐 Login required - please log in manually")
                        
                    print("📝 Please complete the login in the browser window")
                    print("⏳ Waiting for login to complete...")
                    
                    # Wait for successful login (contacts page loads)
                    try:
                        await page.wait_for_selector('.create', timeout=120000)  # 2 min timeout
                        print("✅ Login successful!")
                        
                        # Save session for next time (Chromium only)
                        if not self.use_chrome:
                            print("\n💾 Saving session for future use...")
                            await self.session_manager.save_session(context, self.domain)
                            print("   Next run will skip login automatically!")
                            
                    except:
                        print("❌ Login timeout - please try again")
                        return
                else:
                    print("✅ Already logged in!")
                    # Make sure we're on contacts page
                    if '/contacts' not in page.url:
                        await page.goto(f'https://{self.domain}/app/contacts')
                        
                # Wait for page to be ready
                await page.wait_for_selector('.create', timeout=10000)
                print("✅ Contacts page ready!")
                
                # Process contacts
                print(f"\n📋 Adding {len(self.contacts)} contacts...")
                print("="*60)
                
                success_count = 0
                for i, contact in enumerate(self.contacts, 1):
                    name = f"{contact.get('First Name', '')} {contact.get('Last Name', '')}".strip()
                    email = contact.get('Email', 'No email')
                    
                    print(f"\n🔄 Contact {i}/{len(self.contacts)}: {name}")
                    print(f"   Email: {email}")
                    
                    if await self.add_contact(page, contact):
                        success_count += 1
                        print(f"   ✅ Added successfully")
                    else:
                        print(f"   ❌ Failed to add")
                        
                    # Delay between contacts
                    if i < len(self.contacts):
                        await page.wait_for_timeout(1000)
                        
                # Summary
                print("\n" + "="*60)
                print(f"✅ COMPLETED!")
                print(f"   Successfully added: {success_count}/{len(self.contacts)} contacts")
                
                if not self.use_chrome and success_count > 0:
                    # Save updated session (might have new tokens)
                    await self.session_manager.save_session(context, self.domain)
                    
                print("="*60)
                
                # Keep browser open briefly
                print("\n🔍 Browser will close in 5 seconds...")
                await page.wait_for_timeout(5000)
                
            except Exception as e:
                print(f"\n❌ Automation error: {e}")
                
            finally:
                await browser.close()
                print("\n👋 Browser closed")


def main():
    """Main function with user interaction"""
    print("="*60)
    print("EXCEL TO ACTIVECAMPAIGN WITH SESSION PERSISTENCE")
    print("="*60)
    
    # Browser choice
    print("\n🌐 Browser Options:")
    print("1. Chrome (use your existing browser with cookies)")
    print("2. Chromium (separate browser with saved sessions)")
    browser_choice = input("\nChoose browser (1 or 2): ").strip()
    use_chrome = (browser_choice == "1")
    
    if use_chrome:
        print("\n✅ Using Chrome - will use your existing cookies")
        print("   Note: Make sure you're logged into ActiveCampaign in Chrome")
    else:
        print("\n✅ Using Chromium - will save session after first login")
        print("   Note: Login only needed once, then automatic")
        
    # Get Excel file
    excel_path = input("\n📊 Enter Excel file path (or drag & drop): ").strip()
    excel_path = excel_path.strip('"').strip("'")
    
    if not Path(excel_path).exists():
        # Try sample file
        if not excel_path and Path("sample_contacts_20250822.xlsx").exists():
            excel_path = "sample_contacts_20250822.xlsx"
            print(f"   Using sample file: {excel_path}")
        else:
            print(f"❌ File not found: {excel_path}")
            return
            
    # Create replay instance
    replay = SessionReplay(excel_path, use_chrome=use_chrome)
    
    # Load Excel data
    if not replay.load_excel():
        return
        
    # Show saved sessions
    if not use_chrome:
        print("\n📁 Saved Sessions:")
        sessions = replay.session_manager.list_sessions()
        if sessions:
            for s in sessions:
                if replay.domain in s['domain']:
                    print(f"  ✓ {s['domain']} - saved {s['saved_at'][:10]}")
        else:
            print("  No saved sessions yet (will save after first login)")
            
    # Confirm
    print("\n" + "="*60)
    print("Ready to add contacts to ActiveCampaign")
    print("="*60)
    
    if use_chrome:
        print("⚠️  Using Chrome - make sure you're logged in already")
    else:
        print("⚠️  Using Chromium - login saved for future runs")
        
    confirm = input("\n▶️  Start automation? (y/n): ").lower()
    if confirm != 'y':
        print("Cancelled")
        return
        
    # Run automation
    asyncio.run(replay.run())
    

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹ Stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")