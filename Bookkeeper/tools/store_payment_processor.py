#!/usr/bin/env python3
"""
Taters Accounts Payable - Store Payment Processor
Handles store recording and processing of intercompany bill payments.
"""

import os
import sys
from datetime import datetime
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.google_sheets_helper import GoogleSheetsHelper

class StorePaymentProcessor:
    """Handles store payment processing for intercompany bills."""

    def __init__(self):
        """Initialize the store payment processor."""
        load_dotenv()

        # Initialize Google Sheets
        sheets_id = os.getenv('GOOGLE_SHEETS_ID')
        if not sheets_id:
            raise ValueError("GOOGLE_SHEETS_ID not found in environment variables")

        self.sheets_helper = GoogleSheetsHelper(spreadsheet_id=sheets_id)

        # EWT rates by supplier type (configurable)
        self.ewt_rates = {
            'individual': 0.01,      # 1%
            'corporate': 0.02,       # 2%
            'professional': 0.05,    # 5%
            'consulting': 0.15       # 15%
        }

        # VAT rate
        self.vat_rate = float(os.getenv('VAT_RATE', 0.12))

    def process_store_payment(self, billing_number: str, payment_data: Dict) -> Dict:
        """
        Process a store payment for an intercompany bill.

        Args:
            billing_number: The intercompany billing number
            payment_data: Detailed payment information from store

        Returns:
            Payment record dictionary
        """
        # Get billing information
        billing_info = self._get_billing_info(billing_number)
        if not billing_info:
            raise ValueError(f"Billing {billing_number} not found")

        # Validate payment data
        required_fields = [
            'vendor_name', 'vendor_tin', 'vendor_address', 'item_description',
            'quantity', 'unit_price', 'invoice_date', 'voucher_date',
            'document_series_number', 'payment_method'
        ]

        for field in required_fields:
            if field not in payment_data:
                raise ValueError(f"Missing required field: {field}")

        # Calculate amounts
        gross_amount = float(payment_data['quantity']) * float(payment_data['unit_price'])
        net_of_vat = gross_amount / (1 + self.vat_rate)
        input_vat = net_of_vat * self.vat_rate

        # Determine EWT rate and calculate
        ewt_rate = self._determine_ewt_rate(payment_data)
        ewt_amount = net_of_vat * ewt_rate
        net_amount_payable = net_of_vat - ewt_amount

        # Generate payment reference
        payment_reference = self._generate_payment_reference()

        # Create payment record
        payment_record = {
            'payment_reference': payment_reference,
            'billing_number': billing_number,
            'store_number': billing_info['store_number'],
            'vendor_name': payment_data['vendor_name'],
            'vendor_tin': payment_data['vendor_tin'],
            'vendor_address': payment_data['vendor_address'],
            'item_description': payment_data['item_description'],
            'quantity': float(payment_data['quantity']),
            'unit_price': float(payment_data['unit_price']),
            'gross_amount': gross_amount,
            'net_of_vat': net_of_vat,
            'input_vat': input_vat,
            'ewt_rate': ewt_rate,
            'ewt_amount': ewt_amount,
            'net_amount_payable': net_amount_payable,
            'invoice_date': payment_data['invoice_date'],
            'voucher_date': payment_data['voucher_date'],
            'document_series_number': payment_data['document_series_number'],
            'payment_method': payment_data['payment_method'],
            'payment_date': payment_data.get('payment_date', datetime.now().date().isoformat()),
            'payment_status': 'Processed',
            'processed_timestamp': datetime.now().isoformat(),
            'notes': payment_data.get('notes', '')
        }

        # Log to Google Sheets
        try:
            self.sheets_helper.append_row('Store_Payments', list(payment_record.values()))

            # Update billing status to Paid
            from tools.intercompany_billing import IntercompanyBillingProcessor
            billing_processor = IntercompanyBillingProcessor()
            billing_processor.mark_bill_paid(billing_number, payment_record['payment_date'])

            print(f"Store payment {payment_reference} processed for billing {billing_number}")
        except Exception as e:
            print(f"Error processing store payment: {e}")
            raise

        return payment_record

    def _get_billing_info(self, billing_number: str) -> Optional[Dict]:
        """Get billing information by billing number."""
        try:
            records = self.sheets_helper.get_all_records('Intercompany_Billing')

            for record in records:
                # Try multiple field names for compatibility
                bill_no = (record.get('bill_no') or record.get('Bill No.') or
                          record.get('billing_number') or record.get('Billing Number'))
                if bill_no == billing_number:
                    # Add store_number if missing (for backward compatibility)
                    if 'store_number' not in record and 'Store Number' not in record:
                        # Try to extract from billed_to field or default
                        billed_to = record.get('billed_to') or record.get('Billed To') or ''
                        if '|' in billed_to:
                            # For TEI format: TEI|STORE_CODE|LOCATION
                            parts = billed_to.split('|')
                            if len(parts) >= 2:
                                record['store_number'] = parts[1].strip()
                            else:
                                record['store_number'] = 'STORE_001'
                        else:
                            record['store_number'] = 'STORE_001'
                    elif 'Store Number' in record:
                        record['store_number'] = record['Store Number']
                    return record

            return None
        except Exception as e:
            print(f"Error retrieving billing info: {e}")
            return None

    def _determine_ewt_rate(self, payment_data: Dict) -> float:
        """
        Determine EWT rate based on supplier and transaction type.

        Args:
            payment_data: Payment data containing supplier information

        Returns:
            EWT rate as decimal
        """
        # Check for explicit EWT rate in payment data
        if 'ewt_rate' in payment_data:
            try:
                return float(payment_data['ewt_rate'])
            except (ValueError, TypeError):
                pass

        # Determine based on supplier type hints in data
        supplier_info = payment_data.get('vendor_name', '').lower()
        item_description = payment_data.get('item_description', '').lower()
        notes = payment_data.get('notes', '').lower()

        combined_text = f"{supplier_info} {item_description} {notes}"

        # Check for professional/consulting services
        if any(keyword in combined_text for keyword in ['consulting', 'professional', 'service', 'advisory']):
            return self.ewt_rates['professional']
        elif any(keyword in combined_text for keyword in ['accounting', 'legal', 'audit']):
            return self.ewt_rates['consulting']

        # Check for corporate vs individual
        if any(keyword in combined_text for keyword in ['corp', 'corporation', 'inc', 'ltd', 'company']):
            return self.ewt_rates['corporate']

        # Default to individual rate
        return self.ewt_rates['individual']

    def _generate_payment_reference(self) -> str:
        """Generate next payment reference sequentially."""
        try:
            # Get existing payment references
            records = self.sheets_helper.get_all_records('Store_Payments')

            if not records:
                next_num = 1
            else:
                # Find the highest number
                max_num = 0
                for record in records:
                    pay_ref = record.get('payment_reference', '')
                    if pay_ref.startswith('PAY-2026-'):
                        try:
                            num = int(pay_ref.split('-')[-1])
                            max_num = max(max_num, num)
                        except (ValueError, IndexError):
                            continue
                next_num = max_num + 1

            return f"PAY-2026-{next_num:03d}"

        except Exception as e:
            print(f"Error generating payment reference: {e}")
            # Fallback to timestamp-based number
            timestamp = datetime.now().strftime('%H%M%S')
            return f"PAY-2026-{timestamp}"

    def get_pending_payments(self, store_number: Optional[str] = None) -> List[Dict]:
        """
        Get pending payments for stores.

        Args:
            store_number: Filter by specific store

        Returns:
            List of pending payment records
        """
        try:
            # Get intercompany bills that are sent but not paid
            billing_records = self.sheets_helper.get_all_records('Intercompany_Billing')

            pending = []
            for record in billing_records:
                if record.get('status') in ['Sent', 'Pending']:
                    if store_number is None or record.get('store_number') == store_number:
                        pending.append(record)

            return pending
        except Exception as e:
            print(f"Error retrieving pending payments: {e}")
            return []

    def get_payment_summary(self, store_number: Optional[str] = None) -> Dict:
        """Get payment summary statistics."""
        try:
            records = self.sheets_helper.get_all_records('Store_Payments')

            # Filter by store if specified
            if store_number:
                records = [r for r in records if r.get('store_number') == store_number]

            summary = {
                'total_payments': len(records),
                'by_store': {},
                'by_payment_method': {},
                'total_gross_amount': 0.0,
                'total_vat_amount': 0.0,
                'total_ewt_amount': 0.0,
                'total_net_payable': 0.0,
                'ewt_rate_distribution': {}
            }

            for record in records:
                # Count by store
                store = record.get('store_number', 'Unknown')
                summary['by_store'][store] = summary['by_store'].get(store, 0) + 1

                # Count by payment method
                method = record.get('payment_method', 'Unknown')
                summary['by_payment_method'][method] = summary['by_payment_method'].get(method, 0) + 1

                # Sum amounts
                try:
                    gross = float(record.get('gross_amount', 0))
                    vat = float(record.get('input_vat', 0))
                    ewt = float(record.get('ewt_amount', 0))
                    net = float(record.get('net_amount_payable', 0))

                    summary['total_gross_amount'] += gross
                    summary['total_vat_amount'] += vat
                    summary['total_ewt_amount'] += ewt
                    summary['total_net_payable'] += net
                except (ValueError, TypeError):
                    pass

                # EWT rate distribution
                ewt_rate = record.get('ewt_rate', 0)
                rate_key = f"{ewt_rate:.2%}"
                summary['ewt_rate_distribution'][rate_key] = summary['ewt_rate_distribution'].get(rate_key, 0) + 1

            return summary
        except Exception as e:
            print(f"Error generating payment summary: {e}")
            return {}


