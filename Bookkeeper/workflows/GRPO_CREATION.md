# GRPO CREATION WORKFLOW

## Overview
Documentation and verification phase where Goods Receipt Purchase Orders (GRPO) are created for eligible invoices before data entry processing.

## GRPO Requirements by Invoice Type

### Type 1 Invoices (Store Direct)
**GRPO Required**: No
**Reason**: Direct processing by Finance Department
**Process**: Skip GRPO creation, proceed to intercompany billing

### Type 2 Invoices (Store Direct)
**GRPO Required**: Yes
**Responsible Department**: Procurement Department
**Purpose**: Verify goods receipt before billing stores

### Head Office Invoices (Warehouse Direct)
**GRPO Required**: Yes
**Responsible Department**: Warehouse Department
**Purpose**: Verify warehouse receipt before HO expense recording

## GRPO Creation Process

### 1. Invoice Review
**Input**: Routed invoice from intake process
**Verification**:
- Goods physically received and inspected
- Quantities match invoice
- Quality standards met
- Delivery documentation complete

### 2. GRPO Generation
**Required Fields**:
- GRPO_Number (auto-generated: GRPO-2026-001)
- Invoice_Reference
- Supplier_Details (Name, TIN, Address)
- Item_Details (Description, Quantity, Unit_Price)
- Receipt_Date
- Inspector_Name
- Quality_Notes

### 3. Approval Workflow
**For Type 2 (Procurement)**:
- Procurement Officer review
- Department Head approval
- Forward to Finance for intercompany billing

**For HO (Warehouse)**:
- Warehouse Supervisor review
- Department Head approval
- Forward to Finance for direct processing

## System Integration

### Google Sheets Structure
**Tab**: "GRPO_Tracking"
**Fields**:
- GRPO_Number
- Invoice_Number
- Invoice_Type
- Supplier_Name
- Supplier_TIN
- Item_Description
- Quantity_Ordered
- Quantity_Received
- Unit_Price
- Total_Amount
- Receipt_Date
- Inspector_Name
- Quality_Status
- Approval_Status
- Created_By_Department

### Automation Features
- **GRPO Numbering**: Sequential auto-increment (GRPO-2026-001)
- **Invoice Linking**: Automatic reference to source invoice
- **Approval Routing**: Department-specific approval workflows
- **Status Tracking**: Real-time GRPO status across departments

## Quality Assurance
- **Receipt Verification**: Physical count vs invoice quantity
- **Documentation**: Complete GRPO record with signatures
- **Approval Gates**: Multi-level approval for high-value items
- **Audit Trail**: Complete history of GRPO lifecycle

## Integration Points
- **Invoice Intake**: Source data for GRPO creation
- **Intercompany Billing**: Approved GRPO enables billing process
- **Store Payments**: GRPO reference for payment reconciliation

## Performance Metrics
- **GRPO Creation Time**: < 30 minutes per invoice
- **Approval Cycle**: < 2 hours for standard items
- **Accuracy Rate**: 100% quantity and quality verification