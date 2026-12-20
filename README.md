# Frost Alert (पाला चेतावनी)

**Winter Hacks (WeMakeDevs × AWS Builder Center)** — A simple, mobile-first web app that warns small farmers in the **evening** when radiative frost may damage their crop **tonight**, while there is still time to act (such as light evening irrigation).

> **Deployment status (honest note):** This project currently **runs locally** via `python local_server.py`. It defines an **AWS SAM** serverless stack in [template.yaml](template.yaml) and **`sam build` succeeds** (Python 3.13, all 7 Lambda functions). However, the AWS resources in `template.yaml` (Lambda, API Gateway, DynamoDB, EventBridge, S3, Polly) are **NOT deployed to AWS yet** because AWS account activation was incomplete. **Next step: deploy with `sam deploy`.**

> **Agronomic honesty note:** Frost Alert provides a weather-based **risk estimate**, not a guarantee and not an official IMD warning. All numeric thresholds in `backend/config/thresholds.json` — and every threshold and advice line for the newly added **mustard** crop in `backend/config/advice.json` — are **unverified** hackathon assumptions marked *“to be verified against IMD/ICAR.”*

---

## 1. The Problem & Who It Is For

- **Who:** Smallholder **potato** and **mustard** farmers in frost-prone North Indian plains (preloaded with 8 towns in **Western Uttar Pradesh**: Agra, Aligarh, Hathras, Etah, Meerut, Muzaffarnagar, Saharanpur, and Bijnor, plus **Open-Meteo place-name search** preferring India and **manual latitude/longitude** entry).
- **Problem:** Ground frost happens between late night and early morning (~2 AM–6 AM). By the time a farmer sees frost on leaves at sunrise, the damage is already done.
- **When it helps:** Checking in the late afternoon/evening (and scheduled daily at **4:00 PM IST** in the AWS SAM template) gives the farmer time to act before nightfall.

---

## 2. How It Differs from Meghdoot & IMD Advisories (Honestly)

We do **not** claim Frost Alert is more accurate than IMD or ICAR. It solves a narrower, evening workflow:

| Aspect | Meghdoot / IMD Advisories | Frost Alert (this MVP) |
| --- | --- | --- |
| Geographic focus & cadence | District-level advisories, typically issued twice a week | Town/village coordinates (dropdown, Open-Meteo place search, or manual lat/lon) checked daily for tonight |
| Scope | Broad multi-crop, multi-hazard guidance | One question: *is frost likely tonight for my potato or mustard crop?* |
| Delivery | Text advisories inside a multi-screen app | Alert only on MEDIUM/HIGH risk, short Hindi text + audio |
| Verification loop | No per-alert morning verification in typical flow | Farmer taps **"Frost happened"** or **"No frost"** next morning |

---

## 3. What Runs Locally vs. What AWS SAM Defines

The backend uses **AWS SAM** ([template.yaml](template.yaml)), and `sam build` succeeds locally. Because AWS account activation was incomplete, none of the AWS resources below are deployed yet:

| AWS Service in `template.yaml` | Deployed? | Role in SAM Template | What `local_server.py` Does Instead |
| --- | --- | --- | --- |
| **AWS Lambda** (Python 3.13) | No | Runs `get_config`, `check_risk`, `generate_audio`, `submit_feedback`, `get_history`, `save_subscription`, and `daily_check`. | Calls the **exact same Python handler functions** in `backend/src/handlers.py` directly in-process. |
| **Amazon API Gateway (HTTP API)** | No | Public HTTPS endpoints + CORS in front of Lambda. | Python's built-in `ThreadingHTTPServer` serves `/api/*` and the static `frontend/` files on `http://localhost:8000`. |
| **Amazon DynamoDB** | No | On-demand tables `subscriptions`, `alerts` (with `user_id-timestamp-index` GSI), and `feedback`. | Stores records in a local JSON file (`backend/.local_store.json`) when `LOCAL_MODE=true`. |
| **Amazon EventBridge** | No | Scheduled rule running `daily_check` daily at **4:00 PM IST** (`cron(30 10 * * ? *)` UTC). | Exposed locally as a manual `POST /api/daily-check` endpoint for testing. |
| **Amazon S3** | No | Private bucket storing generated MP3 clips with a **2-day lifecycle expiry**. | Not used in local mode; no MP3 files are uploaded. |
| **Amazon Polly** | No | Hindi voice synthesis (`Kajal` neural, fallback to `Aditi` standard). | Returns `fallback: "browser_speech"` so the frontend speaks using the browser's built-in Web Speech API (`hi-IN`). |
| **Amazon Bedrock + Strands Agents** *(optional)* | No | Off by default (`EnableBedrockRephrase=false`). When enabled, only rephrases fixed Hindi templates. | Skipped silently; fixed templates from `backend/config/advice.json` are always used. |

**Next step: deploy with `sam deploy`** (once AWS account activation is complete). See [DEPLOY_CHECKLIST.md](DEPLOY_CHECKLIST.md).

---

## 4. Architecture Diagram (Target AWS SAM Design)

