from dotenv import load_dotenv
import os
from tools.google_sheets_helper import GoogleSheetsHelper

load_dotenv()
s = os.getenv('GOOGLE_SHEETS_ID')
h = GoogleSheetsHelper(spreadsheet_id=s)
sh = h.open_spreadsheet(s)
ws = h.get_worksheet(sh, 'Invoice_Intake')
records = ws.get_all_records()

print('Sample ship_to values:')
for i, record in enumerate(records[:5], 1):
    ship_to = record.get('ship_to', '')
    print(f'{i}. {ship_to}')

# Parse the coding convention
print('\nParsed components:')
for i, record in enumerate(records[:5], 1):
    ship_to = record.get('ship_to', '')
    if ship_to:
        parts = ship_to.split('-')
        if len(parts) >= 3:
            legal_entity = parts[0]
            location = parts[1]
            format_code = parts[2]
            print(f'{i}. Legal Entity: {legal_entity}, Location: {location}, Format: {format_code}')
        else:
            print(f'{i}. Could not parse: {ship_to}')