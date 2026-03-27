#!/usr/bin/env python3
"""
Taters Automated Workflow Processor
Runs batch processing on a schedule (hourly/daily) even when offline.
"""

import os
import sys
import logging
from datetime import datetime
from typing import Optional
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
import time

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.batch_workflow import BatchWorkflowProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('automation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class AutomatedProcessor:
    """Handles automated batch processing on a schedule."""

    def __init__(self, interval_hours: int = 1):
        """
        Initialize the automated processor.

        Args:
            interval_hours: Hours between processing runs (default: 1)
        """
        self.interval_hours = interval_hours
        self.scheduler = BlockingScheduler()
        self.batch_processor = BatchWorkflowProcessor()
        self.last_run: Optional[datetime] = None

    def process_batch(self):
        """Run the batch processing workflow."""
        try:
            logger.info("Starting automated batch processing...")

            # Check if there are approved invoices to process
            intake_records = self.batch_processor.sheets_helper.get_all_records('Invoice_Intake')
            approved_invoices = [
                record for record in intake_records
                if str(record.get('grpo_status', '')).lower() == 'approved'
            ]

            if not approved_invoices:
                logger.info("No approved invoices to process. Skipping batch run.")
                return

            logger.info(f"Found {len(approved_invoices)} approved invoices for processing")

            # Run the batch processing
            results = self.batch_processor.process_approved_invoices()

            # Log results
            logger.info(f"Batch processing complete:")
            logger.info(f"  Approved invoices: {results['total_approved']}")
            logger.info(f"  Bills created: {results['bills_created']}")
            logger.info(f"  Payments processed: {results['payments_processed']}")

            if results.get('tei_bills_created'):
                logger.info(f"  TEI bills created: {results['tei_bills_created']}")

            if results['errors']:
                logger.error(f"  Errors encountered: {len(results['errors'])}")
                for error in results['errors']:
                    logger.error(f"    - {error}")

            self.last_run = datetime.now()

        except Exception as e:
            logger.error(f"Error in automated batch processing: {e}")
            # Continue running despite errors

    def start_hourly(self):
        """Start processing every hour."""
        logger.info(f"Starting automated processor - running every {self.interval_hours} hour(s)")

        # Add job to run every N hours
        self.scheduler.add_job(
            self.process_batch,
            trigger=IntervalTrigger(hours=self.interval_hours),
            id='batch_processing',
            name='Batch Workflow Processing',
            max_instances=1  # Prevent overlapping runs
        )

        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Automated processor stopped")
            self.scheduler.shutdown()

    def start_daily(self, hour: int = 9, minute: int = 0):
        """
        Start processing daily at specified time.

        Args:
            hour: Hour of day (0-23, default: 9 AM)
            minute: Minute of hour (0-59, default: 0)
        """
        logger.info(f"Starting automated processor - running daily at {hour:02d}:{minute:02d}")

        # Add job to run daily at specified time
        self.scheduler.add_job(
            self.process_batch,
            trigger=CronTrigger(hour=hour, minute=minute),
            id='batch_processing',
            name='Daily Batch Workflow Processing',
            max_instances=1
        )

        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Automated processor stopped")
            self.scheduler.shutdown()

    def run_once(self):
        """Run processing once and exit (for testing)."""
        logger.info("Running automated processor once...")
        self.process_batch()
        logger.info("One-time run complete")

def main():
    """Main function for automated processing."""
    if len(sys.argv) < 2:
        print("Usage: python automated_processor.py <mode> [options]")
        print("Modes:")
        print("  hourly [hours]    - Run every N hours (default: 1)")
        print("  daily [hour] [min] - Run daily at HH:MM (default: 09:00)")
        print("  once              - Run once and exit")
        return

    mode = sys.argv[1].lower()

    try:
        if mode == 'hourly':
            hours = int(sys.argv[2]) if len(sys.argv) > 2 else 1
            processor = AutomatedProcessor(interval_hours=hours)
            processor.start_hourly()

        elif mode == 'daily':
            hour = int(sys.argv[2]) if len(sys.argv) > 2 else 9
            minute = int(sys.argv[3]) if len(sys.argv) > 3 else 0
            processor = AutomatedProcessor()
            processor.start_daily(hour=hour, minute=minute)

        elif mode == 'once':
            processor = AutomatedProcessor()
            processor.run_once()

        else:
            print("Invalid mode")

    except KeyboardInterrupt:
        print("\nAutomated processor stopped by user")
    except Exception as e:
        print(f"Error starting automated processor: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()