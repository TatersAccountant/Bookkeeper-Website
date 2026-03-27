# Taters Bookkeeping Automation - Setup Guide

## Overview
This project automates bookkeeping for your one-person business, Taters (Philippines), including invoice generation, expense tracking, and tax compliance for BIR filing.

## Quick Start

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Google API Credentials

#### Get OAuth 2.0 Credentials
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable:
   - Google Sheets API
   - Google Drive API
4. Create OAuth 2.0 credentials (Desktop application)
5. Download the credentials JSON file
6. Save as `credentials.json` in the root of this project

#### Set Up Environment Variables
Create a `.env` file in the project root:
```
GOOGLE_SHEETS_ID=your_spreadsheet_id_here
GOOGLE_DRIVE_TATERS_FOLDER_ID=your_drive_folder_id_here
TATERS_TIN=your_tax_identification_number
```

**How to find IDs:**
- **Spreadsheet ID**: Open your Google Sheet → URL looks like: `docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/...`
- **Folder ID**: Open Google Drive folder → URL looks like: `drive.google.com/drive/folders/{FOLDER_ID}`

### 3. Set Up Google Sheets Structure

Create a Google Sheet with these sheets (tabs):

**Sheet: "Invoice Tracking"**
| Invoice Counter |
|-----------------|
| 1 |

**Sheet: "Invoices"**
| Date | Invoice # | Client Name | Amount (Subtotal) | VAT (12%) | Total | PDF Link | Status |
|------|-----------|-------------|-------------------|-----------|-------|----------|--------|

**Sheet: "Expenses"**
| Date | Category | Description | Vendor | Amount | Deductible Amount | Receipt Link | Tax Deductible |
|------|----------|-------------|--------|--------|-------------------|--------------|---|

**Sheet: "Monthly Summary"**
| Month | Year | Revenue | Expenses | Taxable Income | VAT Due | Status | Notes |
|-------|------|---------|----------|---|---|--------|-------|

**Sheet: "Quarterly Reports"**
| Quarter | Year | Total Sales | Output VAT | Input VAT | VAT Due | Taxable Income | Status | Filing Date |
|---------|------|-------------|-----------|-----------|---------|---|--------|---|

**Sheet: "Annual Summary"**
| Year | Gross Receipts | Deductible Expenses | Taxable Income | Income Tax | VAT Due | Status |
|------|---|---|---|---|---|--------|

### 4. Set Up Google Drive Folder Structure

Create this folder structure in Google Drive:

```
Taters/
├── invoices/
│   ├── 2026-Q1/
│   ├── 2026-Q2/
│   ├── 2026-Q3/
│   └── 2026-Q4/
├── expenses/
│   ├── 2026-Q1/
│   ├── 2026-Q2/
│   ├── 2026-Q3/
│   └── 2026-Q4/
└── tax-reports/
    ├── 2026-monthly-summaries/
    ├── 2026-quarterly-reports/
    └── 2026-annual-report/
```

### 5. Configure Business Details

Update in `.env` file:
```
TATERS_TIN=your_12_digit_tax_id
TATERS_BUSINESS_NAME=Taters
TATERS_ADDRESS=Your registered address in Philippines
```

## Usage

### Generate Invoice (On-Demand)

```python
from tools.generate_invoice import InvoiceGenerator

generator = InvoiceGenerator(SPREADSHEET_ID, DRIVE_FOLDER_ID)

invoice_data = {
    'client_name': 'Client Name',
    'client_address': '123 Main St, Manila',
    'invoice_date': '2026-03-15',
    'due_date': '2026-04-15',
    'line_items': [
        {
            'description': 'Service/Product Name',
            'quantity': 1,
            'unit_price': 10000.00
        },
        {
            'description': 'Another Item',
            'quantity': 2,
            'unit_price': 5000.00
        }
    ],
    'notes': 'Thank you for your business!'
}

# Generate PDF
pdf_path, invoice_number, total = generator.generate_invoice(invoice_data)

# Upload to Google Drive
shareable_link = generator.upload_invoice(pdf_path, invoice_number, client_name)

# Log to Google Sheets
generator.log_invoice_to_sheets(invoice_number, invoice_data, shareable_link, calculations)
```

### Log Expense

```python
from tools.log_expense import ExpenseLogger

logger_tool = ExpenseLogger(SPREADSHEET_ID, DRIVE_FOLDER_ID)

expense_data = {
    'date': '2026-03-15',
    'amount': 5000.00,
    'description': 'Office supplies purchase',
    'vendor': 'Office Depot'
    # Category will be auto-detected or you can specify it
}

# Log expense (auto-categorizes)
success, category, deductible, link = logger_tool.log_expense(expense_data)
```

