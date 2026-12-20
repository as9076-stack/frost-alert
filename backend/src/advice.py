"""Fixed Hindi/English advice templates (loaded from backend/config/advice.json)
plus optional Strands/Bedrock rephrasing.

Safety rule: AI may ONLY simplify the phrasing of the fixed template text.
It must NEVER decide the risk level or invent new agronomic advice.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from .config_loader import load_advice

logger = logging.getLogger(__name__)

# Exported for readability and backwards compatibility with tests/imports.
ADVICE_TEMPLATES: dict[str, dict[str, Any]] = load_advice().get("crops", {})

REPHRASE_SYSTEM_PROMPT = (
    "You help rewrite a short farmer frost-alert message into even simpler, polite everyday Hindi. "
    "Rules: "
    "1. Keep the EXACT same risk level meaning. "
    "2. Do NOT add new chemicals, treatments, numbers, or instructions. "
    "3. If the input mentions हल्की सिंचाई (light irrigation), keep हल्की सिंचाई in the output. "
    "4. Keep the output under 3 short sentences, plain text only, no bullet points or quotes."
)


def _passes_safety_check(original_hi: str, candidate_hi: str, level: str) -> bool:
    text = (candidate_hi or "").strip()
    if not text or len(text) < 20 or len(text) > 550:
        return False
    # For MEDIUM/HIGH, make sure the rephrased Hindi did not drop the irrigation action
    if level in ("MEDIUM", "HIGH") and ("सिंचाई" not in text):
        return False
    # Prevent hallucinated numeric changes by ensuring no digits appear unless in original
    if any(ch.isdigit() for ch in text) and not any(ch.isdigit() for ch in original_hi):
        return False
    return True


def _rephrase_with_strands_bedrock(template_hi: str, level: str) -> str | None:
    """Optional Strands Agents + Amazon Bedrock wording simplifier.

    Returns None silently if disabled, library missing, credentials absent, or call fails.
    """
    enabled = os.getenv("ENABLE_BEDROCK_REPHRASE", "false").lower() in ("1", "true", "yes")
    if not enabled:
        return None

    model_id = os.getenv("BEDROCK_MODEL_ID", "amazon.nova-micro-v1:0")
    region = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))

    try:
        from strands import Agent  # type: ignore[import-not-found]
        from strands.models import BedrockModel  # type: ignore[import-not-found]

        model = BedrockModel(model_id=model_id, region_name=region, max_tokens=200, temperature=0.2)
        agent = Agent(model=model, system_prompt=REPHRASE_SYSTEM_PROMPT)
        response = agent(f"Rewrite this message in simpler Hindi:\n{template_hi}")
        candidate = str(response).strip()
        if _passes_safety_check(template_hi, candidate, level):
            return candidate
        logger.warning("Bedrock rephrase failed safety check; falling back to fixed template.")
        return None
    except Exception as exc:  # noqa: BLE001 — intentionally silent fallback for hackathon resilience
        logger.info("Bedrock/Strands unavailable (%s); using fixed template.", exc)
        return None


def build_advice(
    risk_result: dict[str, Any],
    crop: str = "potato",
    language: str = "hi",
    allow_ai_rephrase: bool = True,
) -> dict[str, Any]:
    """Return advice text for the computed risk level and crop.

    Always includes both Hindi and English template texts so the UI can toggle
    without re-calling the weather API.
    """
    level = str(risk_result.get("level", "LOW")).upper()
    crop_templates = load_advice().get("crops", {}).get(crop)
    if crop_templates is None:
        raise ValueError(f"No advice templates configured for crop '{crop}'.")
    tpl = crop_templates.get(level, crop_templates["LOW"])

    text_hi = tpl["hi"]
    text_en = tpl["en"]
    advice_source = "template"

    if allow_ai_rephrase:
        rephrased = _rephrase_with_strands_bedrock(text_hi, level)
        if rephrased:
            text_hi = rephrased
            advice_source = "bedrock_strands_rephrase"

    # Build a natural spoken Hindi script including the key forecast temperature
    min_temp = risk_result.get("min_temp_c")
    hour_hi = risk_result.get("min_temp_hour_hi") or ""
    if min_temp is not None and hour_hi:
        spoken_hi = (
            f"फ्रॉस्ट अलर्ट। {hour_hi} के आसपास तापमान {min_temp} डिग्री तक जा सकता है। {text_hi}"
        )
    else:
        spoken_hi = f"फ्रॉस्ट अलर्ट। {text_hi}"

    verification_status = tpl.get("_status") or crop_templates.get("_source_status")
    return {
        "level": level,
        "crop": crop,
        "title_hi": tpl["title_hi"],
        "title_en": tpl["title_en"],
        "text_hi": text_hi,
        "text_en": text_en,
        "spoken_hi": spoken_hi,
        "primary_text": text_en if language == "en" else text_hi,
        "language": language,
        "source": advice_source,
        "verification_status": verification_status,
        "verification_note_en": crop_templates.get("_verification_note_en"),
        "verification_note_hi": crop_templates.get("_verification_note_hi"),
        "ai_note": (
            "Rephrased by Amazon Bedrock (Strands Agents) from fixed safety template."
            if advice_source == "bedrock_strands_rephrase"
            else "Fixed template (AI wording disabled or unavailable)."
        ),
    }
