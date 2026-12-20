"""Unit tests for advice templates, Bedrock safety fallback, and Polly audio fallback."""

from __future__ import annotations

import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from src.advice import _passes_safety_check, build_advice
from src.audio import generate_audio_alert


class TestAdviceModule(unittest.TestCase):
    def test_high_and_medium_hindi_include_light_irrigation_and_monitor(self) -> None:
        for level in ("HIGH", "MEDIUM"):
            advice = build_advice({"level": level, "min_temp_c": 1.5, "min_temp_hour_hi": "सुबह 5 बजे"})
            self.assertIn("हल्की सिंचाई", advice["text_hi"])
            self.assertIn("निगरानी", advice["text_hi"])
            self.assertEqual(advice["source"], "template")
            # Keep under about 3 sentences
            sentences = [s for s in advice["text_hi"].split("।") if s.strip()]
            self.assertLessEqual(len(sentences), 3)

    def test_mustard_templates_marked_for_verification(self) -> None:
        for level in ("HIGH", "MEDIUM", "LOW"):
            advice = build_advice(
                {"level": level, "min_temp_c": 1.8, "min_temp_hour_hi": "सुबह 5 बजे"},
                crop="mustard",
                language="hi",
            )
            self.assertEqual(advice["crop"], "mustard")
            self.assertEqual(advice["verification_status"], "to be verified against IMD/ICAR")
            self.assertIn("सरसों", advice["text_hi"])
            if level in ("HIGH", "MEDIUM"):
                self.assertIn("हल्की सिंचाई", advice["text_hi"])
                self.assertIn("light evening irrigation", advice["text_en"].lower())
            self.assertIn("IMD/ICAR", advice["verification_note_hi"])
            self.assertIn("to be verified against IMD/ICAR", advice["verification_note_en"])

    def test_low_hindi_does_not_push_urgent_irrigation(self) -> None:
        advice = build_advice({"level": "LOW", "min_temp_c": 11.0, "min_temp_hour_hi": "सुबह 5 बजे"})
        self.assertEqual(advice["level"], "LOW")
        self.assertIn("कम खतरा", advice["text_hi"])

    def test_safety_check_rejects_dropped_irrigation_or_hallucinated_numbers(self) -> None:
        orig = "आज रात आलू की फसल पर पाले का अधिक खतरा है। शाम को हल्की सिंचाई करें।"
        self.assertFalse(_passes_safety_check(orig, "आज रात बहुत ठंड रहेगी, ध्यान रखें और आराम से सोएं।", "HIGH"))
        self.assertFalse(_passes_safety_check(orig, "आज रात 5 किलो खाद और हल्की सिंचाई करें।", "HIGH"))
        self.assertTrue(_passes_safety_check(orig, "आज रात पाले का खतरा ज्यादा है। शाम को खेत में हल्की सिंचाई करें।", "HIGH"))

    @patch.dict(os.environ, {"ENABLE_BEDROCK_REPHRASE": "true"}, clear=False)
    def test_bedrock_unavailable_falls_back_silently(self) -> None:
        advice = build_advice({"level": "HIGH", "min_temp_c": 1.2, "min_temp_hour_hi": "सुबह 4 बजे"})
        self.assertEqual(advice["source"], "template")
        self.assertIn("हल्की सिंचाई", advice["text_hi"])


class TestAudioModule(unittest.TestCase):
    @patch.dict(os.environ, {"LOCAL_MODE": "true"}, clear=False)
    def test_local_mode_returns_browser_speech_fallback(self) -> None:
        res = generate_audio_alert("आज रात हल्की सिंचाई करें।", language="hi")
        self.assertFalse(res["available"])
        self.assertEqual(res["fallback"], "browser_speech")
        self.assertEqual(res["lang"], "hi-IN")

    @patch.dict(os.environ, {"AUDIO_BUCKET_NAME": "frost-alert-audio-test", "LOCAL_MODE": "false"}, clear=False)
    def test_polly_success_uploads_mp3_and_returns_presigned_url(self) -> None:
        mock_polly = MagicMock()
        mock_polly.synthesize_speech.return_value = {"AudioStream": io.BytesIO(b"ID3fake-mp3")}
        mock_s3 = MagicMock()
        mock_s3.generate_presigned_url.return_value = "https://example-s3.local/presigned.mp3"

        res = generate_audio_alert(
            "आज रात हल्की सिंचाई करें।",
            language="hi",
            alert_id="alert-123",
            polly_client=mock_polly,
            s3_client=mock_s3,
        )
        self.assertTrue(res["available"])
        self.assertEqual(res["provider"], "amazon_polly")
        self.assertEqual(res["voice_id"], "Kajal")
        self.assertEqual(res["engine"], "neural")
        self.assertEqual(res["audio_url"], "https://example-s3.local/presigned.mp3")
        mock_s3.put_object.assert_called_once()

    @patch.dict(os.environ, {"AUDIO_BUCKET_NAME": "frost-alert-audio-test", "LOCAL_MODE": "false"}, clear=False)
    def test_polly_falls_back_from_kajal_neural_to_aditi_standard(self) -> None:
        mock_polly = MagicMock()
        mock_polly.synthesize_speech.side_effect = [
            Exception("Neural voice not supported in this region"),
            {"AudioStream": io.BytesIO(b"ID3fallback-mp3")},
        ]
        mock_s3 = MagicMock()
        mock_s3.generate_presigned_url.return_value = "https://example-s3.local/aditi.mp3"

        res = generate_audio_alert(
            "आज रात हल्की सिंचाई करें।",
            language="hi",
            polly_client=mock_polly,
            s3_client=mock_s3,
        )
        self.assertTrue(res["available"])
        self.assertEqual(res["voice_id"], "Aditi")
        self.assertEqual(res["engine"], "standard")

    @patch.dict(os.environ, {"AUDIO_BUCKET_NAME": "frost-alert-audio-test", "LOCAL_MODE": "false"}, clear=False)
    def test_polly_total_failure_falls_back_to_browser_speech(self) -> None:
        mock_polly = MagicMock()
        mock_polly.synthesize_speech.side_effect = RuntimeError("AccessDenied")
        mock_s3 = MagicMock()

        res = generate_audio_alert(
            "आज रात हल्की सिंचाई करें।",
            language="hi",
            polly_client=mock_polly,
            s3_client=mock_s3,
        )
        self.assertFalse(res["available"])
        self.assertEqual(res["fallback"], "browser_speech")
        self.assertIn("AccessDenied", res["reason"])


if __name__ == "__main__":
    unittest.main()
