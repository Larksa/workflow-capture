#!/usr/bin/env python3
"""
Exporter - Generate automation code from captured events
Simple templates for different automation frameworks
"""

import json
from datetime import datetime


class Exporter:
    def export(self, events, format_type):
        """Export events in requested format"""
        if format_type == "json":
            return self.export_json(events)
        elif format_type == "playwright":
            return self.export_playwright(events)
        elif format_type == "selenium":
            return self.export_selenium(events)
        elif format_type == "python":
            return self.export_python_desktop(events)
        elif format_type == "combined":
            return self.export_combined(events)
        else:
            return self.export_json(events)
            
    def export_json(self, events):
        """Export raw JSON with all context"""
        export_data = {
            "captured_at": datetime.now().isoformat(),
            "total_events": len(events),
            "events": events
        }
        return json.dumps(export_data, indent=2)
        
    def export_playwright(self, events):
        """Generate Playwright automation script"""
        script = '''"""
Generated Playwright Automation Script
Captured by Process Capture Studio V2
"""

from playwright.sync_api import sync_playwright
import time

def run():
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        
'''
        
        # Process events
        current_url = None
        for event in events:
            # Add voice annotations as comments
            if event.get('type') == 'voice_annotation':
                text = event.get('text', '')
                duration = event.get('duration', 0)
                script += f"        # 🎤 Voice annotation ({duration:.1f}s): \"{text}\"\n\n"
                continue
                
            if event.get('type') == 'mouse' and 'browser_context' in event:
                ctx = event['browser_context']
                
                # Navigate if URL changed
                if ctx.get('url') and ctx['url'] != current_url:
                    current_url = ctx['url']
                    script += f"        # Navigate to {current_url}\n"
                    script += f"        page.goto('{current_url}')\n"
                    script += f"        page.wait_for_load_state('networkidle')\n\n"
                
                # Click on element
                selector = ctx.get('selector', '')
                text = ctx.get('text', '')[:30]
                script += f"        # Click on '{text}'\n"
                script += f"        page.click('{selector}')\n"
                script += f"        time.sleep(1)\n\n"
                
            elif event.get('type') == 'browser_input':
                # Form input
                selector = event.get('selector', '')
                value = event.get('value', '')
                script += f"        # Fill input field\n"
                script += f"        page.fill('{selector}', '{value}')\n\n"
                
            elif event.get('type') == 'keyboard':
                combo = event.get('combo', '')
                if combo in ['Cmd+C', 'Ctrl+C']:
                    script += f"        # Copy action\n"
                    if 'office_context' in event:
                        office = event['office_context']
                        if office.get('application') == 'Excel':
                            script += f"        # From Excel cell {office.get('cell', '')}: {office.get('value', '')}\n"
                elif combo in ['Cmd+V', 'Ctrl+V']:
                    script += f"        # Paste action\n"
                    
        script += '''        
        # Keep browser open for review
        input("Press Enter to close browser...")
        browser.close()

if __name__ == "__main__":
    run()
'''
        return script
        
    def export_selenium(self, events):
        """Generate Selenium automation script"""
        script = '''"""
Generated Selenium Automation Script
Captured by Process Capture Studio V2
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

def run():
    # Setup Chrome driver
    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 10)
    
'''
        
        current_url = None
        for event in events:
            # Add voice annotations as comments
            if event.get('type') == 'voice_annotation':
                text = event.get('text', '')
                duration = event.get('duration', 0)
                script += f"    # 🎤 Voice annotation ({duration:.1f}s): \"{text}\"\n\n"
                continue
                
            if event.get('type') == 'mouse' and 'browser_context' in event:
                ctx = event['browser_context']
                
                # Navigate if URL changed
                if ctx.get('url') and ctx['url'] != current_url:
                    current_url = ctx['url']
                    script += f"    # Navigate to {current_url}\n"
                    script += f"    driver.get('{current_url}')\n"
                    script += f"    time.sleep(2)\n\n"
                
                # Click on element
                selector = ctx.get('selector', '')
                text = ctx.get('text', '')[:30]
                xpath = ctx.get('xpath', '')
                
                script += f"    # Click on '{text}'\n"
                if selector.startswith('#'):
                    script += f"    element = wait.until(EC.element_to_be_clickable((By.ID, '{selector[1:]}')))\n"
                elif selector.startswith('.'):
                    script += f"    element = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, '{selector[1:]}')))\n"
                else:
                    script += f"    element = wait.until(EC.element_to_be_clickable((By.XPATH, '{xpath}')))\n"
                script += f"    element.click()\n"
                script += f"    time.sleep(1)\n\n"
                
            elif event.get('type') == 'browser_input':
                selector = event.get('selector', '')
                value = event.get('value', '')
                script += f"    # Fill input field\n"
                if selector.startswith('#'):
                    script += f"    element = driver.find_element(By.ID, '{selector[1:]}')\n"
                else:
                    script += f"    element = driver.find_element(By.CSS_SELECTOR, '{selector}')\n"
                script += f"    element.clear()\n"
                script += f"    element.send_keys('{value}')\n\n"
                
        script += '''    
    # Keep browser open for review
    input("Press Enter to close browser...")
    driver.quit()

if __name__ == "__main__":
    run()
'''
        return script
        
    def export_python_desktop(self, events):
        """Generate Python script for desktop automation"""
        script = '''"""
Generated Python Desktop Automation Script
Captured by Process Capture Studio V2
"""

import pyautogui
import time
import subprocess
import platform

# Safety settings
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

def run():
'''
        
        for event in events:
            if event.get('type') == 'mouse' and 'browser_context' not in event:
                # Desktop click
                x, y = event.get('x', 0), event.get('y', 0)
                window = event.get('window', '')
                script += f"    # Click at ({x}, {y}) in {window}\n"
                script += f"    pyautogui.click({x}, {y})\n"
                script += f"    time.sleep(0.5)\n\n"
                
            elif event.get('type') == 'keyboard':
                combo = event.get('combo', '')
                
                if combo in ['Cmd+C', 'Ctrl+C']:
                    script += f"    # Copy\n"
                    script += f"    pyautogui.hotkey('{'cmd' if 'Cmd' in combo else 'ctrl'}', 'c')\n"
                    if 'office_context' in event:
                        office = event['office_context']
                        script += f"    # From {office.get('application', '')}: {office.get('cell', '')} = {office.get('value', '')[:50]}\n"
                    script += f"    time.sleep(0.5)\n\n"
                    
                elif combo in ['Cmd+V', 'Ctrl+V']:
                    script += f"    # Paste\n"
                    script += f"    pyautogui.hotkey('{'cmd' if 'Cmd' in combo else 'ctrl'}', 'v')\n"
                    script += f"    time.sleep(0.5)\n\n"
                    
                elif combo in ['Cmd+Tab', 'Alt+Tab']:
                    script += f"    # Switch application\n"
                    script += f"    pyautogui.hotkey('{'cmd' if 'Cmd' in combo else 'alt'}', 'tab')\n"
                    script += f"    time.sleep(1)\n\n"
                    
                elif len(combo) == 1:
                    # Single key
                    script += f"    # Type '{combo}'\n"
                    script += f"    pyautogui.write('{combo}')\n\n"
                    
        script += '''
if __name__ == "__main__":
    print("Starting automation in 3 seconds...")
    time.sleep(3)
    run()
    print("Automation complete!")
'''
        return script
        
    def export_combined(self, events):
        """Generate combined automation handling both web and desktop"""
        script = '''"""
Combined Web & Desktop Automation Script
Captured by Process Capture Studio V2
Handles browser automation with Playwright and desktop with pyautogui
"""

from playwright.sync_api import sync_playwright
import pyautogui
import time

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

def run():
    # Start browser for web automation
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    
    current_url = None
    
'''
        
        for event in events:
            # Add voice annotations as comments
            if event.get('type') == 'voice_annotation':
                text = event.get('text', '')
                duration = event.get('duration', 0)
                script += f"    # 🎤 Voice annotation ({duration:.1f}s): \"{text}\"\n\n"
                continue
                
            if event.get('type') == 'mouse':
                if 'browser_context' in event:
                    # Browser click
                    ctx = event['browser_context']
                    if ctx.get('url') and ctx['url'] != current_url:
                        current_url = ctx['url']
                        script += f"    # Navigate to {current_url}\n"
                        script += f"    page.goto('{current_url}')\n"
                        script += f"    page.wait_for_load_state('networkidle')\n\n"
                    
                    selector = ctx.get('selector', '')
                    text = ctx.get('text', '')[:30]
                    script += f"    # Click on '{text}' in browser\n"
                    script += f"    page.click('{selector}')\n"
                    script += f"    time.sleep(1)\n\n"
                else:
                    # Desktop click
                    x, y = event.get('x', 0), event.get('y', 0)
                    script += f"    # Desktop click at ({x}, {y})\n"
                    script += f"    pyautogui.click({x}, {y})\n"
                    script += f"    time.sleep(0.5)\n\n"
                    
            elif event.get('type') == 'keyboard':
                combo = event.get('combo', '')
                if 'office_context' in event:
                    office = event['office_context']
                    script += f"    # {office.get('application', '')} operation\n"
                    
                script += f"    # Keyboard: {combo}\n"
                if '+' in combo:
                    keys = combo.lower().replace('cmd', 'cmd').split('+')
                    script += f"    pyautogui.hotkey({', '.join(repr(k) for k in keys)})\n"
                else:
                    script += f"    pyautogui.write('{combo}')\n"
                script += f"    time.sleep(0.5)\n\n"
                
        script += '''    
    # Cleanup
    input("Press Enter to close browser...")
    browser.close()
    playwright.stop()
    print("Automation complete!")

if __name__ == "__main__":
    print("Starting combined automation in 3 seconds...")
    time.sleep(3)
    run()
'''
        return script