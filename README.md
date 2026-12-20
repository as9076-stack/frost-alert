# Frost Alert (पाला चेतावनी)

**Winter Hacks (WeMakeDevs × AWS Builder Center)** — A simple, mobile-first web app that warns small potato farmers in the **evening** when radiative frost may damage their crop **tonight**, while there is still time to act (such as light evening irrigation).

> **Important honesty note:** Frost Alert provides a weather-based **risk estimate**, not a guarantee and not an official IMD warning. All numeric thresholds in `backend/config/thresholds.json` are initial hackathon assumptions marked *“to be verified against IMD or ICAR potato advisories.”*

---

## 1. The Problem & Who It Is For

- **Who:** Smallholder potato farmers in frost-prone North Indian plains (MVP configured for 8 towns in **Western Uttar Pradesh**: Agra, Aligarh, Hathras, Etah, Meerut, Muzaffarnagar, Saharanpur, and Bijnor, plus manual latitude/longitude entry).
- **Problem:** Ground frost happens between late night and early morning (~2 AM–6 AM). By the time a farmer sees ice on leaves at sunrise, the damage to potato foliage is already done.
- **When it helps:** Checking in the late afternoon/evening (and automated daily at **4:00 PM IST** via EventBridge) gives the farmer time to act before nightfall.

---

## 2. How It Differs from Meghdoot & IMD Advisories (Honestly)

We do **not** claim Frost Alert is more accurate than IMD or ICAR. It solves a narrower, evening workflow:

| Aspect | Meghdoot / IMD Advisories | Frost Alert (this MVP) |
| --- | --- | --- |
| Geographic focus & cadence | District-level advisories, typically issued twice a week | Town/village coordinates checked daily for tonight |
| Scope | Broad multi-crop, multi-hazard guidance | One question: *is frost likely tonight for my potato crop?* |
| Delivery | Text advisories inside a multi-screen app | Alert only on MEDIUM/HIGH risk, short Hindi text + audio |
| Verification loop | No per-alert morning verification in typical flow | Farmer taps **"Frost happened"** or **"No frost"** next morning |

---

## 3. Architecture

```mermaid
flowchart LR
    U[Farmer Phone / Browser\nPlain HTML/CSS/JS] -->|HTTPS + CORS| APIGW[Amazon API Gateway\nHTTP API]
    APIGW --> LCheck[Lambda: check_risk\n& get_config]
    APIGW --> LAudio[Lambda: generate_audio]
    APIGW --> LFb[Lambda: submit_feedback]
    APIGW --> LHist[Lambda: get_history]
    APIGW --> LSub[Lambda: save_subscription]

    EB[Amazon EventBridge\nDaily 4:00 PM IST\ncron 30 10 * * ? *] --> LDaily[Lambda: daily_check]

    LCheck -->|Hourly forecast| OM[Open-Meteo API\nNo key needed]
    LDaily -->|Hourly forecast| OM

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
- Pure YAML (`template.yaml`) + Python — **zero Node.js dependency** required to build or deploy.
- Directly supports `sam local start-api` (AWS open-source tool) for local testing if cloud deployment is delayed.
- Minimal, auditable per-function IAM policies and AWS Free Tier compatible resources (`PAY_PER_REQUEST` DynamoDB, HTTP API, short-lived S3 audio).

---

## 4. AWS Services Used & Why

| Service | Purpose |
| --- | --- |
| **AWS Lambda** (Python 3.12) | Serverless handlers for `check_risk`, `generate_audio`, `submit_feedback`, `get_history`, `save_subscription`, and `daily_check`. |
| **Amazon API Gateway (HTTP API)** | Low-cost HTTPS endpoint with CORS in front of Lambda. |
| **Amazon DynamoDB** | On-demand tables for `subscriptions`, `alerts` (with `user_id-timestamp-index` GSI), and `feedback`. |
| **Amazon EventBridge** | Triggers `daily_check` every day at **4:00 PM IST** (`cron(30 10 * * ? *)` UTC). |
| **Amazon S3** | Private bucket for Polly MP3 clips with a **2-day lifecycle expiry** rule. |
| **Amazon Polly** | Converts short Hindi alerts to speech (`Kajal` neural voice, automatic fallback to `Aditi` standard; frontend falls back to browser speech synthesis if Polly is unavailable). |
| **Amazon Bedrock + Strands Agents (Optional)** | Off by default (`EnableBedrockRephrase=false`). When enabled, ONLY rephrases fixed Hindi templates into simpler wording — never decides risk level or invents advice. Falls back silently to templates if unavailable or if safety checks fail. |

---

## 5. Repository Structure

```text
config files (single source of truth bundled into Lambda):
  backend/config/thresholds.json   # All numeric thresholds (marked ASSUMPTION)
  backend/config/locations.json    # 8 Western UP towns with lat/lon
  backend/config/crops.json        # Potato active; mustard/wheat placeholders

