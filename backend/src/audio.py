"""Audio synthesis using Amazon Polly (Hindi) stored in S3 with browser-speech fallback."""

from __future__ import annotations

import hashlib
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_VOICE_ID = "Kajal"
DEFAULT_ENGINE = "neural"
FALLBACK_VOICE_ID = "Aditi"
FALLBACK_ENGINE = "standard"


def _synthesize_with_polly(
    polly_client: Any,
    text: str,
    voice_id: str,
    engine: str,
    language_code: str,
) -> tuple[bytes, str, str]:
    """Try primary voice/engine, falling back to standard Aditi if Kajal neural is unavailable."""
    try:
        resp = polly_client.synthesize_speech(
            Text=text,
            OutputFormat="mp3",
            VoiceId=voice_id,
            Engine=engine,
            LanguageCode=language_code,
        )
        return resp["AudioStream"].read(), voice_id, engine
    except Exception as primary_exc:  # noqa: BLE001
        if language_code.startswith("hi") and (voice_id != FALLBACK_VOICE_ID or engine != FALLBACK_ENGINE):
            logger.info(
                "Polly %s/%s failed (%s); retrying with %s/%s.",
                voice_id,
                engine,
                primary_exc,
                FALLBACK_VOICE_ID,
                FALLBACK_ENGINE,
            )
            resp = polly_client.synthesize_speech(
                Text=text,
                OutputFormat="mp3",
                VoiceId=FALLBACK_VOICE_ID,
                Engine=FALLBACK_ENGINE,
                LanguageCode="hi-IN",
            )
            return resp["AudioStream"].read(), FALLBACK_VOICE_ID, FALLBACK_ENGINE
        raise


def generate_audio_alert(
    text: str,
    language: str = "hi",
    alert_id: str | None = None,
    polly_client: Any | None = None,
    s3_client: Any | None = None,
) -> dict[str, Any]:
    """Synthesize alert text to MP3 with Amazon Polly and save it to S3.

    Returns a presigned S3 URL when available. If Polly/S3/boto3 is unavailable,
    returns a structured fallback signal so the frontend can use browser speech synthesis.
    """
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        return {
            "available": False,
            "fallback": "none",
            "reason": "Empty text provided.",
        }

    is_english = language == "en"
    lang_code = "en-IN" if is_english else "hi-IN"
    voice_id = os.getenv("POLLY_VOICE_ID", DEFAULT_VOICE_ID)
    engine = os.getenv("POLLY_ENGINE", DEFAULT_ENGINE)
    bucket = os.getenv("AUDIO_BUCKET_NAME", "").strip()
    region = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
    url_expiry = int(os.getenv("AUDIO_URL_EXPIRY_SECONDS", "3600"))

    if os.getenv("LOCAL_MODE", "").lower() in ("1", "true", "yes") and polly_client is None:
        return {
            "available": False,
            "provider": "browser_speech",
            "fallback": "browser_speech",
            "text": cleaned_text,
            "lang": lang_code,
            "reason": "Running in local mode without AWS Polly/S3; using browser speech synthesis.",
        }

    if not bucket and s3_client is None:
        return {
            "available": False,
            "provider": "browser_speech",
            "fallback": "browser_speech",
            "text": cleaned_text,
            "lang": lang_code,
            "reason": "AUDIO_BUCKET_NAME is not configured; using browser speech synthesis.",
        }

    try:
        if polly_client is None or s3_client is None:
            import boto3  # type: ignore[import-not-found]

            polly_client = polly_client or boto3.client("polly", region_name=region)
            s3_client = s3_client or boto3.client("s3", region_name=region)

        audio_bytes, used_voice, used_engine = _synthesize_with_polly(
            polly_client,
            cleaned_text,
            voice_id=voice_id,
            engine=engine,
            language_code=lang_code,
        )

        digest = hashlib.sha256(f"{used_voice}:{used_engine}:{cleaned_text}".encode("utf-8")).hexdigest()[:16]
        prefix = alert_id or "adhoc"
        key = f"alerts/{prefix}-{digest}.mp3"

        s3_client.put_object(
            Bucket=bucket,
            Key=key,
            Body=audio_bytes,
            ContentType="audio/mpeg",
        )
        presigned_url = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=url_expiry,
        )

        return {
            "available": True,
            "provider": "amazon_polly",
            "fallback": None,
            "audio_url": presigned_url,
            "s3_key": key,
            "bucket": bucket,
            "voice_id": used_voice,
            "engine": used_engine,
            "lang": lang_code,
            "expires_in_seconds": url_expiry,
        }
    except Exception as exc:  # noqa: BLE001 — graceful fallback required by hackathon spec
        logger.warning("Amazon Polly/S3 audio unavailable (%s); falling back to browser speech.", exc)
        return {
            "available": False,
            "provider": "browser_speech",
            "fallback": "browser_speech",
            "text": cleaned_text,
            "lang": lang_code,
            "reason": f"Amazon Polly unavailable ({exc}); using browser speech synthesis.",
        }
