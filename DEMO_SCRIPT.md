# Frost Alert — 3-Minute Demo Video Script

**Target length:** ~2:35 (25s buffer under the 3:00 limit)

---

### 0:00 – 0:20 (20s) · The Problem & User
- **Show:** Title slide or mobile view of Frost Alert (`पाला चेतावनी`).
- **Say:**
  > "Every winter, smallholder potato farmers in North India lose crops to ground frost — not because frost is invisible, but because it hits around 3 to 5 AM when it's too late to act. District advisories come twice a week, so we built **Frost Alert**: a simple evening check that answers one question — *is frost likely tonight for my potato crop?*"

### 0:20 – 1:20 (60s) · Live App Demo (Including Demo Mode)
- **0:20–0:35:** Show Screen 1 on phone-sized viewport. Point out the 8 Western UP towns, manual lat/lon toggle, potato crop, and Hindi/English toggle. Tap **"आज रात की जांच करें" (Check tonight)** to show live Open-Meteo data.
- **0:35–0:55:** Tap **"Demo: replay a past cold night"**. Point out the bright **`DEMO DATA`** banner so judges immediately see honesty between live data and replay data. Highlight the red **HIGH** risk card (`1.1°C` around `5:00 AM`, dew gap, calm wind, clear sky, `0.0°C` surface soil temp) and simple Hindi advice recommending **light evening irrigation**.
- **0:55–1:08:** Tap **"सलाह ऑडियो में सुनें" (Play Audio Alert)** so the viewer hears the Hindi voice alert (Amazon Polly `Kajal` when deployed, or browser speech fallback locally).
- **1:08–1:20:** Scroll to **"Did frost happen?"**, tap **"हाँ, पाला पड़ा" (Frost happened)**, and show the new entry updating live in the **Recent Alerts** history list. Point out the *"estimate, not a guarantee"* disclaimer at the bottom.

### 1:20 – 2:00 (40s) · AWS Architecture & Console Proof
- **Show:** Switch cleanly between AWS Console tabs (or `template.yaml` if showing local SAM fallback):
  - **API Gateway (HTTP API):** show routes `/api/check-risk`, `/api/audio`, `/api/feedback`, `/api/history`, `/api/subscriptions`.
  - **AWS Lambda:** show the 6 minimal-IAM Python functions (`check_risk`, `generate_audio`, `submit_feedback`, `daily_check`, etc.).
  - **Amazon EventBridge:** show the daily **4:00 PM IST** schedule (`cron(30 10 * * ? *)`).
  - **Amazon DynamoDB:** show `alerts` (with `user_id-timestamp-index`), `feedback`, and `subscriptions` tables containing the alert we just tapped!
  - **Amazon S3 & Polly:** show the private audio bucket with the **2-day lifecycle expiry rule** storing generated MP3 clips.
- **Say:**
  > "Everything is deployed with one AWS SAM template using Free Tier serverless services, minimal IAM per function, and zero hard-coded keys. We also added optional Strands Agents + Bedrock wording simplification strictly constrained to rephrasing fixed templates — AI never decides the risk level."

### 2:00 – 2:20 (20s) · Honest Limits & Next Steps
- **Show:** `backend/config/thresholds.json` briefly + comparison line from README.
- **Say:**
  > "Frost Alert does not claim to be more accurate than IMD or Meghdoot — it complements them with a daily village-level check and Hindi audio. Right now our thresholds are clearly marked hackathon assumptions waiting for IMD/ICAR validation, and we haven't piloted with real farmers yet. Next, we'll validate with local KVK experts, add WhatsApp/IVR voice calls for feature phones, and use the morning feedback loop to measure accuracy village by village."

### 2:20 – 2:35 (15s) · Wrap-Up
- **Show:** App card + GitHub repo link.
- **Say:**
  > "That's Frost Alert — simple, honest, and ready before sunset. Thank you!"
