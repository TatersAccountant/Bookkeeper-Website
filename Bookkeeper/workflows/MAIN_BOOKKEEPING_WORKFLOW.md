# TATERS ACCOUNTS PAYABLE WORKFLOW

## Overview
This workflow automates the complete Accounts Payable process for Taters Enterprises, Inc., handling 500+ invoices daily across Finance, Procurement, and Warehouse departments with real-time multi-user access.

## Organizational Structure
- **Head Office**: Taters Enterprises, Inc. (central AP/AR management)
- **Stores**: 100 store locations
- **Departments**: Finance, Procurement, Warehouse (simultaneous access)
- **Payment Flow**: HO pays suppliers → HO bills stores with markup → Stores pay HO

## Process Flow

### Phase 1: Invoice Intake & Sorting
**Input**: Hard copy invoices from suppliers
**Responsible**: Finance Department (Type 1), Procurement (Type 2), Warehouse (HO)

**Invoice Types:**
- **Store Invoice Type 1**: Direct to stores → Handed to Finance AP Section
- **Store Invoice Type 2**: Direct to stores → Handed to Procurement Department
- **Head Office Invoice**: Direct to warehouse → Handed to Warehouse Department

### Phase 2: Documentation & Verification (GRPO)
**Purpose**: Create Goods Receipt Purchase Order before data entry
**Responsible**:
- Procurement Department: Creates GRPO for Type 2 invoices
- Warehouse Department: Creates GRPO for HO invoices
- Finance Department: No GRPO required for Type 1 invoices

### Phase 3: Intercompany Billing & Mark-up
**Process**: HO bills stores for delivered items with added margins
**Mark-up Rates**:
- **Type 1 Invoices**: Cost + 2% or 3% (location-based)
- **Type 2 Invoices**: Cost + 12% (fixed)

### Phase 4: Store Payment Processing
**Process**: Stores record invoice details and disburse funds to HO
**Required Fields**:
- Vendor Registered Name, TIN, Address
- Description of Goods/Services, Quantity, Unit Price
- Gross Amount, Net of VAT, Input VAT (12%)
- EWT Amount (variable rates), Net Amount Payable
- Invoice Date, Voucher Date, Document Series Number

## System Architecture

### Multi-User Access
- All departments access simultaneously via Google Sheets
- Real-time collaboration with conflict resolution
- Department-specific views and permissions

### Data Flow
```
Supplier Invoice → Intake & Sorting → GRPO Creation → Intercompany Billing → Store Payment → HO Reconciliation
```

### Automation Points
1. **Invoice Data Entry**: Automated extraction from scanned invoices
2. **GRPO Generation**: Auto-create GRPO for eligible invoices
3. **Markup Calculation**: Apply correct markup based on invoice type and store location
4. **EWT Calculation**: Apply supplier-specific EWT rates
5. **Store Notifications**: Auto-notify stores of pending payments
6. **Payment Reconciliation**: Match store payments to HO billings

## Daily Processing Volume
- **500+ invoices** processed daily
- **Multi-department coordination** required
- **Real-time updates** across all stakeholders

## Key Success Metrics
- Invoice processing time < 2 hours from receipt
- 100% accuracy in markup calculations
- Zero reconciliation errors
- Real-time visibility across departments

### 4. **Quarterly Tax Report**
Generate quarterly BIR compliance report (BIR Form 1601Q, 2550Q).
- **Input**: Monthly summaries for the quarter
- **Process**:
  - Aggregate 3 months of data
  - Calculate quarterly VAT (Input VAT - Output VAT)
  - Prepare 2550Q data (Quarterly Income Tax Return)
  - Prepare 1601Q data (Quarterly VAT Return)
- **Output**: Quarterly tax summary, BIR form data export
- **Tool**: `tools/generate_quarterly_report.py`

### 5. **Year-End Tax Summary**
Generate annual tax report for BIR Form 1702 (Annual Income Tax Return).
- **Input**: All monthly summaries for the year
- **Process**:
  - Aggregate annual revenue
  - Sum annual deductions by category
  - Calculate annual taxable income
  - Prepare 1702 data (Annual Income Tax Return)
  - Prepare 0619E data (Annual Information Return of Income Payment)
- **Output**: Annual tax summary, BIR form data export
- **Tool**: `tools/generate_annual_summary.py`

## Data Flow

```
Invoice Creation
    ↓
Generate PDF (VAT calculated)
    ↓
Upload to Google Drive
    ↓
Log to Google Sheets master
    ┌─────────────────────┐
    ↓                     ↓
Expense Tracking    Invoice Tracking
    ↓                     ↓
    └────→ Monthly Summary
           ↓
           ├→ Monthly Report
           ├→ Quarterly Report (every 3 months)
           └→ Annual Report (year-end)
```

## Google Drive Structure
```
Taters/
├── invoices/          (Generated PDFs)
│   ├── 2026-Q1/
│   ├── 2026-Q2/
│   ├── 2026-Q3/
│   └── 2026-Q4/
├── expenses/          (Expense receipts/logs)
│   ├── 2026-Q1/
│   ├── 2026-Q2/
│   ├── 2026-Q3/
│   └── 2026-Q4/
└── tax-reports/       (BIR compliance documents)
    ├── 2026-monthly-summaries/
    ├── 2026-quarterly-reports/
    └── 2026-annual-report/
```

## Google Sheets Structure

### Master Sheet: "Invoices"
- Columns: Date, Invoice #, Client Name, Amount (Subtotal), VAT (12%), Total, Status (Paid/Pending)

### Master Sheet: "Expenses"
- Columns: Date, Category, Description, Amount, Receipt Link, Tax Deductible (Y/N)

### Master Sheet: "Monthly Tax Summary"
- Columns: Month, Total Revenue, Total Expenses, Taxable Income, VAT Liability, Notes

### Master Sheet: "Quarterly Reports"
- Columns: Quarter, Total Revenue, Total Input VAT, Total Output VAT, VAT Due, Taxable Income

## Compliance Notes (Philippines)

### VAT Requirements
- **VAT Rate**: 12% on taxable sales
- **Input VAT**: VAT on deductible business expenses (claimable)
- **Output VAT**: VAT on sales to customers
- **VAT Filing**: BIR Form 1601Q (Quarterly), 2550Q (if required)

### Required Records
- **2550M/2550Q**: Quarterly/Monthly Sales Register
- **0619E**: Annual Information Return of Income Payment (reportable to BIR)
- **1702**, **1702RT**: Annual/Return-to-Work Tax Returns
- **Invoices**: Must include business TIN, sequential numbering

### Expense Deductions (Tax Deductible)
- Rent/lease
- Utilities
- Office supplies
- Meals & entertainment (50% deductibility)
- Equipment depreciation
- Professional services
- Insurance
- Transportation

## Edge Cases & Notes

1. **Invoice Numbering**: Auto-increment stored in Google Sheets
2. **Duplicate Invoices**: Check existing invoice numbers to prevent overwriting
3. **VAT Threshold**: Ensure you meet VAT registration thresholds
4. **Quarterly Filings**: Quarterly reports must be filed with BIR
5. **Late Filings**: Include penalties/surcharges if applicable
6. **Currency**: All amounts in PHP (Philippine Peso)

## Next Steps

1. Set up Google Sheets with master tabs (Invoices, Expenses, Monthly Summary, Quarterly Reports)
2. Share Google Drive folders for invoices, expenses, tax-reports
3. Populate client CSV file
4. Run tool setup (install Python dependencies, set up Google API credentials)
5. Test invoice generation with sample data
