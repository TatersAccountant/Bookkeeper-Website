# Automated Batch Processing Workflow

## Objective
Automatically process approved invoices through intercompany billing and store payments on a scheduled basis, even when the user is offline.

## Required Inputs
- Google Sheets spreadsheet with Invoice_Intake, GRPO_Tracking, Intercompany_Billing, and Store_Payments tabs
- Environment variables: GOOGLE_SHEETS_ID
- Google OAuth credentials (credentials.json, token.json)
- Schedule preference (hourly/daily)

## Tools Used
- `tools/automated_processor.py` - Main automation script using APScheduler
- `tools/batch_workflow.py` - Core batch processing logic
- `tools/intercompany_billing.py` - Bill creation and markup calculations
- `tools/store_payment_processor.py` - Payment processing with tax calculations
- `tools/google_sheets_helper.py` - Google Sheets API operations

## Expected Outputs
- Automatic processing of approved invoices
- Updated Intercompany_Billing and Store_Payments tabs
- Log file (automation.log) with processing results
- No user interaction required once started

## Processing Steps

### 1. Environment Setup
- Load environment variables from .env
- Initialize Google Sheets connection
- Set up logging to file and console

### 2. Schedule Configuration
- **Hourly Mode**: Process every N hours (default: 1)
- **Daily Mode**: Process once per day at specified time (default: 9:00 AM)
- **Once Mode**: Single run for testing

### 3. Batch Processing Logic
- Query Invoice_Intake tab for approved invoices (grpo_status == 'Approved')
- Skip if no approved invoices found
- For each approved invoice:
  - Parse ship_to field to identify TEI entities
  - Create intercompany bill (with/without markup based on entity)
  - Mark bill as sent
  - Process store payment
- Log all results and errors

### 4. Error Handling
- Continue processing despite individual invoice errors
- Log all errors for review
- Prevent overlapping runs with max_instances=1

## Edge Cases & Constraints

### No Data to Process
- Script checks for approved invoices before processing
- Logs "No approved invoices to process" and skips run
- No unnecessary API calls or sheet updates

### TEI Invoice Handling
- Identifies TEI entities from ship_to field (first segment before |)
- Applies no markup for TEI invoices
- Still creates bills and processes payments

### Offline Operation
- Runs on local machine regardless of user presence
- Requires internet for Google Sheets API calls
- Uses local Python environment and credentials

### Scheduling Reliability
- Uses APScheduler for robust scheduling
- Handles system sleep/resume gracefully
- Logs all processing attempts

## Windows Task Scheduler Setup

### For Hourly Processing:
```
schtasks /create /tn "TatersAutoProcessing" /tr "python c:\path\to\automated_processor.py hourly" /sc hourly /mo 1 /rl highest
```

### For Daily Processing (9 AM):
```
schtasks /create /tn "TatersAutoProcessing" /tr "python c:\path\to\automated_processor.py daily 9 0" /sc daily /st 09:00 /rl highest
```

### Task Scheduler Options:
- **Run with highest privileges**: Ensures access to credentials
- **Run whether user is logged on or not**: Enables offline operation
- **Do not store password**: Use system account if possible
- **Configure for Windows version**: Adapt paths as needed

## Monitoring & Maintenance

### Log File
- Location: automation.log in script directory
- Contains: timestamps, processing results, errors
- Rotate logs periodically to prevent disk space issues

### Health Checks
- Monitor log file for processing activity
- Check Google Sheets for updated records
- Verify no overlapping processes

### Troubleshooting
- **No processing**: Check log file for errors
- **Google API errors**: Verify credentials and internet connection
- **Permission issues**: Ensure script has access to credentials
- **Task Scheduler failures**: Check event logs, verify Python path

## Testing
- Use `once` mode for manual testing
- Verify log output and sheet updates
- Test with sample approved invoices
- Confirm TEI handling works correctly

## Security Considerations
- Credentials stored securely (not in code)
- Log files may contain sensitive invoice data
- Consider log rotation and secure storage
- Task Scheduler runs with appropriate permissions only