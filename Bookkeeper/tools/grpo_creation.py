#!/usr/bin/env python3
"""
Taters Accounts Payable - GRPO Creation Tool
Handles Goods Receipt Purchase Order creation for eligible invoices.
"""

import os
import sys
from datetime import datetime
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.google_sheets_helper import GoogleSheetsHelper

class GRPOCreator:
    """Handles GRPO creation and management for the AP system."""

    def __init__(self):
        """Initialize the GRPO creator."""
        load_dotenv()

        # Initialize Google Sheets
        sheets_id = os.getenv('GOOGLE_SHEETS_ID')
        if not sheets_id:
            raise ValueError("GOOGLE_SHEETS_ID not found in environment variables")

        self.sheets_helper = GoogleSheetsHelper(spreadsheet_id=sheets_id)

    def create_grpo(self, invoice_data: Dict, receipt_data: Dict) -> Dict:
        """
        Create a GRPO for an approved invoice.

        Args:
            invoice_data: Invoice details from intake
            receipt_data: Goods receipt verification details

        Returns:
            GRPO record dictionary
        """
        # Validate GRPO requirement
        invoice_type = invoice_data.get('invoice_type')
        if invoice_type == 'TYPE_1':
            raise ValueError("Type 1 invoices do not require GRPO creation")

        # Generate GRPO number
        grpo_number = self._generate_grpo_number()

        # Create GRPO record
        grpo_record = {
            'grpo_number': grpo_number,
            'invoice_number': invoice_data['invoice_number'],
            'invoice_type': invoice_type,
            'supplier_name': invoice_data['supplier_name'],
            'supplier_tin': invoice_data['supplier_tin'],
            'item_description': receipt_data.get('item_description', ''),
            'quantity_ordered': float(receipt_data.get('quantity_ordered', 0)),
            'quantity_received': float(receipt_data.get('quantity_received', 0)),
            'unit_price': float(receipt_data.get('unit_price', 0)),
            'total_amount': float(invoice_data['gross_amount']),
            'receipt_date': receipt_data.get('receipt_date', datetime.now().date().isoformat()),
            'inspector_name': receipt_data.get('inspector_name', ''),
            'quality_status': receipt_data.get('quality_status', 'Pending'),
            'approval_status': 'Pending',
            'created_by_department': self._get_department_for_invoice_type(invoice_type),
            'created_timestamp': datetime.now().isoformat(),
            'notes': receipt_data.get('notes', '')
        }

        # Validate receipt quantities
        if grpo_record['quantity_received'] != grpo_record['quantity_ordered']:
            grpo_record['notes'] += f" Quantity variance: ordered {grpo_record['quantity_ordered']}, received {grpo_record['quantity_received']}"

        # Log to Google Sheets
        try:
            self.sheets_helper.append_row('GRPO_Tracking', list(grpo_record.values()))
            print(f"GRPO {grpo_number} created successfully")
        except Exception as e:
            print(f"Error creating GRPO: {e}")
            raise

        return grpo_record

    def _generate_grpo_number(self) -> str:
        """Generate next GRPO number sequentially."""
        try:
            # Get existing GRPO numbers
            records = self.sheets_helper.get_all_records('GRPO_Tracking')

            if not records:
                next_num = 1
            else:
                # Find the highest number
                max_num = 0
                for record in records:
                    grpo_num = record.get('grpo_number', '')
                    if grpo_num.startswith('GRPO-2026-'):
                        try:
                            num = int(grpo_num.split('-')[-1])
                            max_num = max(max_num, num)
                        except (ValueError, IndexError):
                            continue
                next_num = max_num + 1

            return f"GRPO-2026-{next_num:03d}"

        except Exception as e:
            print(f"Error generating GRPO number: {e}")
            # Fallback to timestamp-based number
            timestamp = datetime.now().strftime('%H%M%S')
            return f"GRPO-2026-{timestamp}"

    def _get_department_for_invoice_type(self, invoice_type: str) -> str:
        """Get the department responsible for GRPO creation."""
        department_map = {
            'TYPE_2': 'Procurement',
            'HO': 'Warehouse'
        }
        return department_map.get(invoice_type, 'Unknown')

    def approve_grpo(self, grpo_number: str, approver_name: str, quality_status: str = 'Approved') -> bool:
        """
        Approve a GRPO after quality inspection.

        Args:
            grpo_number: GRPO number to approve
            approver_name: Name of the approver
            quality_status: Quality inspection result

        Returns:
            True if approval successful
        """
        try:
            # Find and update the GRPO record
            records = self.sheets_helper.get_all_records('GRPO_Tracking')

            for i, record in enumerate(records):
                if record.get('grpo_number') == grpo_number:
                    # Update approval fields
                    row_index = i + 2  # +2 for 1-indexing and header

                    # Update quality status
                    self.sheets_helper.update_cell('GRPO_Tracking', f'L{row_index}', quality_status)

                    # Update approval status
                    self.sheets_helper.update_cell('GRPO_Tracking', f'M{row_index}', 'Approved')

                    # Add approval note
                    current_notes = record.get('notes', '')
                    approval_note = f" Approved by {approver_name} on {datetime.now().isoformat()}"
                    new_notes = current_notes + approval_note
                    self.sheets_helper.update_cell('GRPO_Tracking', f'P{row_index}', new_notes)

                    print(f"GRPO {grpo_number} approved successfully")
                    return True

            print(f"GRPO {grpo_number} not found")
            return False

        except Exception as e:
            print(f"Error approving GRPO: {e}")
            return False

    def get_pending_grpo(self, department: Optional[str] = None) -> List[Dict]:
        """
        Get pending GRPOs for approval.

        Args:
            department: Filter by department

        Returns:
            List of pending GRPO records
        """
        try:
            records = self.sheets_helper.get_all_records('GRPO_Tracking')

            pending = []
            for record in records:
                if record.get('approval_status') == 'Pending':
                    if department is None or record.get('created_by_department') == department:
                        pending.append(record)

            return pending
        except Exception as e:
            print(f"Error retrieving pending GRPOs: {e}")
            return []

    def get_grpo_summary(self) -> Dict:
        """Get summary statistics of GRPO creation."""
        try:
            records = self.sheets_helper.get_all_records('GRPO_Tracking')

            summary = {
                'total_grpo': len(records),
                'by_status': {},
                'by_department': {},
                'by_invoice_type': {},
                'pending_approval': 0,
                'quality_issues': 0
            }

            for record in records:
                # Count by approval status
                status = record.get('approval_status', 'Unknown')
                summary['by_status'][status] = summary['by_status'].get(status, 0) + 1

                if status == 'Pending':
                    summary['pending_approval'] += 1

                # Count by department
                dept = record.get('created_by_department', 'Unknown')
                summary['by_department'][dept] = summary['by_department'].get(dept, 0) + 1

                # Count by invoice type
                inv_type = record.get('invoice_type', 'Unknown')
                summary['by_invoice_type'][inv_type] = summary['by_invoice_type'].get(inv_type, 0) + 1

                # Count quality issues
                quality = record.get('quality_status', '').lower()
                if 'reject' in quality or 'issue' in quality:
                    summary['quality_issues'] += 1

            return summary
        except Exception as e:
            print(f"Error generating GRPO summary: {e}")
            return {}


