# Frost Alert — Demo Video Script (~2 minutes 40 seconds)

**Target length:** ~2:40 (20s buffer under the 3:00 limit)

*(Honest framing: the video shows the working **local server** plus our **AWS SAM `template.yaml` and `sam build` output**. State clearly that the AWS resources are not deployed yet because AWS account activation was incomplete.)*

---

### 0:00 – 0:20 (20s) · The Problem & User
- **Show:** Mobile-sized browser view of Frost Alert (`पाला चेतावनी`) running on `http://localhost:8000`.
- **Say:**
  > "Every winter, smallholder potato and mustard farmers in North India lose crops to ground frost — not because frost is invisible, but because it hits around 3 to 5 AM when it's too late to act. District advisories come twice a week, so we built **Frost Alert**: a simple evening check that answers one question — *is frost likely tonight for my crop?*"

### 0:20 – 0:55 (35s) · Screen 1: Place Search, Crops & Live Forecast
- **0:20–0:35:** Point out the 8 Western UP towns dropdown, type a town name (e.g., `Kufri` or `Jalandhar`) into the **Open-Meteo place-name search box**, show results with name/state/country, and select one. Briefly mention manual lat/lon entry is also available.
- **0:35–0:45:** Switch the crop dropdown from **Potato** to **Mustard** and point out the visible yellow note: *"to be verified against IMD/ICAR"*. Switch language toggle `हिंदी` ↔ `EN` briefly, then back to Hindi.
- **0:45–0:55:** Tap **"आज रात की जांच करें" (Check tonight)** to show live Open-Meteo data (mentioning automatic 2-attempt retry and friendly error + demo-mode fallback if the API fails).

### 0:55 – 1:35 (40s) · Demo Mode, Hindi Advice, Audio & Feedback
- **0:55–1:10:** Tap **"Demo: replay a past cold night"**. Point straight at the bright **`DEMO DATA`** banner stating *"Saved illustrative cold night, not live weather."* Highlight the red **HIGH** card (`1.1°C` around `5:00 AM`, dew gap, calm wind, clear sky, `0.0°C` surface soil temp) and simple Hindi advice recommending **light evening irrigation**.
- **1:10–1:22:** Tap **"सलाह ऑडियो में सुनें" (Play Audio Alert)** so the viewer hears Hindi audio (served via browser speech synthesis locally; wired for **Amazon Polly** in the SAM template).
- **1:22–1:35:** Scroll to **"Did frost happen?"**, tap **"हाँ, पाला पड़ा" (Frost happened)**, and show the new entry updating live in the **Recent Alerts** history list, along with the *"estimate, not a guarantee"* disclaimer.

### 1:35 – 2:10 (35s) · AWS SAM Template & Honest Local-vs-AWS Explanation
- **Show:** `template.yaml` in your editor + terminal showing **`sam build` → `Build Succeeded`**.
- **Say:**
  > "This demo runs **locally** because our AWS account activation wasn't finished in time, so nothing here is deployed to AWS yet. Our full serverless backend is built in **AWS SAM (`template.yaml`)** and **`sam build` succeeds** across all 7 Python 3.13 Lambda functions: API Gateway HTTP API, DynamoDB tables for subscriptions/alerts/feedback, EventBridge scheduled for 4:00 PM IST daily, a private S3 bucket with 2-day expiry, and Amazon Polly for Hindi audio. Locally, `local_server.py` runs the exact same Lambda handler code with a local JSON file and browser speech fallback. Optional Strands Agents + Bedrock wording simplification is turned off by default and never decides the risk level."

### 2:10 – 2:30 (20s) · Honest Limits & Next Steps
- **Show:** `backend/config/thresholds.json` and `backend/config/advice.json` briefly.
- **Say:**
  > "Frost Alert does not claim to be more accurate than IMD or Meghdoot — it complements them with a daily village-level check and Hindi audio. Right now, our thresholds — including the new **mustard** crop — are unverified assumptions marked *to be verified against IMD/ICAR*, and we haven't piloted with real farmers yet. Our next steps are: deploy with `sam deploy`, validate every threshold with local KVK/ICAR experts, add WhatsApp or IVR voice calls for feature phones, and use morning feedback to calibrate accuracy."

### 2:30 – 2:40 (10s) · Wrap-Up
- **Show:** App card + GitHub repo link.
- **Say:**
  > "That's Frost Alert — simple, honest, and ready before sunset. Thank you!"