```mermaid
flowchart LR
    U[Farmer Phone / Browser\nPlain HTML/CSS/JS] -->|HTTPS + CORS| APIGW[Amazon API Gateway\nHTTP API]
    U -. Place-name search .-> GEO[Open-Meteo\nGeocoding API]
    APIGW --> LCheck[Lambda: check_risk\n& get_config]
    APIGW --> LAudio[Lambda: generate_audio]
    APIGW --> LFb[Lambda: submit_feedback]
    APIGW --> LHist[Lambda: get_history]
    APIGW --> LSub[Lambda: save_subscription]

    EB[Amazon EventBridge\nDaily 4:00 PM IST\ncron 30 10 * * ? *] --> LDaily[Lambda: daily_check]

    LCheck -->|Hourly forecast + retry| OM[Open-Meteo API\nNo key needed]
    LDaily -->|Hourly forecast + retry| OM

    LCheck --> DDBAlerts[(DynamoDB: alerts)]
    LDaily --> DDBAlerts
    LDaily --> DDBSubs[(DynamoDB: subscriptions)]
    LSub --> DDBSubs
    LFb --> DDBFb[(DynamoDB: feedback)]
    LHist --> DDBAlerts
    LHist --> DDBFb

    LAudio --> Polly[Amazon Polly\nHindi: Kajal neural\nfallback: Aditi]
    LDaily --> Polly
    Polly --> S3[(S3 Audio Bucket\n2-day expiry,\npresigned URL)]

    LCheck -. Optional wording only .-> Bedrock[Amazon Bedrock\nvia Strands Agents]
    LDaily -. Optional alert .-> TG[Telegram Bot\nMEDIUM/HIGH only]
```

### Why AWS SAM (not CDK)?
- Pure YAML (`template.yaml`) + Python — **zero Node.js dependency** required.
- `sam build` runs cleanly on Windows with Python 3.13.
- Minimal per-function IAM policies and Free Tier compatible resources.

---

## 5. New Features & Reliability Improvements

- **Open-Meteo Place-Name Search:** Search any town/village by name on Screen 1 using `https://geocoding-api.open-meteo.com/v1/search`. Prefers India (`countryCode=IN`), shows name/state/country, and handles empty results, network errors, and slow responses (7s timeout). Existing Western UP dropdown and manual lat/lon entry remain available.
- **Second Crop — Mustard (`mustard`):** Added alongside **Potato (`potato`)** with its own thresholds (`backend/config/thresholds.json`) and Hindi/English advice templates (`backend/config/advice.json`). **All mustard thresholds and advice lines are unverified** and explicitly marked *“to be verified against IMD/ICAR”* both in config files and visibly in the app UI. (`wheat` remains a disabled placeholder.)
- **Forecast Retry & Recovery:** Live Open-Meteo calls retry transient failures (2 attempts). If a live request still fails (e.g., HTTP 502), the UI shows a friendly error with a **“Try again”** button and a direct pointer to **Demo mode**.
- **Optional Telegram Alerts:** If `TELEGRAM_BOT_TOKEN` is empty or `"none"`, Telegram sending is skipped silently with no errors.

---

## 6. Run Locally (No AWS Account Required)

```powershell
python local_server.py
```

Open `http://localhost:8000` in your browser.
- Uses `LOCAL_MODE=true` with JSON storage at `backend/.local_store.json`.
- Live forecast and place-name search call Open-Meteo (no API key needed).
- Audio uses browser Speech Synthesis (`hi-IN`) in place of Amazon Polly.

---

## 7. Run Tests & SAM Build

```powershell
python -m unittest discover -s tests -v
sam build
```

---

## 8. Demo Mode (Always Clearly Labelled)

Click **"डेमो: एक पुरानी ठंडी रात दिखाएं / Demo: replay a past cold night"** on Screen 1 or Screen 2.
- Loads `backend/src/data/demo_frost_night.json` (drops to **1.1°C around 5:00 AM** with **0.0°C surface soil temperature**).
- Displays a prominent **`DEMO DATA`** banner stating plainly that it is a **saved illustrative cold night, not live weather**.

---

## 9. Limitations & Next Steps

### Current Limitations
- **Not deployed on AWS yet** — runs locally only; AWS account activation was incomplete.
- All numeric thresholds for **potato** and **mustard** — and all mustard advice lines — are **unverified assumptions** pending review against IMD/ICAR advisories.
- Open-Meteo forecast resolution is grid-based, not an in-field sensor; microclimates can be colder.
- No SMS/IVR or WhatsApp delivery yet for feature-phone users; Telegram is optional.
- No real farmer pilot data yet — demo mode uses clearly labelled `DEMO DATA`.

### Next Steps
1. **Deploy with `sam deploy`** once AWS account activation finishes, and host `frontend/` on AWS Amplify (HTTPS) or S3.
2. Verify potato and mustard thresholds and Hindi advice lines against IMD / ICAR-CPRI / local KVK advisories.
3. Add WhatsApp/IVR voice calls for farmers without smartphones.
4. Use collected **"Frost happened" / "No frost"** feedback to measure precision/recall per village and recalibrate thresholds.
