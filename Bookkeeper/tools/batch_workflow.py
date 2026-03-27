#!/usr/bin/env python3
"""
Taters Batch Workflow Processor
Processes approved invoices through intercompany billing and store payments.
"""

import os
import sys
from datetime import datetime
from typing import Dict, List
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.google_sheets_helper import GoogleSheetsHelper
from tools.intercompany_billing import IntercompanyBillingProcessor
from tools.store_payment_processor import StorePaymentProcessor

class BatchWorkflowProcessor:
    """Handles batch processing of approved invoices through the workflow."""

    def __init__(self):
        """Initialize the batch processor."""
        load_dotenv()

        # Initialize components
        sheets_id = os.getenv('GOOGLE_SHEETS_ID')
        if not sheets_id:
            raise ValueError("GOOGLE_SHEETS_ID not found in environment variables")

        self.sheets_helper = GoogleSheetsHelper(spreadsheet_id=sheets_id)
        self.billing_processor = IntercompanyBillingProcessor()
        self.payment_processor = StorePaymentProcessor()

    def process_approved_invoices(self) -> Dict:
        """
        Process all invoices with grpo_status == 'Approved' through billing and payments.

        Returns:
            Summary of processing results
        """
        # Get all intake records
        intake_records = self.sheets_helper.get_all_records('Invoice_Intake')

        # Filter approved invoices
        approved_invoices = [
            record for record in intake_records
            if str(record.get('grpo_status', '')).lower() == 'approved'
        ]

        results = {
            'total_approved': len(approved_invoices),
            'bills_created': 0,
            'payments_processed': 0,
            'errors': []
        }

        print(f"Found {len(approved_invoices)} approved invoices for processing")

        for invoice in approved_invoices:
            try:
                # Handle both lowercase and title case field names
                invoice_no = invoice.get('invoice_no') or invoice.get('Invoice No.') or invoice.get('invoice_number')
                invoice_type = invoice.get('invoice_type') or invoice.get('Invoice Type')
                ship_to = str(invoice.get('ship_to') or invoice.get('Ship To') or '').strip()
                supplier = invoice.get('supplier') or invoice.get('Supplier')
                sold_to = invoice.get('sold_to') or invoice.get('Sold To')
                date = invoice.get('date') or invoice.get('Date')
                items = invoice.get('items') or invoice.get('Items')
                quantity = invoice.get('quantity') or invoice.get('Quantity')
                rate = invoice.get('rate') or invoice.get('Rate')
                amount = invoice.get('amount') or invoice.get('Amount')
                total_sales = invoice.get('total_sales') or invoice.get('Total Sales')
                total_amount_due = invoice.get('total_amount_due') or invoice.get('Total Amount Due')

                if '|' in ship_to:
                    ship_to_entity = ship_to.split('|')[0].strip().upper()
                else:
                    ship_to_entity = ship_to.split()[0].strip().upper() if ship_to else ''

                is_tei = (ship_to_entity == 'TEI')
                if is_tei:
                    print(f"Processing TEI invoice {invoice_no}: billing amount will match invoice total (no markup)")
                else:
                    print(f"Processing invoice {invoice_no} ({invoice_type})")

                # Create intercompany bill
                # For demo, assume store number based on invoice type or default
                store_number = self._determine_store_number(invoice)

                bill_result = self.billing_processor.create_intercompany_bill(invoice, store_number, no_markup=is_tei)
                results['bills_created'] += 1
                if is_tei:
                    results['tei_bills_created'] = results.get('tei_bills_created', 0) + 1
                billing_number = bill_result.get('bill_no', bill_result.get('billing_number', ''))
                print(f"  [OK] Created bill {billing_number}")

                # For demo, auto-mark bill as sent and process payment
                self.billing_processor.mark_bill_sent(billing_number)

                # Create payment data (simplified for demo)
                payment_data = self._create_demo_payment_data(bill_result, invoice)
                payment_result = self.payment_processor.process_store_payment(billing_number, payment_data)
                results['payments_processed'] += 1
                print(f"  [OK] Processed payment {payment_result['payment_reference']}")

            except Exception as e:
                error_msg = f"Error processing invoice {invoice.get('invoice_no')}: {e}"
                results['errors'].append(error_msg)
                print(f"  [ERROR] {error_msg}")

        return results

    def _determine_store_number(self, invoice: Dict) -> str:
        """Determine store number for billing (simplified logic)."""
        # For demo, use a default store or based on sold_to
        sold_to = invoice.get('sold_to', '').lower()
        if 'store' in sold_to:
            # Extract store number if present
            import re
            match = re.search(r'store\s*(\d+)', sold_to, re.IGNORECASE)
            if match:
                return f"STORE_{match.group(1)}"
        return "STORE_001"  # Default

    def _create_demo_payment_data(self, bill_result: Dict, invoice: Dict) -> Dict:
        """Create demo payment data for processing."""
        # Use the new billing schema fields
        unit_price = bill_result.get('total_amount_due', bill_result.get('billing_amount', 0))

        # Handle both field name formats
        supplier = invoice.get('supplier') or invoice.get('Supplier')
        items = invoice.get('items') or invoice.get('Items')
        date = invoice.get('date') or invoice.get('Date')
        quantity = invoice.get('quantity') or invoice.get('Quantity')

        return {
            'vendor_name': supplier,
            'vendor_tin': '123-456-789-000',  # Demo TIN
            'vendor_address': 'Demo Address',
            'item_description': items,
            'quantity': quantity,
            'unit_price': unit_price,
            'invoice_date': date,
            'voucher_date': datetime.now().date().isoformat(),
            'document_series_number': f"DOC-{bill_result.get('bill_no', '')}",
            'payment_method': 'Bank Transfer',
            'notes': f"Auto-processed payment for {bill_result.get('bill_no', '')}"
        }

    def get_workflow_summary(self) -> Dict:
        """Get summary of all workflow components."""
        intake_summary = self._get_intake_summary()
        grpo_summary = self._get_grpo_summary()
        billing_summary = self._get_billing_summary()
        payment_summary = self._get_payment_summary()

        return {
            'invoice_intake': intake_summary,
            'grpo_tracking': grpo_summary,
            'intercompany_billing': billing_summary,
            'store_payments': payment_summary
        }

    def _get_intake_summary(self) -> Dict:
        records = self.sheets_helper.get_all_records('Invoice_Intake')
        return {
            'total': len(records),
            'by_type': self._count_by_field(records, 'invoice_type'),
            'by_grpo_status': self._count_by_field(records, 'grpo_status'),
            'total_amount': sum(float(r.get('total_amount_due', 0)) for r in records)
        }

    def _get_grpo_summary(self) -> Dict:
        records = self.sheets_helper.get_all_records('GRPO_Tracking')
        return {
            'total': len(records),
            'by_status': self._count_by_field(records, 'approval_status'),
            'pending': len([r for r in records if r.get('approval_status') == 'Pending'])
        }

    def _get_billing_summary(self) -> Dict:
        records = self.sheets_helper.get_all_records('Intercompany_Billing')
        return {
            'total': len(records),
            'by_status': self._count_by_field(records, 'status'),
            'total_amount': sum(float(r.get('billing_amount', 0)) for r in records)
        }

    def _get_payment_summary(self) -> Dict:
        records = self.sheets_helper.get_all_records('Store_Payments')
        return {
            'total': len(records),
            'total_amount': sum(float(r.get('gross_amount', 0)) for r in records),
            'by_method': self._count_by_field(records, 'payment_method')
        }

    def _count_by_field(self, records: List[Dict], field: str) -> Dict:
        counts = {}
        for record in records:
            value = record.get(field, 'Unknown')
            counts[value] = counts.get(value, 0) + 1
        return counts

