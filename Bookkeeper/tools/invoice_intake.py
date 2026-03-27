#!/usr/bin/env python3
"""
Taters Accounts Payable - Invoice Intake & Sorting Tool
Handles the first phase of AP processing: receiving, classifying, and routing supplier invoices.
"""

import os
import sys
from datetime import datetime
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.google_sheets_helper import GoogleSheetsHelper

class InvoiceIntakeProcessor:
    """Handles invoice intake, classification, and routing for the AP system."""

    def __init__(self):
        """Initialize the invoice intake processor."""
        load_dotenv()

        # Initialize Google Sheets
        sheets_id = os.getenv('GOOGLE_SHEETS_ID')
        if not sheets_id:
            raise ValueError("GOOGLE_SHEETS_ID not found in environment variables")

        self.sheets_helper = GoogleSheetsHelper(spreadsheet_id=sheets_id)

        # Invoice type configurations
        self.invoice_types = {
            'TYPE_1': {
                'name': 'Store Invoice Type 1',
                'department': 'Finance',
                'grpo_required': False,
                'description': 'Direct to stores, no GRPO required'
            },
            'TYPE_2': {
                'name': 'Store Invoice Type 2',
                'department': 'Procurement',
                'grpo_required': True,
                'description': 'Direct to stores, GRPO required'
            },
            'HO': {
                'name': 'Head Office Invoice',
                'department': 'Warehouse',
                'grpo_required': True,
                'description': 'Direct to warehouse, GRPO required'
            }
        }

    def intake_invoice(self, invoice_data: Dict) -> Dict:
        """
        Process a new invoice intake.

        Args:
            invoice_data: Dictionary containing invoice details

        Returns:
            Dictionary with processing results
        """
        required_fields = [
            'supplier', 'sold_to', 'ship_to', 'invoice_no', 'date', 'items',
            'quantity', 'rate', 'amount', 'total_sales', 'item_discount',
            'vatable_sales', 'vat_exempt_sales', 'zero_rated_sales', 'vat_amount',
            'total_amount_due'
        ]

        # Backward compatibility with older keys
        backwards = {
            'supplier_name': 'supplier',
            'invoice_number': 'invoice_no',
            'invoice_date': 'date',
            'gross_amount': 'amount'
        }
        for old_key, new_key in backwards.items():
            if old_key in invoice_data and new_key not in invoice_data:
                invoice_data[new_key] = invoice_data[old_key]

        for field in required_fields:
            if field not in invoice_data:
                raise ValueError(f"Missing required field: {field}")

        invoice_type = invoice_data.get('invoice_type') or self._classify_invoice(invoice_data.get('ship_to', ''))

        assigned_department = self.invoice_types.get(invoice_type, {}).get('department', 'Finance')

        intake_record = {
            'receipt_timestamp': datetime.now().isoformat(),
            'supplier': invoice_data['supplier'],
            'sold_to': invoice_data['sold_to'],
            'ship_to': invoice_data['ship_to'],
            'invoice_no': invoice_data['invoice_no'],
            'date': invoice_data['date'],
            'items': invoice_data['items'],
            'quantity': float(invoice_data['quantity']),
            'rate': float(invoice_data['rate']),
            'amount': float(invoice_data['amount']),
            'total_sales': float(invoice_data['total_sales']),
            'item_discount': float(invoice_data.get('item_discount', 0.0)),
            'vatable_sales': float(invoice_data.get('vatable_sales', 0.0)),
            'vat_exempt_sales': float(invoice_data.get('vat_exempt_sales', 0.0)),
            'zero_rated_sales': float(invoice_data.get('zero_rated_sales', 0.0)),
            'vat_amount': float(invoice_data.get('vat_amount', 0.0)),
            'total_amount_due': float(invoice_data['total_amount_due']),
            'invoice_type': invoice_type,
            'assigned_department': assigned_department,
            'grpo_status': 'Pending',
            'status': 'Received',
            'notes': invoice_data.get('notes', '')
        }

        try:
            self._ensure_intake_headers()
            self.sheets_helper.append_row('Invoice_Intake', list(intake_record.values()))
            intake_record['status'] = 'Routed'
            self._update_status(intake_record['invoice_no'], 'Routed')
            self._sync_to_other_tabs(intake_record)
        except Exception as e:
            print(f"Error logging to Google Sheets: {e}")
            intake_record['status'] = 'Error'

        return intake_record

    def _ensure_intake_headers(self):
        headers = [
            'receipt_timestamp', 'supplier', 'sold_to', 'ship_to', 'invoice_no', 'date',
            'items', 'quantity', 'rate', 'amount', 'total_sales', 'item_discount',
            'vatable_sales', 'vat_exempt_sales', 'zero_rated_sales', 'vat_amount',
            'total_amount_due', 'invoice_type', 'assigned_department', 'grpo_status', 'status', 'notes'
        ]
        spreadsheet = self.sheets_helper.open_spreadsheet(self.sheets_helper.spreadsheet_id)
        worksheet = self.sheets_helper.get_worksheet(spreadsheet, 'Invoice_Intake')
        current = worksheet.row_values(1)
        if current != headers:
            self.sheets_helper.update_range(worksheet, 'A1:U1', [headers])

    def _sync_to_other_tabs(self, intake_record: Dict):
        # Copy core invoice data to GRPO_Tracking and Intercompany_Billing
        base_row = [
            intake_record['supplier'], intake_record['sold_to'], intake_record['ship_to'],
            intake_record['invoice_no'], intake_record['date'], intake_record['items'],
            intake_record['quantity'], intake_record['rate'], intake_record['amount'],
            intake_record['total_sales'], intake_record['item_discount'],
            intake_record['vatable_sales'], intake_record['vat_exempt_sales'],
            intake_record['zero_rated_sales'], intake_record['vat_amount'],
            intake_record['total_amount_due'], intake_record['invoice_type'],
            intake_record['assigned_department'], intake_record['grpo_status'], intake_record['status']
        ]

        # GRPO_Tracking row: initial fields (manual fields blank)
        grpo_row = base_row + ['','', '', '', '']  # grpo_no, quantity_received, receipt_date, inspector_name, quality_status
        grpo_records = self.sheets_helper.get_all_records('GRPO_Tracking')
        if not any(str(r.get('invoice_no')) == str(intake_record['invoice_no']) for r in grpo_records):
            self.sheets_helper.append_row('GRPO_Tracking', grpo_row)

        # Intercompany_Billing row: initial fields with status
        billing_row = base_row + ['','', '', '', '', '', '']  # billing_no, store_number, billing_amount, due_date, status, created_timestamp, notes
        billing_records = self.sheets_helper.get_all_records('Intercompany_Billing')
        if not any(str(r.get('invoice_no')) == str(intake_record['invoice_no']) for r in billing_records):
            self.sheets_helper.append_row('Intercompany_Billing', billing_row)

    def _classify_invoice(self, delivery_location: str) -> str:
        """
        Classify invoice based on delivery location.

        Args:
            delivery_location: Where the goods were delivered

        Returns:
            Invoice type classification
        """
        location_lower = delivery_location.lower()

        if 'warehouse' in location_lower or 'ho' in location_lower or 'head office' in location_lower:
            return 'HO'
        elif 'store' in location_lower:
            # For now, default to TYPE_1 - could be enhanced with more logic
            return 'TYPE_1'
        else:
            # Default classification - could prompt for manual classification
            return 'TYPE_1'

    def _update_status(self, invoice_number: str, new_status: str):
        """Update the status of an invoice in the intake log."""
        try:
            spreadsheet = self.sheets_helper.open_spreadsheet(self.sheets_helper.spreadsheet_id)
            worksheet = self.sheets_helper.get_worksheet(spreadsheet, 'Invoice_Intake')
            header = worksheet.row_values(1)
            status_col = None
            invoice_no_col = None
            for idx, col in enumerate(header, start=1):
                if col.lower() == 'status':
                    status_col = idx
                if col.lower() in ('invoice_no', 'invoice_number'):
                    invoice_no_col = idx
            if not status_col or not invoice_no_col:
                return

            records = worksheet.get_all_records()
            for i, record in enumerate(records, start=2):
                if str(record.get('invoice_no', record.get('invoice_number', ''))) == str(invoice_number):
                    self.sheets_helper.update_cell('Invoice_Intake', i, status_col, new_status)
                    break
        except Exception as e:
            print(f"Error updating status: {e}")

    def get_pending_invoices(self, department: Optional[str] = None) -> List[Dict]:
        """
        Get pending invoices, optionally filtered by department.

        Args:
            department: Filter by assigned department

        Returns:
            List of pending invoice records
        """
        try:
            records = self.sheets_helper.get_all_records('Invoice_Intake')

            pending = []
            for record in records:
                if record.get('status') in ['Received', 'Routed']:
                    if department is None or record.get('assigned_department') == department:
                        pending.append(record)

            return pending
        except Exception as e:
            print(f"Error retrieving pending invoices: {e}")
            return []

    def get_invoice_summary(self) -> Dict:
        """Get summary statistics of invoice intake."""
        try:
            records = self.sheets_helper.get_all_records('Invoice_Intake')

            summary = {
                'total_invoices': len(records),
                'by_type': {},
                'by_department': {},
                'by_status': {},
                'total_amount': 0.0
            }

            for record in records:
                inv_type = record.get('invoice_type', 'Unknown')
                summary['by_type'][inv_type] = summary['by_type'].get(inv_type, 0) + 1

                dept = record.get('assigned_department', 'Unknown')
                summary['by_department'][dept] = summary['by_department'].get(dept, 0) + 1

                status = record.get('status', record.get('grpo_status', 'Unknown'))
                summary['by_status'][status] = summary['by_status'].get(status, 0) + 1

                try:
                    amount = float(record.get('total_amount_due', record.get('amount', 0)))
                    summary['total_amount'] += amount
                except (ValueError, TypeError):
                    pass

            return summary
        except Exception as e:
            print(f"Error generating summary: {e}")
            return {}


