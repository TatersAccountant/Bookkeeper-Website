#!/usr/bin/env python3
"""
Taters Cloud Batch Processor
Cloud Function version for automated processing when device is offline.
"""

import os
import sys
import logging
from datetime import datetime
from typing import Dict, List
import functions_framework
from google.cloud import secretmanager

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import our tools (will be deployed alongside)
from tools.google_sheets_helper import GoogleSheetsHelper
from tools.intercompany_billing import IntercompanyBillingProcessor
from tools.store_payment_processor import StorePaymentProcessor

# Configure logging for Cloud Functions
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CloudBatchProcessor:
    """Cloud-deployable version of the batch processor."""

    def __init__(self):
        """Initialize the cloud processor."""
        # Get configuration from environment variables (set in Cloud Function)
        sheets_id = os.getenv('GOOGLE_SHEETS_ID')
        if not sheets_id:
            raise ValueError("GOOGLE_SHEETS_ID environment variable not set")

        # For cloud deployment, credentials are handled automatically by Google Cloud
        # The service account will have access to the Google Sheets API
        self.sheets_helper = GoogleSheetsHelper(spreadsheet_id=sheets_id)
        self.billing_processor = IntercompanyBillingProcessor()
        self.payment_processor = StorePaymentProcessor()

    def process_approved_invoices(self) -> Dict:
        """
        Process all invoices with grpo_status == 'Approved' through billing and payments.

        Returns:
            Summary of processing results
        """
        try:
            logger.info("Starting cloud batch processing...")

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
                'errors': [],
                'timestamp': datetime.now().isoformat()
            }

            logger.info(f"Found {len(approved_invoices)} approved invoices for processing")

            if not approved_invoices:
                logger.info("No approved invoices to process")
                return results

            for invoice in approved_invoices:
                try:
                    invoice_no = invoice.get('invoice_no')
                    invoice_type = invoice.get('invoice_type')
                    ship_to = str(invoice.get('ship_to', '')).strip()
                    if '|' in ship_to:
                        ship_to_entity = ship_to.split('|')[0].strip().upper()
                    else:
                        ship_to_entity = ship_to.split()[0].strip().upper() if ship_to else ''

                    is_tei = (ship_to_entity == 'TEI')
                    if is_tei:
                        logger.info(f"Processing TEI invoice {invoice_no}: billing amount will match invoice total (no markup)")
                    else:
                        logger.info(f"Processing invoice {invoice_no} ({invoice_type})")

                    # Create intercompany bill
                    store_number = self._determine_store_number(invoice)

                    bill_result = self.billing_processor.create_intercompany_bill(invoice, store_number, no_markup=is_tei)
                    results['bills_created'] += 1
                    if is_tei:
                        results['tei_bills_created'] = results.get('tei_bills_created', 0) + 1

                    billing_number = bill_result.get('bill_no', bill_result.get('billing_number', ''))
                    logger.info(f"Created bill {billing_number}")

                    # Mark bill as sent and process payment
                    self.billing_processor.mark_bill_sent(billing_number)

                    # Create payment data
                    payment_data = self._create_demo_payment_data(bill_result, invoice)
                    payment_result = self.payment_processor.process_store_payment(billing_number, payment_data)
                    results['payments_processed'] += 1
                    logger.info(f"Processed payment {payment_result['payment_reference']}")

                except Exception as e:
                    error_msg = f"Error processing invoice {invoice.get('invoice_no')}: {e}"
                    results['errors'].append(error_msg)
                    logger.error(error_msg)

            logger.info(f"Cloud batch processing complete: {results['bills_created']} bills, {results['payments_processed']} payments")
            return results

        except Exception as e:
            logger.error(f"Critical error in cloud batch processing: {e}")
            raise

    def _determine_store_number(self, invoice: Dict) -> str:
        """Determine store number for billing."""
        sold_to = invoice.get('sold_to', '').lower()
        if 'store' in sold_to:
            import re
            match = re.search(r'store\s*(\d+)', sold_to, re.IGNORECASE)
            if match:
                return f"STORE_{match.group(1)}"
        return "STORE_001"

    def _create_demo_payment_data(self, bill_result: Dict, invoice: Dict) -> Dict:
        """Create payment data for processing."""
        unit_price = bill_result.get('total_amount_due', bill_result.get('billing_amount', 0))
        return {
            'vendor_name': invoice.get('supplier'),
            'vendor_tin': '123-456-789-000',
            'vendor_address': 'Demo Address',
            'item_description': bill_result.get('particulars', invoice.get('items', 'Office Supplies')),
            'quantity': invoice.get('quantity', 1),
            'unit_price': unit_price,
            'invoice_date': invoice.get('date'),
            'voucher_date': datetime.now().date().isoformat(),
            'document_series_number': f"DOC-{bill_result.get('bill_no', '')}",
            'payment_method': 'Bank Transfer',
            'notes': f"Auto-processed payment for {bill_result.get('bill_no', '')}"
        }

@functions_framework.http
def process_batch_http(request):
    """
    HTTP Cloud Function entry point.
    Can be triggered by Cloud Scheduler or HTTP requests.
    """
    try:
        processor = CloudBatchProcessor()
        results = processor.process_approved_invoices()

        return {
            'statusCode': 200,
            'body': results
        }

    except Exception as e:
        logger.error(f"Cloud Function error: {e}")
        return {
            'statusCode': 500,
            'body': {'error': str(e)}
        }

# For direct execution (testing)
def main():
    """Main function for local testing."""
    processor = CloudBatchProcessor()
    results = processor.process_approved_invoices()
    print("Processing Results:")
    print(f"Approved invoices: {results['total_approved']}")
    print(f"Bills created: {results['bills_created']}")
    print(f"Payments processed: {results['payments_processed']}")
    if results['errors']:
        print(f"Errors: {len(results['errors'])}")
        for error in results['errors']:
            print(f"  - {error}")

if __name__ == '__main__':
    main()