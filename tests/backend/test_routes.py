import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from PIL import Image
import io
import sys
import os

# Ensure the backend app is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../backend"))

from app.main import app

client = TestClient(app)


def _sample_image() -> bytes:
    img = Image.new("RGB", (320, 240), color=(80, 120, 160))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_detect_proxies_to_cv_service():
    mock_response = {
        "counts": {"car": 2, "motorcycle": 0, "bus": 0, "truck": 1},
        "total": 3,
        "annotated_image": "base64encodedstring",
        "image_width": 320,
        "image_height": 240,
    }
    with patch("app.api.routes.detect_vehicles", new=AsyncMock(return_value=mock_response)):
        r = client.post(
            "/api/v1/detect",
            files={"file": ("test.jpg", _sample_image(), "image/jpeg")},
        )
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 3
    assert data["counts"]["car"] == 2
    assert data["counts"]["truck"] == 1
    assert "annotated_image" in data


def test_detect_cv_service_unavailable():
    import httpx
    from unittest.mock import MagicMock

    with patch(
        "app.api.routes.detect_vehicles",
        new=AsyncMock(side_effect=httpx.ConnectError("refused")),
    ):
        r = client.post(
            "/api/v1/detect",
            files={"file": ("test.jpg", _sample_image(), "image/jpeg")},
        )
    assert r.status_code == 503


def test_detect_cv_service_error():
    import httpx
    from unittest.mock import MagicMock

    mock_resp = MagicMock()
    mock_resp.status_code = 400
    mock_resp.text = "Bad request"

    with patch(
        "app.api.routes.detect_vehicles",
        new=AsyncMock(
            side_effect=httpx.HTTPStatusError("error", request=MagicMock(), response=mock_resp)
        ),
    ):
        r = client.post(
            "/api/v1/detect",
            files={"file": ("test.jpg", _sample_image(), "image/jpeg")},
        )
    assert r.status_code == 400