def main():
    """Main function for command-line usage."""
    processor = InvoiceIntakeProcessor()

    if len(sys.argv) < 2:
        print("Usage: python invoice_intake.py <command> [args...]")
        print("Commands:")
        print("  intake <supplier_name> <supplier_tin> <invoice_number> <invoice_date> <gross_amount> <delivery_location>")
        print("  pending [department]")
        print("  summary")
        return

    command = sys.argv[1].lower()

    if command == 'intake' and len(sys.argv) >= 8:
        invoice_data = {
            'supplier_name': sys.argv[2],
            'supplier_tin': sys.argv[3],
            'invoice_number': sys.argv[4],
            'invoice_date': sys.argv[5],
            'gross_amount': sys.argv[6],
            'delivery_location': sys.argv[7],
            'notes': ' '.join(sys.argv[8:]) if len(sys.argv) > 8 else ''
        }

        result = processor.intake_invoice(invoice_data)
        print(f"Invoice {result['invoice_number']} processed successfully")
        print(f"Type: {result['invoice_type']}")
        print(f"Assigned to: {result['assigned_department']}")
        print(f"Status: {result['status']}")

    elif command == 'pending':
        department = sys.argv[2] if len(sys.argv) > 2 else None
        pending = processor.get_pending_invoices(department)

        if pending:
            print(f"Found {len(pending)} pending invoices" + (f" for {department}" if department else ""))
            for inv in pending:
                print(f"- {inv['invoice_number']}: {inv['supplier_name']} ({inv['assigned_department']})")
        else:
            print("No pending invoices found")

    elif command == 'summary':
        summary = processor.get_invoice_summary()
        print("Invoice Intake Summary:")
        print(f"Total Invoices: {summary['total_invoices']}")
        print(f"Total Amount: ₱{summary['total_amount']:,.2f}")
        print("\nBy Type:")
        for inv_type, count in summary['by_type'].items():
            print(f"  {inv_type}: {count}")
        print("\nBy Department:")
        for dept, count in summary['by_department'].items():
            print(f"  {dept}: {count}")
        print("\nBy Status:")
        for status, count in summary['by_status'].items():
            print(f"  {status}: {count}")

    else:
        print("Invalid command or insufficient arguments")


if __name__ == '__main__':
    main()