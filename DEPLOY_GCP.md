# GCP Deployment Guide — Project CV-13 Vehicle Counting & Tracking

---

## GCP Services for Vehicle Counting & Tracking

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Video Intelligence API**           | Detect and track objects across video frames — replace YOLOv8 + DeepSORT    | Replace your video tracking pipeline               |
| **Cloud Vision API**                 | Detect vehicles with bounding boxes in individual frames                     | Replace your YOLOv8 detection stage                |
| **Vertex AI Vision**                 | Real-time video analysis for vehicle counting and tracking                   | When you need live stream processing               |

> **Video Intelligence API** is the direct replacement for your YOLOv8 + DeepSORT pipeline. It handles object detection and tracking across video frames — no model download needed.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Cloud Run**              | Run backend + cv-service containers — serverless, scales to zero    | Best match for your current microservice architecture |
| **Artifact Registry**      | Store your Docker images                                            | Used with Cloud Run or GKE                            |

### 3. Supporting Services

| Service                        | Purpose                                                                   |
|--------------------------------|---------------------------------------------------------------------------|
| **Cloud Storage**              | Store uploaded video files and counting results                           |
| **Firestore**                  | Store vehicle count logs and tracking history                             |
| **Secret Manager**             | Store API keys and connection strings instead of .env files               |
| **Cloud Monitoring + Logging** | Track processing latency, vehicle counts, request volume                  |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Firebase Hosting — React Frontend                          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Cloud Run — Backend (FastAPI :8000)                        │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal HTTPS
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Cloud Run         │    │ Video Intelligence API             │
│ CV Service :8001  │    │ Managed video tracking             │
│ YOLOv8+DeepSORT   │    │ No model download needed           │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
gcloud auth login
gcloud projects create vehicletrack-cv-project --name="Vehicle Counting Tracking"
gcloud config set project vehicletrack-cv-project
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com videointelligence.googleapis.com \
  firestore.googleapis.com storage.googleapis.com cloudbuild.googleapis.com
```

---

## Step 1 — Create Artifact Registry and Push Images

```bash
GCP_REGION=europe-west2
gcloud artifacts repositories create vehicletrack-repo \
  --repository-format=docker --location=$GCP_REGION
gcloud auth configure-docker $GCP_REGION-docker.pkg.dev
AR=$GCP_REGION-docker.pkg.dev/vehicletrack-cv-project/vehicletrack-repo
docker build -f docker/Dockerfile.cv-service -t $AR/cv-service:latest ./cv-service
docker push $AR/cv-service:latest
docker build -f docker/Dockerfile.backend -t $AR/backend:latest ./backend
docker push $AR/backend:latest
```

---

## Step 2 — Create Cloud Storage for Videos

```bash
gsutil mb -l $GCP_REGION gs://vehicle-videos-vehicletrack-cv-project
```

---

## Step 3 — Deploy to Cloud Run

```bash
gcloud run deploy cv-service \
  --image $AR/cv-service:latest --region $GCP_REGION \
  --port 8001 --no-allow-unauthenticated \
  --min-instances 1 --max-instances 3 --memory 4Gi --cpu 2

CV_URL=$(gcloud run services describe cv-service --region $GCP_REGION --format "value(status.url)")

gcloud run deploy backend \
  --image $AR/backend:latest --region $GCP_REGION \
  --port 8000 --allow-unauthenticated \
  --min-instances 1 --max-instances 5 --memory 1Gi --cpu 1 \
  --set-env-vars CV_SERVICE_URL=$CV_URL
```

---

## Option B — Use Video Intelligence API

```python
from google.cloud import videointelligence_v1 as vi
import time

client = vi.VideoIntelligenceServiceClient()

VEHICLE_LABELS = {"car", "truck", "bus", "vehicle", "motorcycle", "automobile"}

def analyze_video(gcs_uri: str) -> dict:
    operation = client.annotate_video(
        request={
            "input_uri": gcs_uri,
            "features": [vi.Feature.OBJECT_TRACKING, vi.Feature.LABEL_DETECTION]
        }
    )
    result = operation.result(timeout=300)
    counts = {}
    for annotation in result.annotation_results[0].object_annotations:
        label = annotation.entity.description.lower()
        if label in VEHICLE_LABELS:
            counts[label] = counts.get(label, 0) + 1
    return {"vehicle_counts": counts, "total": sum(counts.values())}
```

Add to requirements.txt: `google-cloud-videointelligence>=2.13.0`

---

## Estimated Monthly Cost

| Service                    | Tier                  | Est. Cost          |
|----------------------------|-----------------------|--------------------|
| Cloud Run (backend)        | 1 vCPU / 1 GB         | ~$10–15/month      |
| Cloud Run (cv-service)     | 2 vCPU / 4 GB         | ~$20–30/month      |
| Artifact Registry          | Storage               | ~$1–2/month        |
| Firebase Hosting           | Free tier             | $0                 |
| Video Intelligence API     | Pay per minute        | ~$0.10/min         |
| **Total (Option A)**       |                       | **~$32–48/month**  |
| **Total (Option B)**       |                       | **~$11–17/month + video cost** |

For exact estimates → https://cloud.google.com/products/calculator

---

## Teardown

```bash
gcloud run services delete backend --region $GCP_REGION --quiet
gcloud run services delete cv-service --region $GCP_REGION --quiet
gcloud artifacts repositories delete vehicletrack-repo --location=$GCP_REGION --quiet
gsutil rm -r gs://vehicle-videos-vehicletrack-cv-project
gcloud projects delete vehicletrack-cv-project
```