def main():
    """Main function for command-line usage."""
    creator = GRPOCreator()

    if len(sys.argv) < 2:
        print("Usage: python grpo_creation.py <command> [args...]")
        print("Commands:")
        print("  create <invoice_number> <item_description> <qty_ordered> <qty_received> <unit_price> <inspector_name> [notes]")
        print("  approve <grpo_number> <approver_name> [quality_status]")
        print("  pending [department]")
        print("  summary")
        return

    command = sys.argv[1].lower()

    if command == 'create' and len(sys.argv) >= 7:
        # First get invoice data
        invoice_number = sys.argv[2]
        try:
            intake_records = creator.sheets_helper.get_all_records('Invoice_Intake')
            invoice_data = None
            for record in intake_records:
                if str(record.get('invoice_number', record.get('invoice_no', ''))) == str(invoice_number):
                    invoice_data = record
                    break

            if not invoice_data:
                print(f"Invoice {invoice_number} not found in intake records")
                return

            receipt_data = {
                'item_description': sys.argv[3],
                'quantity_ordered': sys.argv[4],
                'quantity_received': sys.argv[5],
                'unit_price': sys.argv[6],
                'inspector_name': sys.argv[7],
                'receipt_date': datetime.now().date().isoformat(),
                'notes': ' '.join(sys.argv[8:]) if len(sys.argv) > 8 else ''
            }

            result = creator.create_grpo(invoice_data, receipt_data)
            print(f"GRPO {result['grpo_number']} created for invoice {invoice_number}")

        except Exception as e:
            print(f"Error creating GRPO: {e}")

    elif command == 'approve' and len(sys.argv) >= 4:
        grpo_number = sys.argv[2]
        approver_name = sys.argv[3]
        quality_status = sys.argv[4] if len(sys.argv) > 4 else 'Approved'

        success = creator.approve_grpo(grpo_number, approver_name, quality_status)
        if success:
            print(f"GRPO {grpo_number} approved by {approver_name}")
        else:
            print(f"Failed to approve GRPO {grpo_number}")

    elif command == 'pending':
        department = sys.argv[2] if len(sys.argv) > 2 else None
        pending = creator.get_pending_grpo(department)

        if pending:
            print(f"Found {len(pending)} pending GRPOs" + (f" for {department}" if department else ""))
            for grpo in pending:
                print(f"- {grpo['grpo_number']}: Invoice {grpo['invoice_number']} ({grpo['supplier_name']})")
        else:
            print("No pending GRPOs found")

    elif command == 'summary':
        summary = creator.get_grpo_summary()
        print("GRPO Creation Summary:")
        print(f"Total GRPOs: {summary['total_grpo']}")
        print(f"Pending Approval: {summary['pending_approval']}")
        print(f"Quality Issues: {summary['quality_issues']}")
        print("\nBy Status:")
        for status, count in summary['by_status'].items():
            print(f"  {status}: {count}")
        print("\nBy Department:")
        for dept, count in summary['by_department'].items():
            print(f"  {dept}: {count}")

    else:
        print("Invalid command or insufficient arguments")


if __name__ == '__main__':
    main()