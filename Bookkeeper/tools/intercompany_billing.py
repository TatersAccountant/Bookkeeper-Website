#!/usr/bin/env python3
"""
Taters Accounts Payable - Intercompany Billing Tool
Handles HO billing of stores with appropriate markups for delivered items.
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.google_sheets_helper import GoogleSheetsHelper

class IntercompanyBillingProcessor:
    """Handles intercompany billing between HO and stores."""

    def __init__(self):
        """Initialize the intercompany billing processor."""
        load_dotenv()

        # Initialize Google Sheets
        sheets_id = os.getenv('GOOGLE_SHEETS_ID')
        if not sheets_id:
            raise ValueError("GOOGLE_SHEETS_ID not found in environment variables")

        self.sheets_helper = GoogleSheetsHelper(spreadsheet_id=sheets_id)

        # Markup configurations
        self.markup_rates = {
            'TYPE_1': {
                'default': 0.02,  # 2%
                'premium': 0.03   # 3%
            },
            'TYPE_2': {
                'fixed': 0.12  # 12%
            }
        }

        # Store-specific markup overrides (can be loaded from config)
        self.store_markups = {
            # Example: 'STORE_001': 0.03  # Premium location
        }

    def create_intercompany_bill(self, invoice_data: Dict, store_number: str, no_markup: bool = False) -> Dict:
        """
        Create an intercompany bill for a store.

        Args:
            invoice_data: Invoice details (from intake or GRPO)
            store_number: Store identifier
            no_markup: If true, bill amount equals supplier cost (for TEI/brand files)

        Returns:
            Billing record dictionary
        """
        invoice_type = invoice_data.get('invoice_type')

        # Skip HO invoices - no intercompany billing needed
        if invoice_type == 'HO':
            raise ValueError("HO invoices do not require intercompany billing")

        # Extract key invoice fields
        billed_by = invoice_data.get('sold_to', '')
        billed_to = invoice_data.get('ship_to', '')
        reference = str(invoice_data.get('invoice_no', invoice_data.get('invoice_number', '')))
        ref_doc_date = invoice_data.get('date', '')
        particulars = invoice_data.get('items', 'Goods/Services')
        total_sales = float(invoice_data.get('total_sales', 0))
        vatable_sales = float(invoice_data.get('vatable_sales', 0))

        # Determine profit type and calculate markup using formula: ((total_sales/1.12)/1.1)*markup_rate
        if no_markup:
            profit_type = '0%'
            markup_rate = 0.0
            base_cost = total_sales / 1.12 / 1.1
            markup_amount = 0.0
        elif invoice_type == 'TYPE_2':
            # 12% markup
            profit_type = '12%'
            markup_rate = 0.12
            base_cost = total_sales / 1.12 / 1.1
            markup_amount = base_cost * markup_rate
        elif invoice_type == 'TYPE_1':
            # Store-specific markup (2% or 3%)
            if store_number in self.store_markups:
                markup_rate = self.store_markups[store_number]
                profit_type = f'{markup_rate*100:.0f}%'
            else:
                markup_rate = self.markup_rates['TYPE_1']['default']
                profit_type = '2%'
            base_cost = total_sales / 1.12 / 1.1
            markup_amount = base_cost * markup_rate
        else:
            raise ValueError(f"Unknown invoice type: {invoice_type}")

        # Calculate amounts according to requested rules
        amount_due = markup_amount
        vat_amount = amount_due * 0.12

        if invoice_type == 'TYPE_2':
            # 12% markup path
            total_amount_due = amount_due + vat_amount + markup_amount
        else:
            # 2% / 3% markup path
            total_amount_due = amount_due + vat_amount

        # Generate billing number
        billing_number = self._generate_billing_number()
        billed_date = datetime.now().date().isoformat()
        due_date = (datetime.now() + timedelta(days=7)).date().isoformat()  # Changed from 30 to 7 days

        # Create billing record with new schema
        billing_record = {
            'billed_by': billed_by,
            'billed_to': billed_to,
            'bill_no': billing_number,
            'billed_date': billed_date,
            'due_date': due_date,
            'reference': reference,
            'ref_doc_date': ref_doc_date,
            'particulars': '',  # Leave blank for personnel to update
            'total_sales': total_sales,
            'vatable_sales': vatable_sales,
            'profit': profit_type,
            'markup': markup_amount,
            'amount_due': amount_due,  # Now equals markup amount only
            'vat': vat_amount,
            'total_amount_due': total_amount_due,
            'status': '',  # Leave blank for personnel to update
            'store_number': store_number,  # Add store number for payment processing
            'created_timestamp': datetime.now().isoformat()
        }

        # Log to Google Sheets
        try:
            self.sheets_helper.append_row('Intercompany_Billing', list(billing_record.values()))
            print(f"Intercompany bill {billing_number} created for store {store_number}")
        except Exception as e:
            print(f"Error creating intercompany bill: {e}")
            raise

        return billing_record

    def _calculate_markup(self, invoice_type: str, supplier_cost: float, store_number: str) -> tuple:
        """
        Calculate markup amount based on invoice type and store.

        Returns:
            Tuple of (markup_rate, markup_amount)
        """
        if invoice_type == 'TYPE_2':
            # Fixed 12% markup
            markup_rate = self.markup_rates['TYPE_2']['fixed']
            markup_amount = supplier_cost * markup_rate

        elif invoice_type == 'TYPE_1':
            # Store-specific markup (2% or 3%)
            if store_number in self.store_markups:
                markup_rate = self.store_markups[store_number]
            else:
                markup_rate = self.markup_rates['TYPE_1']['default']
            markup_amount = supplier_cost * markup_rate

        else:
            raise ValueError(f"Unknown invoice type: {invoice_type}")

        return markup_rate, markup_amount

    def _generate_billing_number(self) -> str:
        """Generate next billing number sequentially."""
        try:
            # Get existing billing numbers
            records = self.sheets_helper.get_all_records('Intercompany_Billing')

            if not records:
                next_num = 1
            else:
                # Find the highest number
                max_num = 0
                for record in records:
                    bill_num = record.get('billing_number', '')
                    if bill_num.startswith('BILL-2026-'):
                        try:
                            num = int(bill_num.split('-')[-1])
                            max_num = max(max_num, num)
                        except (ValueError, IndexError):
                            continue
                next_num = max_num + 1

            return f"BILL-2026-{next_num:03d}"

        except Exception as e:
            print(f"Error generating billing number: {e}")
            # Fallback to timestamp-based number
            timestamp = datetime.now().strftime('%H%M%S')
            return f"BILL-2026-{timestamp}"

    def get_pending_bills(self, store_number: Optional[str] = None) -> List[Dict]:
        """
        Get pending intercompany bills.

        Args:
            store_number: Filter by specific store (optional)

        Returns:
            List of pending billing records
        """
        try:
            records = self.sheets_helper.get_all_records('Intercompany_Billing')

            pending = []
            for record in records:
                if record.get('status') == 'Pending':
                    pending.append(record)

            return pending
        except Exception as e:
            print(f"Error retrieving pending bills: {e}")
            return []
    def mark_bill_sent(self, billing_number: str) -> bool:
        """
        Mark a bill as sent to the store.

        Args:
            billing_number: Bill to mark as sent

        Returns:
            True if update successful
        """
        return self._update_bill_status(billing_number, 'Sent')

    def mark_bill_paid(self, billing_number: str, payment_date: str = None) -> bool:
        """
        Mark a bill as paid by the store.

        Args:
            billing_number: Bill to mark as paid
            payment_date: Date of payment (defaults to today)

        Returns:
            True if update successful
        """
        if payment_date is None:
            payment_date = datetime.now().date().isoformat()

        try:
            # Find and update the bill record
            records = self.sheets_helper.get_all_records('Intercompany_Billing')

            for i, record in enumerate(records):
                # Try both field names (bill_no and Bill No.)
                bill_no = record.get('bill_no') or record.get('Bill No.')
                if bill_no == billing_number:
                    row_index = i + 2  # +2 for 1-indexing and header

                    # Update status to Paid (column P = 16)
                    self.sheets_helper.update_cell('Intercompany_Billing', f'P{row_index}', 'Paid')
                    print(f"Bill {billing_number} marked as paid")
                    return True

            print(f"Bill {billing_number} not found")
            return False

        except Exception as e:
            print(f"Error marking bill as paid: {e}")
            return False

    def _update_bill_status(self, billing_number: str, new_status: str) -> bool:
        """Update the status of a billing record."""
        try:
            records = self.sheets_helper.get_all_records('Intercompany_Billing')

            for i, record in enumerate(records):
                # Try both field names (bill_no and Bill No.)
                bill_no = record.get('bill_no') or record.get('Bill No.')
                if bill_no == billing_number:
                    row_index = i + 2  # +2 for 1-indexing and header
                    self.sheets_helper.update_cell('Intercompany_Billing', f'P{row_index}', new_status)
                    print(f"Bill {billing_number} status updated to {new_status}")
                    return True

            print(f"Bill {billing_number} not found")
            return False

        except Exception as e:
            print(f"Error updating bill status: {e}")
            return False

    def get_billing_summary(self) -> Dict:
        """Get summary statistics of intercompany billing."""
        try:
            records = self.sheets_helper.get_all_records('Intercompany_Billing')

            summary = {
                'total_bills': len(records),
                'by_status': {},
                'by_store': {},
                'by_invoice_type': {},
                'total_billing_amount': 0.0,
                'total_markup_amount': 0.0,
                'pending_payments': 0,
                'overdue_bills': 0
            }

            today = datetime.now().date()

            for record in records:
                # Count by status
                status = record.get('status', 'Unknown')
                summary['by_status'][status] = summary['by_status'].get(status, 0) + 1

                if status == 'Pending':
                    summary['pending_payments'] += 1

                # Count by store
                store = record.get('store_number', 'Unknown')
                summary['by_store'][store] = summary['by_store'].get(store, 0) + 1

                # Count by invoice type
                inv_type = record.get('invoice_type', 'Unknown')
                summary['by_invoice_type'][inv_type] = summary['by_invoice_type'].get(inv_type, 0) + 1

                # Sum amounts
                try:
                    billing_amt = float(record.get('billing_amount', 0))
                    markup_amt = float(record.get('markup_amount', 0))

                    summary['total_billing_amount'] += billing_amt
                    summary['total_markup_amount'] += markup_amt
                except (ValueError, TypeError):
                    pass

                # Check for overdue
                try:
                    due_date = datetime.fromisoformat(record.get('due_date', '')).date()
                    if status in ['Pending', 'Sent'] and today > due_date:
                        summary['overdue_bills'] += 1
                except (ValueError, TypeError):
                    pass

            return summary
        except Exception as e:
            print(f"Error generating billing summary: {e}")
            return {}


def main():
    """Main function for command-line usage."""
    processor = IntercompanyBillingProcessor()

    if len(sys.argv) < 2:
        print("Usage: python intercompany_billing.py <command> [args...]")
        print("Commands:")
        print("  bill <invoice_number> <store_number>")
        print("  sent <billing_number>")
        print("  paid <billing_number> [payment_date]")
        print("  pending [store_number]")
        print("  summary")
        return

    command = sys.argv[1].lower()

    if command == 'bill' and len(sys.argv) >= 4:
        invoice_number = sys.argv[2]
        store_number = sys.argv[3]

        try:
            # Get invoice data from intake or GRPO
            intake_records = processor.sheets_helper.get_all_records('Invoice_Intake')
            invoice_data = None

            for record in intake_records:
                if str(record.get('invoice_number', record.get('invoice_no', ''))) == str(invoice_number):
                    invoice_data = record
                    break

            if not invoice_data:
                print(f"Invoice {invoice_number} not found")
                return

            result = processor.create_intercompany_bill(invoice_data, store_number)
            print(f"Bill {result['billing_number']} created: ₱{result['billing_amount']:,.2f} "
                  f"(Cost: ₱{result['supplier_cost']:,.2f}, Markup: ₱{result['markup_amount']:,.2f})")

        except Exception as e:
            print(f"Error creating bill: {e}")

    elif command == 'sent' and len(sys.argv) >= 3:
        billing_number = sys.argv[2]
        success = processor.mark_bill_sent(billing_number)
        if success:
            print(f"Bill {billing_number} marked as sent")
        else:
            print(f"Failed to update bill {billing_number}")

    elif command == 'paid' and len(sys.argv) >= 3:
        billing_number = sys.argv[2]
        payment_date = sys.argv[3] if len(sys.argv) > 3 else None
        success = processor.mark_bill_paid(billing_number, payment_date)
        if success:
            print(f"Bill {billing_number} marked as paid")
        else:
            print(f"Failed to update bill {billing_number}")

    elif command == 'pending':
        store_number = sys.argv[2] if len(sys.argv) > 2 else None
        pending = processor.get_pending_bills(store_number)

        if pending:
            print(f"Found {len(pending)} pending bills" + (f" for store {store_number}" if store_number else ""))
            for bill in pending:
                print(f"- {bill['billing_number']}: Store {bill['store_number']} - ₱{bill['billing_amount']:,.2f} "
                      f"(Due: {bill['due_date']})")
        else:
            print("No pending bills found")

    elif command == 'summary':
        summary = processor.get_billing_summary()
        print("Intercompany Billing Summary:")
        print(f"Total Bills: {summary['total_bills']}")
        print(f"Total Billing Amount: ₱{summary['total_billing_amount']:,.2f}")
        print(f"Total Markup Revenue: ₱{summary['total_markup_amount']:,.2f}")
        print(f"Pending Payments: {summary['pending_payments']}")
        print(f"Overdue Bills: {summary['overdue_bills']}")
        print("\nBy Status:")
        for status, count in summary['by_status'].items():
            print(f"  {status}: {count}")
        print("\nBy Store:")
        for store, count in summary['by_store'].items():
            print(f"  {store}: {count}")

    else:
        print("Invalid command or insufficient arguments")


if __name__ == '__main__':
    main()