backend/src/
  config_loader.py                 # JSON config loader
  weather.py                       # Open-Meteo client + demo loader
  risk.py                          # Pure deterministic risk scoring rules
  advice.py                        # Fixed Hindi/English templates + optional Strands/Bedrock
  audio.py                         # Amazon Polly -> S3 presigned URL + fallback
  storage.py                       # DynamoDB + local JSON fallback
  telegram_bot.py                  # Optional Stage 5 Telegram sender
  handlers.py                      # AWS Lambda handlers
  data/demo_frost_night.json       # Clearly labelled DEMO DATA cold night

frontend/                          # Mobile-first static app (S3 / Amplify ready)
  index.html
  styles.css
  app.js

tests/                             # Built-in unittest suite (no extra install needed)
template.yaml                      # AWS SAM stack
local_server.py                    # Local runner using the exact Lambda handlers
```

---

## 6. Run Locally (No AWS Account Required)

```powershell
python local_server.py
```

Open `http://localhost:8000` in your browser.
- Uses `LOCAL_MODE=true`, storing alerts/subscriptions/feedback in `backend/.local_store.json`.
- Live checks call Open-Meteo directly (no API key needed).
- Audio automatically uses the browser's built-in Speech Synthesis (`hi-IN`) when Polly/S3 are not configured.

---

## 7. Run Tests

No third-party test packages needed (uses Python's built-in `unittest`):

```powershell
python -m unittest discover -s tests -v
```

---

## 8. Demo Mode (Always Clearly Labelled)

Click **"डेमो: एक पुरानी ठंडी रात दिखाएं / Demo: replay a past cold night"** on Screen 1 or Screen 2.
- Loads `backend/src/data/demo_frost_night.json` (an illustrative calm, clear, frosty night dropping to **1.1°C around 5:00 AM** with **0.0°C surface soil temperature**).
- Triggers **HIGH** risk, Hindi irrigation advice, and audio playback.
- Displays a prominent **`DEMO DATA`** banner everywhere so real weather and replay data are never confused.

---

## 9. Deploy to AWS

See the one-page step-by-step commands in [DEPLOY_CHECKLIST.md](DEPLOY_CHECKLIST.md).

---

## 10. Limitations & What We Would Do Next

### Current Limitations
- Thresholds in `backend/config/thresholds.json` are **unverified assumptions** pending review against IMD / ICAR-CPRI potato advisories.
- Only **potato** is implemented; Western UP is the only preloaded region (manual lat/lon works anywhere).
- Open-Meteo forecast resolution is grid-based, not an in-field sensor; microclimates (low pockets, riverbeds) can be colder.
- No SMS/IVR or WhatsApp delivery yet for feature-phone users; Telegram is optional.
- No real farmer pilot data yet — we explicitly use clearly labelled `DEMO DATA`.

### Next Steps
1. Validate thresholds and Hindi phrasing with agricultural extension experts (KVK / ICAR-CPRI).
2. Add WhatsApp/IVR voice calls for farmers without smartphones.
3. Expand crop rules (mustard, wheat, vegetables) and growth-stage sensitivity.
4. Use collected **"Frost happened" / "No frost"** morning feedback in DynamoDB to measure precision/recall per village and recalibrate thresholds.
