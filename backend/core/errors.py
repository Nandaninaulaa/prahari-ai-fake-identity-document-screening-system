"""Stable, user-facing error codes for API responses.

Raw exception text can contain local paths, model-cache locations and
dependency internals, so it belongs in the server log only. Services return
one of these codes plus the fixed message below; the full exception is
logged with ``logger.exception`` at the failure site.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# code -> fixed user-facing message. Keep messages free of paths, versions
# and exception text; clients should branch on the code, not the message.
ERROR_MESSAGES: dict[str, str] = {
    "OCR_ENGINE_UNAVAILABLE": "OCR engine could not process the image.",
    "FACE_DETECTOR_UNAVAILABLE": "Face detection is unavailable right now.",
    "DEEPFAKE_MODEL_UNAVAILABLE": "The deepfake model could not be loaded or executed.",
    "IDENTITY_MODEL_UNAVAILABLE": "Verification model could not be loaded.",
    "FORENSICS_MODEL_UNAVAILABLE": "Deepfake checkpoint could not be loaded; no model prediction was produced.",
    "INTERNAL_ERROR": "Something went wrong on the server. Please try again later.",
}


def error_fields(code: str) -> dict[str, str]:
    """Return the ``error_code``/``error_message`` pair for a known code."""
    return {"error_code": code, "error_message": ERROR_MESSAGES[code]}


def log_and_error(code: str, exc: BaseException) -> dict[str, str]:
    """Log the full exception server-side and return safe response fields."""
    logger.exception("request failed with %s: %s", code, exc)
    return error_fields(code)
