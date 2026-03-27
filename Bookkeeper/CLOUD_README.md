# Taters Bookkeeping - Cloud Automation

Your bookkeeping system can now run **24/7 in the cloud**, even when your device is completely powered off!

## Quick Start

### 1. Initial Setup (5 minutes)
```bash
# Get your Google Sheets ID
python setup_cloud.py

# This will extract your Sheets ID and prepare the environment
```

### 2. Deploy to Cloud (10 minutes)
```bash
# Run the automated deployment
python deploy_cloud.py
```

That's it! Your automation will run automatically according to your chosen schedule.

## What Happens in the Cloud

- ✅ **Always Available**: Runs even when your computer is off
- ✅ **Automatic Scheduling**: Processes invoices hourly or daily
- ✅ **Same Logic**: Uses all your existing business rules
- ✅ **Secure**: Google Cloud's enterprise security
- ✅ **Cost Effective**: ~$0.50/month for hourly processing

## Files Overview

| File | Purpose |
|------|---------|
| `setup_cloud.py` | Extract Sheets ID and initial setup |
| `deploy_cloud.py` | Automated cloud deployment |
| `cloud_function.py` | Main processing logic for cloud |
| `cloud_requirements.txt` | Cloud-specific dependencies |
| `CLOUD_DEPLOYMENT.md` | Detailed deployment guide |
| `workflows/CLOUD_AUTOMATION.md` | Complete workflow documentation |

## Cost Breakdown

- **Free Tier**: 2M executions/month (covers most businesses)
- **Hourly Processing**: ~$0.50/month
- **Daily Processing**: ~$0.15/month
- **No Setup Fees**: Pay only for what you use

## Monitoring Your Automation

After deployment, monitor at:
- **Google Cloud Console**: https://console.cloud.google.com/functions
- **Function Logs**: View execution history and results
- **Scheduler Status**: See when jobs run and their success

## Need Help?

1. **Check the logs** in Google Cloud Console
2. **Read** `CLOUD_DEPLOYMENT.md` for detailed troubleshooting
3. **Test locally** first with `python cloud_function.py`

## Security

- Your data stays in Google Sheets (you control access)
- Service account has minimal permissions
- All communication is encrypted
- No sensitive data stored in the cloud function

---

**Ready to go cloud-native?** Run `python setup_cloud.py` and follow the prompts!