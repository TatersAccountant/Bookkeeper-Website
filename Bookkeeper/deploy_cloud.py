#!/usr/bin/env python3
"""
Cloud Deployment Helper Script
Assists with deploying the bookkeeping automation to Google Cloud Functions.
"""

import os
import sys
import subprocess
import json
from pathlib import Path

class CloudDeployer:
    """Helper class for cloud deployment."""

    def __init__(self):
        self.project_root = Path(__file__).parent
        self.check_requirements()

    def check_requirements(self):
        """Check if required tools are installed."""
        try:
            subprocess.run(['gcloud', '--version'], capture_output=True, check=True)
            print("✓ Google Cloud SDK found")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("✗ Google Cloud SDK not found. Please install from: https://cloud.google.com/sdk/docs/install")
            sys.exit(1)

        # Check if authenticated
        try:
            result = subprocess.run(['gcloud', 'auth', 'list'], capture_output=True, text=True)
            if 'ACTIVE' in result.stdout:
                print("✓ Google Cloud authentication found")
            else:
                print("⚠ No active Google Cloud authentication. Run: gcloud auth login")
        except subprocess.CalledProcessError:
            print("⚠ Could not check authentication status")

    def get_project_info(self):
        """Get current project information."""
        try:
            result = subprocess.run(['gcloud', 'config', 'get-value', 'project'],
                                  capture_output=True, text=True, check=True)
            project_id = result.stdout.strip()
            print(f"✓ Current project: {project_id}")

            result = subprocess.run(['gcloud', 'config', 'get-value', 'region'],
                                  capture_output=True, text=True)
            region = result.stdout.strip() or 'us-central1'
            print(f"✓ Current region: {region}")

            return project_id, region
        except subprocess.CalledProcessError:
            print("✗ Could not get project information. Run: gcloud config set project YOUR_PROJECT_ID")
            sys.exit(1)

    def enable_apis(self):
        """Enable required Google Cloud APIs."""
        apis = [
            'cloudfunctions.googleapis.com',
            'cloudscheduler.googleapis.com',
            'cloudbuild.googleapis.com'
        ]

        for api in apis:
            print(f"Enabling {api}...")
            try:
                subprocess.run(['gcloud', 'services', 'enable', api], check=True)
                print(f"✓ {api} enabled")
            except subprocess.CalledProcessError as e:
                print(f"✗ Failed to enable {api}: {e}")

    def create_service_account(self, project_id):
        """Create and configure service account."""
        service_account = f"taters-automation@{project_id}.iam.gserviceaccount.com"

        print(f"Creating service account: {service_account}")
        try:
            subprocess.run([
                'gcloud', 'iam', 'service-accounts', 'create', 'taters-automation',
                '--description=Service account for Taters bookkeeping automation',
                '--display-name=Taters Automation'
            ], check=True)
            print("✓ Service account created")
        except subprocess.CalledProcessError as e:
            if 'already exists' in str(e):
                print("✓ Service account already exists")
            else:
                print(f"✗ Failed to create service account: {e}")
                return None

        # Grant permissions
        permissions = [
            'roles/cloudfunctions.invoker',
            'roles/datastore.user'
        ]

        for role in permissions:
            try:
                subprocess.run([
                    'gcloud', 'projects', 'add-iam-policy-binding', project_id,
                    f'--member=serviceAccount:{service_account}',
                    f'--role={role}'
                ], check=True)
                print(f"✓ Granted {role}")
            except subprocess.CalledProcessError as e:
                print(f"⚠ Failed to grant {role}: {e}")

        return service_account

    def deploy_function(self, project_id, region, service_account):
        """Deploy the Cloud Function."""
        sheets_id = os.getenv('GOOGLE_SHEETS_ID')
        if not sheets_id:
            print("✗ GOOGLE_SHEETS_ID environment variable not set")
            print("Please set it with: export GOOGLE_SHEETS_ID=your_spreadsheet_id")
            return None

        function_name = 'taters-batch-processor'

        print(f"Deploying Cloud Function: {function_name}")
        try:
            cmd = [
                'gcloud', 'functions', 'deploy', function_name,
                '--runtime', 'python312',
                '--trigger-http',
                '--allow-unauthenticated',
                f'--service-account={service_account}',
                f'--set-env-vars=GOOGLE_SHEETS_ID={sheets_id}',
                '--source', str(self.project_root),
                '--entry-point', 'process_batch_http',
                '--region', region
            ]

            subprocess.run(cmd, check=True)
            print("✓ Cloud Function deployed successfully")

            # Get function URL
            result = subprocess.run([
                'gcloud', 'functions', 'describe', function_name,
                '--region', region,
                '--format=value(httpsTrigger.url)'
            ], capture_output=True, text=True, check=True)

            function_url = result.stdout.strip()
            print(f"✓ Function URL: {function_url}")
            return function_url

        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to deploy function: {e}")
            return None

    def create_scheduler(self, function_url, service_account, schedule_type='hourly'):
        """Create Cloud Scheduler job."""
        if schedule_type == 'hourly':
            schedule = '0 * * * *'  # Every hour
            job_name = 'taters-hourly-processor'
        elif schedule_type == 'daily':
            schedule = '0 9 * * *'  # 9 AM daily
            job_name = 'taters-daily-processor'
        else:
            print(f"✗ Unknown schedule type: {schedule_type}")
            return

        print(f"Creating scheduler job: {job_name} ({schedule_type})")

        try:
            cmd = [
                'gcloud', 'scheduler', 'jobs', 'create', 'http', job_name,
                f'--schedule={schedule}',
                f'--uri={function_url}',
                '--http-method', 'POST',
                f'--oidc-service-account-email={service_account}'
            ]

            subprocess.run(cmd, check=True)
            print(f"✓ Scheduler job created: {job_name}")
            return job_name

        except subprocess.CalledProcessError as e:
            if 'already exists' in str(e):
                print(f"✓ Scheduler job {job_name} already exists")
                return job_name
            else:
                print(f"✗ Failed to create scheduler job: {e}")
                return None

    def test_function(self, function_url):
        """Test the deployed function."""
        print("Testing deployed function...")
        try:
            import requests
            response = requests.post(function_url)
            if response.status_code == 200:
                result = response.json()
                print("✓ Function test successful")
                print(f"  Processed {result.get('total_approved', 0)} approved invoices")
                print(f"  Created {result.get('bills_created', 0)} bills")
                print(f"  Processed {result.get('payments_processed', 0)} payments")
                return True
            else:
                print(f"✗ Function test failed with status {response.status_code}")
                print(f"  Response: {response.text}")
                return False
        except ImportError:
            print("⚠ requests library not available for testing")
            print(f"Test manually with: curl -X POST {function_url}")
            return True
        except Exception as e:
            print(f"✗ Function test error: {e}")
            return False

