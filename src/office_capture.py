#!/usr/bin/env python3
"""
Office Capture - Simple Excel and Word context capture
Only gets data when needed (on copy/paste), no complex monitoring
"""

import platform
import subprocess
import json


class OfficeCapture:
    def __init__(self):
        self.system = platform.system()
        
    def get_context(self):
        """Get current context from Office apps if active"""
        try:
            if self.system == "Darwin":  # macOS
                return self._get_context_mac()
            elif self.system == "Windows":
                return self._get_context_windows()
        except Exception as e:
            print(f"Office context error: {e}")
            return None
            
    def _get_context_mac(self):
        """Get Office context on macOS using AppleScript"""
        # Check which app is active
        active_app_script = '''
        tell application "System Events"
            name of first application process whose frontmost is true
        end tell
        '''
        
        result = subprocess.run(['osascript', '-e', active_app_script], 
                              capture_output=True, text=True, timeout=1)
        active_app = result.stdout.strip()
        
        if "Excel" in active_app:
            return self._get_excel_context_mac()
        elif "Word" in active_app:
            return self._get_word_context_mac()
        return None
        
    def _get_excel_context_mac(self):
        """Get Excel context on macOS"""
        script = '''
        tell application "Microsoft Excel"
            try
                -- Get active cell info
                set activeCell to active cell
                set cellAddress to get address of activeCell
                set cellValue to value of activeCell
                set cellFormula to formula of activeCell
                
                -- Get selection range (might be multiple cells)
                set selectedRange to get address of selection
                
                -- Get sheet and workbook info
                set sheetName to name of active sheet
                set workbookName to name of active workbook
                
                -- Get full path to workbook
                set workbookPath to full name of active workbook
                
                -- Also try to get selection values if it's a range
                set selectionValue to ""
                try
                    set selectionValue to value of selection
                end try
                
                return cellAddress & "|" & cellValue & "|" & cellFormula & "|" & sheetName & "|" & workbookName & "|" & workbookPath & "|" & selectedRange & "|" & selectionValue
            on error
                return ""
            end try
        end tell
        '''
        
        try:
            result = subprocess.run(['osascript', '-e', script], 
                                  capture_output=True, text=True, timeout=0.5)
            if result.stdout.strip():
                parts = result.stdout.strip().split('|')
                return {
                    "application": "Excel",
                    "cell": parts[0] if len(parts) > 0 else "",
                    "value": parts[1] if len(parts) > 1 else "",
                    "formula": parts[2] if len(parts) > 2 else "",
                    "sheet": parts[3] if len(parts) > 3 else "",
                    "workbook": parts[4] if len(parts) > 4 else "",
                    "workbook_path": parts[5] if len(parts) > 5 else "",
                    "selection_range": parts[6] if len(parts) > 6 else "",
                    "selection_values": parts[7] if len(parts) > 7 else ""
                }
        except subprocess.TimeoutExpired:
            print("Excel context timeout")
        except Exception as e:
            print(f"Excel error: {e}")
        return None
        
    def _get_word_context_mac(self):
        """Get Word context on macOS"""
        script = '''
        tell application "Microsoft Word"
            try
                set selectedText to content of text object of selection
                set docName to name of active document
                set docPath to path of active document
                
                -- Try to get paragraph context
                set paragraphText to ""
                try
                    set paragraphText to content of paragraph 1 of selection
                end try
                
                return selectedText & "|" & docName & "|" & docPath & "|" & paragraphText
            on error
                return ""
            end try
        end tell
        '''
        
        try:
            result = subprocess.run(['osascript', '-e', script], 
                                  capture_output=True, text=True, timeout=0.5)
            if result.stdout.strip():
                parts = result.stdout.strip().split('|')
                return {
                    "application": "Word",
                    "selection": parts[0] if len(parts) > 0 else "",
                    "document": parts[1] if len(parts) > 1 else "",
                    "path": parts[2] if len(parts) > 2 else "",
                    "paragraph": parts[3] if len(parts) > 3 else ""
                }
        except subprocess.TimeoutExpired:
            print("Word context timeout")
        except Exception as e:
            print(f"Word error: {e}")
        return None
        
    def _get_context_windows(self):
        """Get Office context on Windows using COM"""
        try:
            import win32com.client
            import pythoncom
            
            # Initialize COM
            pythoncom.CoInitialize()
            
            # Try Excel first
            try:
                excel = win32com.client.GetActiveObject("Excel.Application")
                if excel and excel.ActiveCell:
                    # Get selection range
                    selection_range = excel.Selection.Address if excel.Selection else excel.ActiveCell.Address
                    
                    # Get selection values (for ranges)
                    selection_values = ""
                    try:
                        if excel.Selection and excel.Selection.Count > 1:
                            selection_values = str(excel.Selection.Value)
                    except:
                        pass
                    
                    return {
                        "application": "Excel",
                        "cell": excel.ActiveCell.Address,
                        "value": str(excel.ActiveCell.Value),
                        "formula": str(excel.ActiveCell.Formula),
                        "sheet": excel.ActiveSheet.Name,
                        "workbook": excel.ActiveWorkbook.Name,
                        "workbook_path": excel.ActiveWorkbook.FullName,
                        "selection_range": selection_range,
                        "selection_values": selection_values
                    }
            except:
                pass
                
            # Try Word
            try:
                word = win32com.client.GetActiveObject("Word.Application")
                if word and word.Selection:
                    return {
                        "application": "Word",
                        "selection": word.Selection.Text,
                        "document": word.ActiveDocument.Name if word.ActiveDocument else "",
                        "path": word.ActiveDocument.FullName if word.ActiveDocument else ""
                    }
            except:
                pass
                
        except ImportError:
            print("pywin32 not installed - Office capture not available on Windows")
        except Exception as e:
            print(f"Windows Office error: {e}")
        finally:
            try:
                pythoncom.CoUninitialize()
            except:
                pass
                
        return None


# Simple test
if __name__ == "__main__":
    capture = OfficeCapture()
    context = capture.get_context()
    if context:
        print("Office context:", json.dumps(context, indent=2))
    else:
        print("No Office application active or error getting context")