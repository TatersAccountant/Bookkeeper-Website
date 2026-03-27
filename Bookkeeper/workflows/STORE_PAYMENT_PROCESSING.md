# STORE PAYMENT PROCESSING WORKFLOW

## Overview
Final phase where stores record detailed invoice information and process disbursement of funds to Head Office to pay off intercompany billings.

## Payment Process Flow

### 1. Billing Receipt & Review
**Input**: HO intercompany billing notification
**Store Actions**:
- Review billing details and markup calculations
- Verify against delivered goods
- Confirm pricing and terms
- Raise disputes if discrepancies found

### 2. Detailed Invoice Recording
**Required Fields** (Manual Entry by Store AP):
- **Vendor Details**: Registered Name, TIN, Address
- **Item Details**: Description of Goods/Services, Quantity, Unit Price
- **Amount Breakdown**:
  - Gross Amount (supplier cost)
  - Net of VAT (gross ÷ 1.12)
  - Input VAT (12% of net amount)
  - EWT Amount (variable rate based on supplier/transaction type)
  - Net Amount Payable (net of VAT - EWT)
- **Dates**: Invoice Date, Voucher Date
- **References**: Document Series Number, GRPO Number (if applicable)

### 3. Payment Processing
**Payment Methods**:
- **Bank Transfer**: Preferred for large amounts
- **Check**: For scheduled payments
- **Cash**: Only for small amounts/emergencies

**Payment Terms**:
- **Standard**: 30 days from billing date
- **Early Payment**: 2% discount available
- **Late Payment**: 1.5% monthly penalty

## EWT Calculation System

### EWT Rate Determination
**Factors**:
- **Supplier Type**: Individual vs Corporation vs Mixed Income
- **Transaction Type**: Goods vs Services vs Mixed
- **Contract Terms**: Specific EWT rates in supplier agreements

**Common EWT Rates**:
- **1%**: Individual suppliers (mixed income)
- **2%**: Corporate suppliers (services)
- **5%**: Professional services
- **15%**: Certain consulting services

### EWT Calculation Formula
```
EWT_Amount = (Net_of_VAT × EWT_Rate)
Net_Amount_Payable = Net_of_VAT - EWT_Amount
```

**Example Calculation**:
- Gross Amount: ₱11,200 (with 12% markup)
- Net of VAT: ₱10,000 (11,200 ÷ 1.12)
- Input VAT: ₱1,200 (10,000 × 0.12)
- EWT (2%): ₱200 (10,000 × 0.02)
- Net Payable: ₱9,800 (10,000 - 200)

## System Integration

### Google Sheets Structure
**Tab**: "Store_Payments"
**Fields**:
- Payment_Reference (auto: PAY-2026-001)
- Billing_Number
- Store_Number
- Vendor_Name
- Vendor_TIN
- Vendor_Address
- Item_Description
- Quantity
- Unit_Price
- Gross_Amount
- Net_of_VAT
- Input_VAT
- EWT_Rate
- EWT_Amount
- Net_Amount_Payable
- Invoice_Date
- Voucher_Date
- Document_Series_Number
- Payment_Method
- Payment_Date
- Payment_Status

### Automation Features
- **Payment Reference**: Sequential auto-increment
- **VAT Calculation**: Auto-calculate net of VAT and input VAT
- **EWT Application**: Supplier-specific rate lookup and calculation
- **Payment Tracking**: Real-time status updates
- **Reconciliation**: Auto-match payments to billings

## Multi-User Access Controls

### Department Permissions
- **Finance Department**: Full access to all records
- **Store AP Teams**: Access to their store's records only
- **Procurement**: Read-only access to Type 2 invoices
- **Warehouse**: Read-only access to HO invoices

### Simultaneous Access
- **Conflict Resolution**: Last-save-wins with audit trail
- **Real-time Updates**: Live data synchronization
- **Offline Capability**: Local caching for intermittent connections

## Quality Controls

### Data Validation
- **TIN Format**: 12-digit validation
- **Amount Calculations**: Cross-check VAT and EWT calculations
- **Date Logic**: Invoice date ≤ voucher date ≤ payment date
- **Duplicate Prevention**: Unique document series numbers

### Approval Workflows
- **Payment Approval**: Manager approval for amounts > ₱50,000
- **EWT Verification**: Finance review of EWT rate application
- **Dispute Resolution**: Formal process for billing disputes

## Reporting & Analytics

### Payment Performance
- **On-time Payment Rate**: % of payments within 30 days
- **Average Payment Time**: Days from billing to payment
- **Dispute Rate**: % of billings with disputes
- **EWT Accuracy**: % of correct EWT applications

### Cash Flow Tracking
- **Outstanding Payables**: Aging analysis by store
- **Payment Forecasting**: Predict cash requirements
- **HO Revenue Recognition**: Mark-up revenue tracking

## Integration Points
- **Intercompany Billing**: Source of billing amounts
- **HO Reconciliation**: Payment matching and clearing
- **Tax Reporting**: EWT amounts for BIR filings
- **Supplier Management**: EWT rate maintenance