# INVOICE INTAKE & SORTING WORKFLOW

## Overview
First phase of the Accounts Payable process where incoming supplier invoices are received, sorted by type, and routed to the appropriate department for processing.

## Invoice Types & Routing

### Store Invoice Type 1
**Characteristics**: Items delivered directly to stores
**Routing**: Handed-over directly to Accounts Payable Section of Finance Department
**GRPO Required**: No
**Mark-up**: 2% or 3% (location-based)

### Store Invoice Type 2
**Characteristics**: Items delivered directly to stores
**Routing**: Handed-over to Procurement Department
**GRPO Required**: Yes (created by Procurement)
**Mark-up**: 12% (fixed)

### Head Office Invoice
**Characteristics**: Items delivered directly to warehouse
**Routing**: Handed-over to Warehouse Department
**GRPO Required**: Yes (created by Warehouse)
**Mark-up**: N/A (HO direct expense)

## Process Steps

### 1. Invoice Receipt
**Input**: Hard copy invoices from suppliers
**Action**:
- Timestamp receipt
- Initial visual inspection for completeness
- Record basic metadata (supplier name, invoice number, date)

### 2. Type Classification
**Decision Criteria**:
- **Delivery Location**: Store vs Warehouse
- **Department Routing**: Finance vs Procurement vs Warehouse
- **GRPO Requirement**: Type 1 (no) vs Type 2/HO (yes)

### 3. Department Routing
**Immediate Actions**:
- **Finance (Type 1)**: Forward to AP section for direct processing
- **Procurement (Type 2)**: Queue for GRPO creation
- **Warehouse (HO)**: Queue for GRPO creation

### 4. Initial Data Capture
**Required Fields**:
- Supplier name and TIN
- Invoice number and date
- Delivery location (store number or HO)
- Gross invoice amount
- Department assignment

## System Integration

### Google Sheets Logging
**Tab**: "Invoice_Intake"
**Fields**:
- Receipt_Timestamp
- Invoice_Number
- Supplier_Name
- Supplier_TIN
- Invoice_Date
- Delivery_Location
- Invoice_Type (1, 2, HO)
- Gross_Amount
- Assigned_Department
- Status (Received, Routed, Processing)

### Automation Triggers
- **Type Classification**: Auto-determine based on delivery location
- **Department Assignment**: Auto-route based on invoice type
- **Status Updates**: Real-time tracking across departments

## Quality Controls
- **Completeness Check**: All required fields present
- **Duplicate Prevention**: Invoice number uniqueness validation
- **Routing Accuracy**: Type classification verification

## Daily Volume Expectations
- **500+ invoices** processed daily
- **Multi-department coordination** required
- **Real-time status tracking** essential