def main():
    """Main deployment function."""
    print("🚀 Taters Bookkeeping Cloud Deployment")
    print("=" * 50)

    deployer = CloudDeployer()

    # Get project info
    project_id, region = deployer.get_project_info()

    # Confirm deployment
    print("\nThis will deploy your bookkeeping automation to Google Cloud.")
    confirm = input("Continue? (y/N): ").lower().strip()
    if confirm not in ['y', 'yes']:
        print("Deployment cancelled.")
        return

    # Enable APIs
    print("\n1. Enabling required APIs...")
    deployer.enable_apis()

    # Create service account
    print("\n2. Creating service account...")
    service_account = deployer.create_service_account(project_id)
    if not service_account:
        return

    # Deploy function
    print("\n3. Deploying Cloud Function...")
    function_url = deployer.deploy_function(project_id, region, service_account)
    if not function_url:
        return

    # Create scheduler
    print("\n4. Setting up scheduler...")
    schedule_choice = input("Choose schedule - hourly (h) or daily (d): ").lower().strip()
    if schedule_choice.startswith('d'):
        schedule_type = 'daily'
    else:
        schedule_type = 'hourly'

    job_name = deployer.create_scheduler(function_url, service_account, schedule_type)

    # Test function
    print("\n5. Testing deployment...")
    deployer.test_function(function_url)

    print("\n" + "=" * 50)
    print("🎉 Deployment complete!")
    print(f"Function URL: {function_url}")
    print(f"Scheduler Job: {job_name}")
    print("\nYour automation will now run automatically according to the schedule.")
    print("Monitor at: https://console.cloud.google.com/functions")

if __name__ == '__main__':
    main()