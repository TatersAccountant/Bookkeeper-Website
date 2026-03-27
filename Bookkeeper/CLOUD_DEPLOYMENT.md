# Cloud Automation Setup Guide

## Overview
Deploy your bookkeeping automation to Google Cloud Functions so it runs automatically even when your device is turned off.

## Prerequisites

### 1. Google Cloud Account
- Create a Google Cloud account (if you don't have one)
- Enable billing (required for Cloud Functions)

### 2. Google Cloud SDK
Install Google Cloud SDK:
```bash
# Download and install from: https://cloud.google.com/sdk/docs/install
# Then initialize:
gcloud init
```

### 3. Enable Required APIs
```bash
gcloud services enable cloudfunctions.googleapis.com
gcloud services enable cloudscheduler.googleapis.com
gcloud services enable cloudbuild.googleapis.com
```

### 4. Create a Service Account
```bash
# Create service account
gcloud iam service-accounts create taters-automation \
    --description="Service account for Taters bookkeeping automation" \
    --display-name="Taters Automation"

# Grant necessary permissions
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:taters-automation@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/cloudfunctions.invoker"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:taters-automation@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/datastore.user"
```

### 5. Google Sheets API Access
Your service account needs access to your Google Sheets. Share your spreadsheet with:
```
taters-automation@YOUR_PROJECT_ID.iam.gserviceaccount.com
```
Give it "Editor" access.

## Deployment Steps

### 1. Prepare Your Code
Make sure all tool files are in the deployment directory:
- `cloud_function.py` (main function)
- `tools/` directory with all Python files
- `cloud_requirements.txt`

### 2. Set Environment Variables
Create environment variables for your Cloud Function:
```bash
# Set your Google Sheets ID
GOOGLE_SHEETS_ID=your_spreadsheet_id_here
```

### 3. Deploy the Function
```bash
gcloud functions deploy taters-batch-processor \
    --runtime python312 \
    --trigger-http \
    --allow-unauthenticated \
    --service-account taters-automation@YOUR_PROJECT_ID.iam.gserviceaccount.com \
    --set-env-vars GOOGLE_SHEETS_ID=your_spreadsheet_id_here \
    --source . \
    --entry-point process_batch_http
```

### 4. Test the Function
```bash
# Get the function URL
gcloud functions describe taters-batch-processor --format="value(httpsTrigger.url)"

# Test with curl
curl -X POST https://YOUR_REGION-YOUR_PROJECT_ID.cloudfunctions.net/taters-batch-processor
```

## Scheduling (Cloud Scheduler)

### 1. Create a Schedule
```bash
# For hourly processing
gcloud scheduler jobs create http taters-hourly-processor \
    --schedule "0 * * * *" \
    --uri "https://YOUR_REGION-YOUR_PROJECT_ID.cloudfunctions.net/taters-batch-processor" \
    --http-method POST \
    --oidc-service-account-email taters-automation@YOUR_PROJECT_ID.iam.gserviceaccount.com

# For daily processing (9 AM)
gcloud scheduler jobs create http taters-daily-processor \
    --schedule "0 9 * * *" \
    --uri "https://YOUR_REGION-YOUR_PROJECT_ID.cloudfunctions.net/taters-batch-processor" \
    --http-method POST \
    --oidc-service-account-email taters-automation@YOUR_PROJECT_ID.iam.gserviceaccount.com
```

### 2. Custom Schedules
```bash
# Every 2 hours
--schedule "0 */2 * * *"

# Every weekday at 9 AM
--schedule "0 9 * * 1-5"

# Every 30 minutes
--schedule "*/30 * * * *"
```

## Monitoring & Logs

### View Function Logs
```bash
gcloud functions logs read taters-batch-processor --limit 50
```

### View Scheduler Job Status
```bash
gcloud scheduler jobs list
gcloud scheduler jobs describe taters-hourly-processor
```

### Check Execution History
```bash
gcloud logging read "resource.type=cloud_function AND resource.labels.function_name=taters-batch-processor" --limit 10
```

## Cost Estimation

### Free Tier
- 2 million invocations/month
- 400,000 GB-seconds compute time/month
- 5 GB outbound network/month

### Paid Usage (approximate)
- $0.0000004 per invocation (after free tier)
- $0.0000025 per GB-second (after free tier)
- Cloud Scheduler: $0.10 per job per month

For hourly processing: ~$0.50-2/month depending on usage.

## Troubleshooting

### Function Deployment Issues
```bash
# Check deployment status
gcloud functions describe taters-batch-processor

# View build logs
gcloud builds list --filter "source.repo_source.repo_name=taters-batch-processor"
```

### Authentication Issues
- Verify service account has correct permissions
- Check that spreadsheet is shared with service account
- Ensure GOOGLE_SHEETS_ID is correct

### Runtime Errors
- Check Cloud Function logs for Python errors
- Verify all dependencies are in cloud_requirements.txt
- Test locally first with `python cloud_function.py`

### Scheduler Issues
```bash
# Check job status
gcloud scheduler jobs run taters-hourly-processor --test

# View scheduler logs
gcloud logging read "resource.type=cloud_scheduler_job" --filter "resource.labels.job_id=taters-hourly-processor"
```

## Local Testing

Before deploying, test locally:
```bash
python cloud_function.py
```

This will run the same logic using your local credentials.

## Security Notes

- The function allows unauthenticated access for simplicity
- In production, consider adding authentication
- Service account has minimal required permissions
- Logs may contain sensitive data - monitor accordingly

## Backup and Recovery

- Cloud Functions are automatically versioned
- Previous deployments can be restored
- Logs are retained for 30 days by default
- Consider exporting important logs to BigQuery for longer retention