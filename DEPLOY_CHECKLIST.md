# One-Page Deploy Checklist (Windows PowerShell)

All commands are run from `d:\FrostAlert`. Keep secrets out of git (never commit `.env` or `samconfig.toml`).

---

## Step 1 — Install AWS CLI & SAM CLI (one time)

```powershell
winget install -e --id Amazon.AWSCLI
winget install -e --id Amazon.SAM-CLI
```

Close and reopen your terminal, then verify:

```powershell
aws --version
sam --version
```

---

## Step 2 — Configure AWS Credentials (Free Tier region `ap-south-1` Mumbai)

```powershell
aws configure
```

Enter:
- **AWS Access Key ID**
- **AWS Secret Access Key**
- **Default region name:** `ap-south-1`
- **Default output format:** `json`

Verify identity:

```powershell
aws sts get-caller-identity
```

---

## Step 3 — Run Unit Tests Before Deploying

```powershell
python -m unittest discover -s tests -v
```

---

## Step 4 — Build & Deploy Backend (AWS SAM)

```powershell
sam build
sam deploy --guided
```

Recommended answers during `--guided`:
- Stack Name: `frost-alert`
- AWS Region: `ap-south-1`
- Confirm changes before deploy: `Y`
- Allow SAM CLI IAM role creation: `Y`
- Save arguments to configuration file: `Y`
- Keep `EnableBedrockRephrase=false` first (enable later only after Bedrock model access is granted).
- Leave `TelegramBotToken` and `TelegramChatId` blank unless testing Stage 5.

Copy the `ApiBaseUrl` printed in the stack Outputs (example: `https://abc123.execute-api.ap-south-1.amazonaws.com`).

---

## Step 5 — Point Frontend to API & Host on S3 (or AWS Amplify)

Edit `frontend/index.html` and set your `ApiBaseUrl`:

```js
window.FROST_ALERT_API_BASE = "https://YOUR_API_ID.execute-api.ap-south-1.amazonaws.com";
```

Quick static S3 website hosting (or drag-and-drop `frontend/` in **AWS Amplify Console** for free HTTPS):

```powershell
$BUCKET = "frost-alert-web-<your-unique-suffix>"
aws s3 mb "s3://$BUCKET" --region ap-south-1
aws s3 sync frontend/ "s3://$BUCKET" --delete
aws s3 website "s3://$BUCKET" --index-document index.html
```

> Tip: For mobile phone testing & browser microphone/speech APIs, **AWS Amplify Hosting** gives you instant **HTTPS** (free tier). Connect your GitHub repo and set the publish directory to `frontend`.

---

## Step 6 — Verify Live Endpoints

```powershell
$API = "https://YOUR_API_ID.execute-api.ap-south-1.amazonaws.com"
curl.exe "$API/api/config"
curl.exe -X POST "$API/api/check-risk" -H "Content-Type: application/json" -d '{\"user_id\":\"judge-1\",\"location_id\":\"agra\",\"crop\":\"potato\",\"language\":\"hi\",\"demo\":true,\"include_audio\":true}'
```

Confirm:
- `risk.level` is `"HIGH"` and `risk.is_demo` is `true`
- `audio.provider` is `"amazon_polly"` (or `"browser_speech"` fallback if Polly isn't enabled in your IAM/region)
- Check DynamoDB tables (`frost-alert-alerts`, `frost-alert-feedback`, `frost-alert-subscriptions`) and EventBridge rule (`frost-alert-daily-4pm-ist`) in AWS Console.

---

## Optional — Enable Stage 5 Telegram Bot

```powershell
$env:TELEGRAM_BOT_TOKEN="<from @BotFather>"
$env:TELEGRAM_CHAT_ID="<your chat id>"
python send_demo_telegram.py
```

To enable inside scheduled `daily_check`, redeploy passing `TelegramBotToken` and `TelegramChatId` as SAM parameter overrides.

---

## Fallback If You Cannot Deploy Before Submission

Run the whole app locally with zero AWS credentials:

```powershell
python local_server.py
```

Or run locally with AWS SAM CLI (if Docker is installed):

```powershell
sam build
sam local start-api --port 3000
```

---

## Cleanup After Hackathon (Avoid Any Unexpected Charges)

```powershell
sam delete --stack-name frost-alert
```