def main():
    """Main function for command-line usage."""
    processor = StorePaymentProcessor()

    if len(sys.argv) < 2:
        print("Usage: python store_payment_processor.py <command> [args...]")
        print("Commands:")
        print("  pay <billing_number> <vendor_name> <vendor_tin> <vendor_address> <item_desc> <quantity> <unit_price> <invoice_date> <voucher_date> <doc_series> <payment_method> [notes]")
        print("  pending [store_number]")
        print("  summary [store_number]")
        return

    command = sys.argv[1].lower()

    if command == 'pay' and len(sys.argv) >= 12:
        billing_number = sys.argv[2]

        payment_data = {
            'vendor_name': sys.argv[3],
            'vendor_tin': sys.argv[4],
            'vendor_address': sys.argv[5],
            'item_description': sys.argv[6],
            'quantity': sys.argv[7],
            'unit_price': sys.argv[8],
            'invoice_date': sys.argv[9],
            'voucher_date': sys.argv[10],
            'document_series_number': sys.argv[11],
            'payment_method': sys.argv[12],
            'notes': ' '.join(sys.argv[13:]) if len(sys.argv) > 13 else ''
        }

        try:
            result = processor.process_store_payment(billing_number, payment_data)
            print(f"Payment {result['payment_reference']} processed:")
            print(f"  Gross Amount: ₱{result['gross_amount']:,.2f}")
            print(f"  Net of VAT: ₱{result['net_of_vat']:,.2f}")
            print(f"  Input VAT: ₱{result['input_vat']:,.2f}")
            print(f"  EWT ({result['ewt_rate']:.1%}): ₱{result['ewt_amount']:,.2f}")
            print(f"  Net Payable: ₱{result['net_amount_payable']:,.2f}")

        except Exception as e:
            print(f"Error processing payment: {e}")

    elif command == 'pending':
        store_number = sys.argv[2] if len(sys.argv) > 2 else None
        pending = processor.get_pending_payments(store_number)

        if pending:
            print(f"Found {len(pending)} pending payments" + (f" for store {store_number}" if store_number else ""))
            for bill in pending:
                print(f"- {bill['billing_number']}: Store {bill['store_number']} - ₱{bill['billing_amount']:,.2f} "
                      f"(Due: {bill['due_date']})")
        else:
            print("No pending payments found")

    elif command == 'summary':
        store_number = sys.argv[2] if len(sys.argv) > 2 else None
        summary = processor.get_payment_summary(store_number)

        store_filter = f" for store {store_number}" if store_number else ""
        print(f"Store Payment Summary{store_filter}:")
        print(f"Total Payments: {summary['total_payments']}")
        print(f"Total Gross Amount: ₱{summary['total_gross_amount']:,.2f}")
        print(f"Total VAT Amount: ₱{summary['total_vat_amount']:,.2f}")
        print(f"Total EWT Amount: ₱{summary['total_ewt_amount']:,.2f}")
        print(f"Total Net Payable: ₱{summary['total_net_payable']:,.2f}")
        print("\nBy Payment Method:")
        for method, count in summary['by_payment_method'].items():
            print(f"  {method}: {count}")
        print("\nEWT Rate Distribution:")
        for rate, count in summary['ewt_rate_distribution'].items():
            print(f"  {rate}: {count}")

    else:
        print("Invalid command or insufficient arguments")


if __name__ == '__main__':
    main()