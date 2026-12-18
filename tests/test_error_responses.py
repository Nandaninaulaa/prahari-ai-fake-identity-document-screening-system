"""Forced failures must not leak exception text, paths or tracebacks.

Each test raises an exception carrying a unique marker (plus a fake local
path) and asserts the marker never reaches the returned payload, while the
stable error code does. The server log is checked separately.
"""
import json
import logging

import numpy as np
import pytest

MARKER = "SECRET_MARKER_/home/someone/models/cache.bin"


def _assert_clean(payload, code):
    body = json.dumps(payload)
    assert MARKER not in body
    assert "/home/someone" not in body
    assert "Traceback" not in body
    assert payload["error_code"] == code
    assert payload["error_message"]


def test_ocr_failure_hides_exception(monkeypatch, caplog):
    import backend.services.ocr_service as ocr

    def boom():
        raise RuntimeError(MARKER)

    monkeypatch.setattr(ocr, "get_ocr_reader", boom)
    with caplog.at_level(logging.ERROR):
        result = ocr.extract_fields("whatever.png")
    _assert_clean(result, "OCR_ENGINE_UNAVAILABLE")
    assert result["status"] == "unavailable"
    assert result["warning"] == result["error_message"]
    assert MARKER in caplog.text  # full exception still in the server log


def test_deepfake_detector_failure_hides_exception(monkeypatch, caplog):
    import backend.services.deepfake_service as deepfake

    def boom():
        raise RuntimeError(MARKER)

    monkeypatch.setattr(deepfake, "get_face_analyzer", boom)
    with caplog.at_level(logging.ERROR):
        result = deepfake.analyze_deepfake(np.zeros((8, 8, 3), dtype=np.uint8))
    _assert_clean(result, "FACE_DETECTOR_UNAVAILABLE")
    assert result["status"] == "FACE_DETECTOR_ERROR"
    assert MARKER in caplog.text


class _Face:
    bbox = np.array([1, 1, 7, 7], dtype=float)


class _Analyzer:
    def get(self, image):
        return [_Face()]


def test_deepfake_model_failure_hides_exception(monkeypatch, caplog):
    import backend.services.deepfake_service as deepfake

    monkeypatch.setattr(deepfake, "get_face_analyzer", lambda: _Analyzer())

    def boom(crop):
        raise RuntimeError(MARKER)

    monkeypatch.setattr(deepfake, "predict", boom)
    with caplog.at_level(logging.ERROR):
        result = deepfake.analyze_deepfake(np.zeros((8, 8, 3), dtype=np.uint8))
    _assert_clean(result, "DEEPFAKE_MODEL_UNAVAILABLE")
    assert "model_error_message" not in result
    assert MARKER in caplog.text


def test_identity_failure_hides_exception(monkeypatch, caplog):
    import backend.services.identity_v2_service as identity

    def boom():
        raise FileNotFoundError(MARKER)

    monkeypatch.setattr(identity, "get_v2_model_package", boom)
    image = np.zeros((8, 8, 3), dtype=np.uint8)
    with caplog.at_level(logging.ERROR):
        result = identity.verify_identity(image, image)
    _assert_clean(result, "IDENTITY_MODEL_UNAVAILABLE")
    assert result["status"] == "MODEL_UNAVAILABLE"
    assert result["note"] == result["error_message"]
    assert MARKER in caplog.text


def test_unhandled_error_returns_generic_message(caplog):
    from fastapi.testclient import TestClient

    from backend.main import app

    if not any(getattr(route, "path", None) == "/api/_test_unhandled" for route in app.routes):
        @app.get("/api/_test_unhandled", include_in_schema=False)
        def _boom():
            raise RuntimeError(MARKER)

    client = TestClient(app, raise_server_exceptions=False)
    with caplog.at_level(logging.ERROR):
        response = client.get("/api/_test_unhandled")
    assert response.status_code == 500
    _assert_clean(response.json(), "INTERNAL_ERROR")
    assert MARKER in caplog.text
