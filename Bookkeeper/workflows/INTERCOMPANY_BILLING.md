# INTERCOMPANY BILLING WORKFLOW

## Overview
Head Office billing process where stores are charged for delivered items with appropriate markups added to supplier costs.

## Billing Principles

### Mark-up Structure
**Type 1 Invoices (Finance Direct)**:
- Base Cost: Supplier invoice amount
- Mark-up: 2% or 3% (store location dependent)
- Billing Amount: Cost + Mark-up

**Type 2 Invoices (Procurement GRPO)**:
- Base Cost: Supplier invoice amount
- Mark-up: 12% (fixed rate)
- Billing Amount: Cost + 12%

**Head Office Invoices**:
- No mark-up applied
- Direct HO expense recording

## Billing Process

### 1. Cost Base Determination
**For Type 1**: Direct from supplier invoice
**For Type 2**: From approved GRPO (with verification)
**For HO**: Direct supplier invoice (warehouse verified)

### 2. Mark-up Application
**Location-Based Mark-up (Type 1)**:
- **2%**: Standard store locations
- **3%**: Premium/high-traffic locations
- **Configuration**: Store-specific markup rates in system

**Fixed Mark-up (Type 2)**:
- **12%**: Applied to all Type 2 invoices
- **No Variations**: Consistent across all stores

### 3. Billing Calculation
**Formula**:
```
Billing_Amount = Supplier_Cost + (Supplier_Cost × Markup_Rate)
```

**Example Type 1 (2% markup)**:
- Supplier Cost: ₱10,000
- Mark-up: ₱200 (2% of 10,000)
- Store Billing: ₱10,200

**Example Type 2 (12% markup)**:
- Supplier Cost: ₱10,000
- Mark-up: ₱1,200 (12% of 10,000)
- Store Billing: ₱11,200

## System Integration

### Google Sheets Structure
**Tab**: "Intercompany_Billing"
**Fields**:
- Billing_Number (auto: BILL-2026-001)
- Invoice_Number
- Invoice_Type
- Store_Number
- Supplier_Name
- Supplier_Cost
- Markup_Rate
- Markup_Amount
- Billing_Amount
- Billing_Date
- Due_Date (30 days)
- Status (Pending, Billed, Paid)

### Automation Features
- **Billing Numbering**: Sequential auto-increment
- **Markup Calculation**: Auto-apply based on invoice type and store location
- **Store Assignment**: Link to specific store locations
- **Due Date Calculation**: Auto-set payment terms

## Billing Notifications

### Store Notification Process
- **Trigger**: Billing record created
- **Method**: Email notification to store AP contact
- **Content**: Billing details, payment terms, supporting documents
- **Attachments**: Supplier invoice copy, GRPO (if applicable)

### Escalation Process
- **Overdue Notices**: Auto-generated at 7, 14, 21 days past due
- **Finance Follow-up**: Automatic assignment to collections team
- **Reporting**: Overdue amounts tracked by store and aging bucket

## Financial Controls

### Reconciliation Requirements
- **Supplier Payment**: HO pays supplier first
- **Store Billing**: Issued immediately after supplier payment
- **Payment Matching**: Store payments reconciled to billings
- **Margin Tracking**: Mark-up revenue tracked separately

### Audit Trail
- **Complete History**: All billing calculations with timestamps
- **Change Tracking**: Any adjustments logged with reasons
- **Approval Workflow**: Multi-level approval for billing adjustments

## Performance Metrics
- **Billing Accuracy**: 100% markup calculation accuracy
- **Processing Time**: < 4 hours from invoice receipt to store billing
- **Collection Rate**: > 98% within payment terms
- **Dispute Resolution**: < 24 hours average resolution time