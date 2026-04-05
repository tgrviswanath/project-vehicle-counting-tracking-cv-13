# Azure Deployment Guide — Project CV-13 Vehicle Counting & Tracking

---

## Azure Services for Vehicle Counting & Tracking

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Azure AI Video Indexer**           | Detect and track objects across video frames — replace YOLOv8 + DeepSORT    | Replace your video tracking pipeline               |
| **Azure AI Vision — Video Analysis** | Detect vehicles with bounding boxes in video frames                          | Replace your YOLOv8 detection stage                |
| **Azure Stream Analytics**           | Process live video streams for real-time vehicle counting                    | When you need live stream processing               |

> **Azure AI Video Indexer** is the direct replacement for your YOLOv8 + DeepSORT pipeline. It handles multi-object detection and tracking across video frames — no model download needed.

### 2. Host Your Own Model (Keep Current Stack)

| Service                        | What it does                                                        | When to use                                           |
|--------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Container Apps**       | Run your 3 Docker containers (frontend, backend, cv-service)        | Best match for your current microservice architecture |
| **Azure Container Registry**   | Store your Docker images                                            | Used with Container Apps or AKS                       |

### 3. Supporting Services

| Service                       | Purpose                                                                  |
|-------------------------------|--------------------------------------------------------------------------|
| **Azure Blob Storage**        | Store uploaded video files and counting results                          |
| **Azure Cosmos DB**           | Store vehicle count logs and tracking history                            |
| **Azure Key Vault**           | Store API keys and connection strings instead of .env files              |
| **Azure Monitor + App Insights** | Track processing latency, vehicle counts, request volume             |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Azure Static Web Apps — React Frontend                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Azure Container Apps — Backend (FastAPI :8000)             │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Container Apps    │    │ Azure AI Video Indexer             │
│ CV Service :8001  │    │ Managed video tracking             │
│ YOLOv8+DeepSORT   │    │ No model download needed           │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
az login
az group create --name rg-vehicle-tracking --location uksouth
az extension add --name containerapp --upgrade
```

---

## Step 1 — Create Container Registry and Push Images

```bash
az acr create --resource-group rg-vehicle-tracking --name vehicletrackacr --sku Basic --admin-enabled true
az acr login --name vehicletrackacr
ACR=vehicletrackacr.azurecr.io
docker build -f docker/Dockerfile.cv-service -t $ACR/cv-service:latest ./cv-service
docker push $ACR/cv-service:latest
docker build -f docker/Dockerfile.backend -t $ACR/backend:latest ./backend
docker push $ACR/backend:latest
```

---

## Step 2 — Create Blob Storage for Videos

```bash
az storage account create --name vehiclevideos --resource-group rg-vehicle-tracking --sku Standard_LRS
az storage container create --name videos --account-name vehiclevideos
az storage container create --name results --account-name vehiclevideos
```

---

## Step 3 — Deploy Container Apps

```bash
az containerapp env create --name vehicletrack-env --resource-group rg-vehicle-tracking --location uksouth

az containerapp create \
  --name cv-service --resource-group rg-vehicle-tracking \
  --environment vehicletrack-env --image $ACR/cv-service:latest \
  --registry-server $ACR --target-port 8001 --ingress internal \
  --min-replicas 1 --max-replicas 3 --cpu 2 --memory 4.0Gi

az containerapp create \
  --name backend --resource-group rg-vehicle-tracking \
  --environment vehicletrack-env --image $ACR/backend:latest \
  --registry-server $ACR --target-port 8000 --ingress external \
  --min-replicas 1 --max-replicas 5 --cpu 0.5 --memory 1.0Gi \
  --env-vars CV_SERVICE_URL=http://cv-service:8001
```

---

## Option B — Use Azure AI Video Indexer

```python
import requests, time

VI_ACCOUNT_ID = os.getenv("VIDEO_INDEXER_ACCOUNT_ID")
VI_LOCATION = "trial"
VI_API_KEY = os.getenv("VIDEO_INDEXER_API_KEY")

def upload_and_analyze(video_url: str, video_name: str) -> str:
    token_url = f"https://api.videoindexer.ai/auth/{VI_LOCATION}/Accounts/{VI_ACCOUNT_ID}/AccessToken?allowEdit=true"
    token = requests.get(token_url, headers={"Ocp-Apim-Subscription-Key": VI_API_KEY}).json()
    upload_url = f"https://api.videoindexer.ai/{VI_LOCATION}/Accounts/{VI_ACCOUNT_ID}/Videos?name={video_name}&videoUrl={video_url}&accessToken={token}"
    response = requests.post(upload_url).json()
    return response["id"]

def get_vehicle_counts(video_id: str) -> dict:
    token_url = f"https://api.videoindexer.ai/auth/{VI_LOCATION}/Accounts/{VI_ACCOUNT_ID}/Videos/{video_id}/AccessToken"
    token = requests.get(token_url, headers={"Ocp-Apim-Subscription-Key": VI_API_KEY}).json()
    index_url = f"https://api.videoindexer.ai/{VI_LOCATION}/Accounts/{VI_ACCOUNT_ID}/Videos/{video_id}/Index?accessToken={token}"
    index = requests.get(index_url).json()
    labels = index.get("videos", [{}])[0].get("insights", {}).get("labels", [])
    vehicle_labels = ["car", "truck", "bus", "vehicle", "motorcycle"]
    counts = {l["name"]: len(l.get("instances", [])) for l in labels if l["name"].lower() in vehicle_labels}
    return {"vehicle_counts": counts, "total": sum(counts.values())}
```

---

## Estimated Monthly Cost

| Service                  | Tier      | Est. Cost          |
|--------------------------|-----------|--------------------|
| Container Apps (backend) | 0.5 vCPU  | ~$10–15/month      |
| Container Apps (cv-svc)  | 2 vCPU    | ~$25–35/month      |
| Container Registry       | Basic     | ~$5/month          |
| Static Web Apps          | Free      | $0                 |
| Azure Video Indexer      | Pay per minute | ~$0.15/min    |
| **Total (Option A)**     |           | **~$40–55/month**  |
| **Total (Option B)**     |           | **~$15–25/month + video cost** |

For exact estimates → https://calculator.azure.com

---

## Teardown

```bash
az group delete --name rg-vehicle-tracking --yes --no-wait
```