### Generate Monthly Summary

```python
from tools.generate_monthly_summary import MonthlySummaryGenerator

generator = MonthlySummaryGenerator(SPREADSHEET_ID, DRIVE_FOLDER_ID)

# Generate for March 2026
pdf_path, summary = generator.generate_monthly_summary(2026, 3)

print(f"Revenue: ₱{summary['total_revenue']:,.2f}")
print(f"Taxable Income: ₱{summary['taxable_income']:,.2f}")
```

### Generate Quarterly Report

```python
from tools.generate_quarterly_report import QuarterlyReportGenerator

generator = QuarterlyReportGenerator(SPREADSHEET_ID, DRIVE_FOLDER_ID)

# Generate for Q1 2026
csv_path, totals = generator.generate_quarterly_report(2026, 1)

print(f"VAT Due: ₱{totals['vat_due']:,.2f}")
print(f"Taxable Income: ₱{totals['taxable_income']:,.2f}")
```

### Generate Annual Tax Summary

```python
from tools.generate_annual_summary import AnnualSummaryGenerator

generator = AnnualSummaryGenerator(SPREADSHEET_ID, DRIVE_FOLDER_ID)

# Generate for 2025
csv_path, tax_data = generator.generate_annual_summary(2025)

print(f"Gross Receipts: ₱{tax_data['gross_receipts']:,.2f}")
print(f"Income Tax Liability: ₱{tax_data['income_tax_liability']:,.2f}")
```

## Workflow Summary

### Monthly Workflow
1. Issue invoices to clients (use `generate_invoice.py`)
2. Log all business expenses (use `log_expense.py`)
3. By 5-15 of next month: Generate monthly summary (use `generate_monthly_summary.py`)

### Quarterly Workflow
1. By 20 days after quarter ends: Generate quarterly report (use `generate_quarterly_report.py`)
2. Review and file BIR Form 1601Q and 2550Q
3. File BIR Form 0619 (VAT payment form) with payment

### Annual Workflow
1. By December 15: Generate annual summary (use `generate_annual_summary.py`)
2. Review tax liability and plan payments
3. By January 15 (corporate) or April 15 (individual): File BIR Forms
   - Form 1702: Annual Income Tax Return
   - Form 0619E: Annual Information Return of Income Payments
   - Form 1702RT: Return to Work Business Tax Declaration

## Philippines Tax Compliance Checklist

- [ ] Business registered with BIR (obtain TIN)
- [ ] VAT registration completed (if sales exceed ₱3M annually)
- [ ] Quarterly VAT returns (1601Q) filed and paid
- [ ] Quarterly sales register (2550Q) filed
- [ ] Monthly expenses tracked with receipts retained
- [ ] Annual income tax return (1702) prepared and filed
- [ ] All invoices numbered sequentially
- [ ] All business expenses documented
- [ ] Tax clearance applied for (if needed)

## Important Notes

1. **Invoice Numbering**: Must be sequential and cannot be reused
2. **Receipt Retention**: Keep all original receipts for 3+ years (BIR audit requirement)
3. **VAT Rate**: 12% on all taxable sales (unless specifically exempt)
4. **Quarterly Filing**: Due within 20 days of quarter end - penalties apply for late filing
5. **Deductible Expenses**: Must have supporting receipts/invoices
6. **Meals & Entertainment**: Only 50% is deductible per BIR rules
7. **Currency**: All amounts in Philippine Pesos (₱)

## Troubleshooting

### Google API Authentication Issues
- Ensure `credentials.json` is in the project root
- Check that Google Sheets and Google Drive APIs are enabled in Google Cloud Console
- Delete `token.json` and re-authenticate if token expires

### Missing Invoice/Expense Data
- Verify data is in correct format (dates as YYYY-MM-DD)
- Check Google Sheets column names match expectations
- Ensure all required fields are filled

### PDF Generation Issues
- Verify ReportLab package is installed: `pip install reportlab`
- Check that output directory exists and is writable

## Support & Troubleshooting

For issues, check:
1. **Workflows**: Read detailed procedures in `workflows/` folder
2. **Logs**: Check tool output for error messages
3. **Python Dependencies**: Run `pip install -r requirements.txt`
4. **Google API**: Verify credentials and permissions

## Next Steps

1. Complete setup above
2. Test invoice generation with sample data
3. Test expense logging
4. Monitor first monthly summary
5. Coordinate quarterly BIR filings
6. Prepare annual tax report by year-end