def main():
    """Main function for batch processing."""
    processor = BatchWorkflowProcessor()

    if len(sys.argv) < 2:
        print("Usage: python batch_workflow.py <command>")
        print("Commands:")
        print("  process    - Process approved invoices through billing and payments")
        print("  summary    - Show workflow summary")
        return

    command = sys.argv[1].lower()

    if command == 'process':
        print("Starting batch workflow processing...")
        results = processor.process_approved_invoices()
        print(f"\nProcessing complete:")
        print(f"  Approved invoices: {results['total_approved']}")
        print(f"  Bills created: {results['bills_created']}")
        print(f"  Payments processed: {results['payments_processed']}")
        if results['errors']:
            print(f"  Errors: {len(results['errors'])}")
            for error in results['errors']:
                print(f"    - {error}")

    elif command == 'summary':
        summary = processor.get_workflow_summary()
        print("Workflow Summary:")
        print(f"Invoice Intake: {summary['invoice_intake']['total']} invoices")
        print(f"GRPO Tracking: {summary['grpo_tracking']['total']} GRPOs ({summary['grpo_tracking']['pending']} pending)")
        print(f"Intercompany Billing: {summary['intercompany_billing']['total']} bills")
        print(f"Store Payments: {summary['store_payments']['total']} payments")

    else:
        print("Invalid command")

if __name__ == '__main__':
    main()