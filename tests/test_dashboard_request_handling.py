"""Dashboard request handling (issue #12).

No JS test runner exists in this repo, so these pin the behaviours the
issue asks for at the source level: timeout/abort wiring, pre-upload
validation, per-status messages, no alert(), and submit locking. The
syntax itself is checked with `node --check frontend/js/app.js`.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "frontend/js/app.js").read_text(encoding="utf-8")
INDEX = (ROOT / "frontend/index.html").read_text(encoding="utf-8")
CSS = (ROOT / "frontend/css/style.css").read_text(encoding="utf-8")


def test_no_alert_calls_remain():
    assert "alert(" not in APP_JS


def test_request_has_timeout_and_abort_signal():
    assert "new AbortController()" in APP_JS
    assert "signal: activeController.signal" in APP_JS
    assert "REQUEST_TIMEOUT_MS" in APP_JS
    assert "requestTimedOut" in APP_JS
    assert "timed out" in APP_JS


def test_cancel_control_exists_and_aborts():
    assert 'id="cancel-btn"' in INDEX
    assert "userCancelled = true" in APP_JS
    assert "activeController.abort()" in APP_JS


def test_files_validated_before_upload():
    assert "MAX_UPLOAD_BYTES = 10 * 1024 * 1024" in APP_JS
    assert "validateFile(docFile" in APP_JS
    assert "validateFile(selfieFile" in APP_JS
    for mime in ("image/png", "image/jpeg", "image/webp"):
        assert mime in APP_JS


def test_each_status_code_has_its_own_message():
    for status in (413, 415, 422, 500, 503):
        assert f"{status}:" in APP_JS


def test_non_json_error_body_is_handled():
    assert "response.text()" in APP_JS
    assert "JSON.parse(raw)" in APP_JS


def test_submit_cannot_double_fire_and_is_restored():
    assert "if (requestInFlight) return" in APP_JS
    assert "analyzeBtn.disabled = true" in APP_JS
    # Restored in finally, so errors/timeouts/cancel all re-enable it.
    finally_block = APP_JS.split("} finally {", 1)[1]
    assert "analyzeBtn.disabled = false" in finally_block
    assert "loading.hidden = true" in finally_block


def test_inline_message_area_exists_with_styles():
    assert 'id="form-message"' in INDEX
    assert 'role="alert"' in INDEX
    assert ".form-message" in CSS
    assert ".primary-btn:disabled" in CSS
