import sys
import os
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from PIL import Image
import numpy as np
import io

# Ensure the cv-service app is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../cv-service"))

from app.main import app

client = TestClient(app)


def _sample_image() -> bytes:
    img = Image.new("RGB", (640, 480), color=(100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_detect_mocked():
    mock_box = MagicMock()
    mock_box.cls = [2]  # car
    mock_box.conf = [0.85]
    mock_box.xyxy = [[100, 100, 300, 250]]

    mock_result = MagicMock()
    mock_result.boxes = [mock_box]

    with patch("app.core.detector._get_model") as mock_get_model:
        mock_get_model.return_value = MagicMock(return_value=[mock_result])
        r = client.post(
            "/api/v1/cv/detect",
            files={"file": ("test.jpg", _sample_image(), "image/jpeg")},
        )

    assert r.status_code == 200
    data = r.json()
    assert "counts" in data
    assert "total" in data
    assert "annotated_image" in data
    assert "image_width" in data
    assert "image_height" in data
    assert data["counts"]["car"] == 1
    assert data["total"] == 1


def test_detect_multiple_vehicles():
    def _make_box(cls_id, x1, y1, x2, y2, conf=0.9):
        b = MagicMock()
        b.cls = [cls_id]
        b.conf = [conf]
        b.xyxy = [[x1, y1, x2, y2]]
        return b

    mock_result = MagicMock()
    mock_result.boxes = [
        _make_box(2, 10, 10, 100, 80),   # car
        _make_box(7, 200, 50, 400, 200),  # truck
        _make_box(3, 50, 300, 120, 400),  # motorcycle
    ]

    with patch("app.core.detector._get_model") as mock_get_model:
        mock_get_model.return_value = MagicMock(return_value=[mock_result])
        r = client.post(
            "/api/v1/cv/detect",
            files={"file": ("test.jpg", _sample_image(), "image/jpeg")},
        )

    assert r.status_code == 200
    data = r.json()
    assert data["counts"]["car"] == 1
    assert data["counts"]["truck"] == 1
    assert data["counts"]["motorcycle"] == 1
    assert data["total"] == 3


def test_unsupported_format():
    r = client.post(
        "/api/v1/cv/detect",
        files={"file": ("test.gif", b"GIF89a", "image/gif")},
    )
    assert r.status_code == 400


def test_empty_file():
    r = client.post(
        "/api/v1/cv/detect",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert r.status_code == 400


def test_no_vehicles_detected():
    mock_result = MagicMock()
    mock_result.boxes = []  # no detections

    with patch("app.core.detector._get_model") as mock_get_model:
        mock_get_model.return_value = MagicMock(return_value=[mock_result])
        r = client.post(
            "/api/v1/cv/detect",
            files={"file": ("test.jpg", _sample_image(), "image/jpeg")},
        )

    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 0
    assert all(v == 0 for v in data["counts"].values())
