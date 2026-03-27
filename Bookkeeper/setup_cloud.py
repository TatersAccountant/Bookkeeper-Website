#!/usr/bin/env python3
"""
Quick Cloud Setup Script
Gets your Google Sheets ID and prepares for deployment.
"""

import os
import re

def get_sheets_id():
    """Extract Google Sheets ID from a sharing URL."""
    print("Enter your Google Sheets sharing URL:")
    print("Example: https://docs.google.com/spreadsheets/d/1ABC123.../edit?usp=sharing")
    print()

    url = input("URL: ").strip()

    # Extract ID from URL
    match = re.search(r'/spreadsheets/d/([a-zA-Z0-9-_]+)', url)
    if match:
        sheets_id = match.group(1)
        print(f"✓ Extracted Sheets ID: {sheets_id}")
        return sheets_id
    else:
        print("✗ Could not extract Sheets ID from URL")
        print("Make sure you're using the sharing URL that looks like:")
        print("https://docs.google.com/spreadsheets/d/YOUR_ID_HERE/edit?usp=sharing")
        return None

def setup_env(sheets_id):
    """Set up environment variables."""
    env_file = '.env'
    env_content = f"GOOGLE_SHEETS_ID={sheets_id}\n"

    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            existing = f.read()

        if 'GOOGLE_SHEETS_ID' in existing:
            # Update existing
            updated = re.sub(r'GOOGLE_SHEETS_ID=.*', f'GOOGLE_SHEETS_ID={sheets_id}', existing)
            with open(env_file, 'w') as f:
                f.write(updated)
        else:
            # Append
            with open(env_file, 'a') as f:
                f.write(env_content)
    else:
        with open(env_file, 'w') as f:
            f.write(env_content)

    print(f"✓ Updated {env_file} with Sheets ID")

    # Also set environment variable for current session
    os.environ['GOOGLE_SHEETS_ID'] = sheets_id
    print("✓ Environment variable set for current session")

def main():
    """Main setup function."""
    print("🚀 Quick Cloud Setup for Taters Bookkeeping")
    print("=" * 50)
    print()

    sheets_id = get_sheets_id()
    if not sheets_id:
        return

    setup_env(sheets_id)

    print()
    print("✓ Setup complete!")
    print()
    print("Next steps:")
    print("1. Share your Google Sheet with the service account (after creating it)")
    print("2. Run: python deploy_cloud.py")
    print()
    print("The service account email will be shown during deployment.")
    print("Share your sheet with that email address (Editor access).")

if __name__ == '__main__':
    main()