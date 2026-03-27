"""
Google Sheets Helper Utilities
Handles all Google Sheets API interactions for Taters bookkeeping automation
"""

import os
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.api_core.exceptions import GoogleAPICallError
import gspread
from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Google Sheets & Drive API scopes
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

class GoogleSheetsHelper:
    """Helper class for Google Sheets operations"""
    
    def __init__(self, spreadsheet_id=None, credentials_file='credentials.json', token_file='token.json'):
        """
        Initialize Google Sheets client
        
        Args:
            spreadsheet_id: Google Sheets spreadsheet ID (optional, can be set later)
            credentials_file: Path to OAuth 2.0 credentials JSON
            token_file: Path to store user token for future use
        """
        self.spreadsheet_id = spreadsheet_id
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.spreadsheet = None
        self.client = self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        creds = None
        
        # Load existing token if available
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, request new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save token for future use
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)
        
        try:
            client = gspread.authorize(creds)
            logger.info("Successfully authenticated with Google Sheets")
            return client
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            raise
    
    def open_spreadsheet(self, spreadsheet_id):
        """Open a spreadsheet by ID"""
        try:
            sheet = self.client.open_by_key(spreadsheet_id)
            logger.info(f"Opened spreadsheet: {sheet.title}")
            return sheet
        except SpreadsheetNotFound:
            logger.error(f"Spreadsheet {spreadsheet_id} not found")
            raise
        except Exception as e:
            logger.error(f"Error opening spreadsheet: {e}")
            raise
    
    def get_worksheet(self, spreadsheet, worksheet_name):
        """Get a specific worksheet by name"""
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
            logger.info(f"Found worksheet: {worksheet_name}")
            return worksheet
        except WorksheetNotFound:
            logger.error(f"Worksheet '{worksheet_name}' not found")
            raise
        except Exception as e:
            logger.error(f"Error getting worksheet: {e}")
            raise
    
    def create_worksheet(self, spreadsheet, worksheet_name, rows=1000, cols=26):
        """Create a new worksheet if it doesn't exist"""
        try:
            worksheet = self.get_worksheet(spreadsheet, worksheet_name)
            logger.info(f"Worksheet '{worksheet_name}' already exists")
            return worksheet
        except WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(
                title=worksheet_name, 
                rows=rows, 
                cols=cols
            )
            logger.info(f"Created new worksheet: {worksheet_name}")
            return worksheet
    
    def get_next_invoice_number(self, spreadsheet_id, format_template="INV-2026-{:03d}"):
        """
        Get the next invoice number from the tracking sheet
        
        Args:
            spreadsheet_id: Google Sheets spreadsheet ID
            format_template: Format for invoice number (e.g., "INV-2026-{:03d}")
            
        Returns:
            Next invoice number as string
        """
        try:
            spreadsheet = self.open_spreadsheet(spreadsheet_id)
            worksheet = self.get_worksheet(spreadsheet, "Invoice Tracking")
            
            # Get current counter from cell A2 (assuming header in A1)
            current_counter = worksheet.cell(2, 1).value
            if current_counter is None or current_counter == "":
                next_counter = 1
            else:
                next_counter = int(current_counter) + 1
            
            # Update counter
            worksheet.update_cell(2, 1, next_counter)
            
            next_invoice_number = format_template.format(next_counter)
            logger.info(f"Next invoice number: {next_invoice_number}")
            return next_invoice_number
        
        except Exception as e:
            logger.error(f"Error getting next invoice number: {e}")
            raise
    
    def append_row(self, worksheet, row_data):
        """Append a row to a worksheet"""
        try:
            worksheet.append_row(row_data)
            logger.info(f"Appended row: {row_data}")
        except Exception as e:
            logger.error(f"Error appending row: {e}")
            raise
    
    def get_all_records(self, worksheet):
        """Get all records from worksheet (with headers in first row)"""
        try:
            records = worksheet.get_all_records()
            logger.info(f"Retrieved {len(records)} records from worksheet")
            return records
        except Exception as e:
            logger.error(f"Error getting records: {e}")
            raise
    
    def update_cell(self, worksheet, row, col, value):
        """Update a single cell"""
        try:
            worksheet.update_cell(row, col, value)
            logger.info(f"Updated cell ({row}, {col}) with value: {value}")
        except Exception as e:
            logger.error(f"Error updating cell: {e}")
            raise
    
    def update_range(self, worksheet, range_str, values):
        """Update a range of cells"""
        try:
            worksheet.update(range_str, values)
            logger.info(f"Updated range {range_str}")
        except Exception as e:
            logger.error(f"Error updating range: {e}")
            raise
    
    def _ensure_spreadsheet(self):
        """Ensure spreadsheet is opened"""
        if self.spreadsheet is None:
            if not self.spreadsheet_id:
                raise ValueError("Spreadsheet ID not set. Call set_spreadsheet_id() first or pass it to __init__")
            self.spreadsheet = self.open_spreadsheet(self.spreadsheet_id)
    
    def set_spreadsheet_id(self, spreadsheet_id):
        """Set the spreadsheet ID for this helper"""
        self.spreadsheet_id = spreadsheet_id
        self.spreadsheet = None  # Reset so it reopens with new ID
    
    def append_row(self, worksheet_name, row_data):
        """Convenience method: append a row by worksheet name"""
        self._ensure_spreadsheet()
        worksheet = self.get_worksheet(self.spreadsheet, worksheet_name)
        try:
            worksheet.append_row(row_data)
            logger.info(f"Appended row to {worksheet_name}: {row_data}")
        except Exception as e:
            logger.error(f"Error appending row: {e}")
            raise
    
    def get_all_records(self, worksheet_name):
        """Convenience method: get all records by worksheet name"""
        self._ensure_spreadsheet()
        worksheet = self.get_worksheet(self.spreadsheet, worksheet_name)
        try:
            records = worksheet.get_all_records()
            logger.info(f"Retrieved {len(records)} records from {worksheet_name}")
            return records
        except Exception as e:
            logger.error(f"Error getting records: {e}")
            raise
    
    def update_cell(self, worksheet_name, cell_ref, value):
        """Convenience method: update a cell by worksheet name and cell reference (e.g., 'A1' or row/col)"""
        self._ensure_spreadsheet()
        worksheet = self.get_worksheet(self.spreadsheet, worksheet_name)
        try:
            # Handle both 'A1' format and 'I2' format
            if isinstance(cell_ref, str):
                # Parse cell reference like 'A1'
                col_letter = ''.join([c for c in cell_ref if c.isalpha()])
                row_num = ''.join([c for c in cell_ref if c.isdigit()])
                col_num = sum((ord(c) - ord('A') + 1) * 26**i for i, c in enumerate(reversed(col_letter)))
                worksheet.update_cell(int(row_num), col_num, value)
            else:
                # Assume it's already in numeric format (row, col)
                worksheet.update_cell(cell_ref, col, value)
            logger.info(f"Updated {worksheet_name}!{cell_ref} with value: {value}")
        except Exception as e:
            logger.error(f"Error updating cell: {e}")
            raise

if __name__ == "__main__":
    # Test authentication
    try:
        helper = GoogleSheetsHelper()
        print("✓ Google Sheets authentication successful")
    except Exception as e:
        print(f"✗ Authentication failed: {e}")

