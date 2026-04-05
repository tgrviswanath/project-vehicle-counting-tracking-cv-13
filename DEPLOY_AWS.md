# AWS Deployment Guide — Project CV-13 Vehicle Counting & Tracking

---

## AWS Services for Vehicle Counting & Tracking

### 1. Ready-to-Use AI (No Model Needed)

| Service                    | What it does                                                                 | When to use                                        |
|----------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Amazon Rekognition Video** | Detect and track objects across video frames — replace YOLOv8 + DeepSORT   | Replace your video tracking pipeline               |
| **Amazon Rekognition**     | Detect vehicles (car, truck, bus, motorcycle) with bounding boxes            | Replace your YOLOv8 detection stage                |
| **Amazon Kinesis Video**   | Ingest and process live video streams for real-time vehicle counting         | When you need live stream processing               |

> **Amazon Rekognition Video** is the direct replacement for your YOLOv8 + DeepSORT pipeline. It handles multi-object tracking across video frames — no model download needed.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **AWS App Runner**         | Run backend container — simplest, no VPC or cluster needed          | Quickest path to production                           |
| **Amazon ECS Fargate**     | Run backend + cv-service containers in a private VPC                | Best match for your current microservice architecture |
| **Amazon ECR**             | Store your Docker images                                            | Used with App Runner, ECS, or EKS                     |

### 3. Supporting Services

| Service                  | Purpose                                                                   |
|--------------------------|---------------------------------------------------------------------------|
| **Amazon S3**            | Store uploaded video files and counting results                           |
| **Amazon DynamoDB**      | Store vehicle count logs and tracking history                             |
| **AWS Secrets Manager**  | Store API keys and connection strings instead of .env files               |
| **Amazon CloudWatch**    | Track processing latency, vehicle counts, request volume                  |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  S3 + CloudFront — React Frontend                           │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  AWS App Runner / ECS Fargate — Backend (FastAPI :8000)     │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ ECS Fargate       │    │ Amazon Rekognition Video           │
│ CV Service :8001  │    │ + Kinesis Video Streams            │
│ YOLOv8+DeepSORT   │    │ Managed video tracking             │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
aws configure
AWS_REGION=eu-west-2
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
```

---

## Step 1 — Create ECR and Push Images

```bash
aws ecr create-repository --repository-name vehicletrack/cv-service --region $AWS_REGION
aws ecr create-repository --repository-name vehicletrack/backend --region $AWS_REGION
ECR=$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR
docker build -f docker/Dockerfile.cv-service -t $ECR/vehicletrack/cv-service:latest ./cv-service
docker push $ECR/vehicletrack/cv-service:latest
docker build -f docker/Dockerfile.backend -t $ECR/vehicletrack/backend:latest ./backend
docker push $ECR/vehicletrack/backend:latest
```

---

## Step 2 — Create S3 Bucket for Videos

```bash
aws s3 mb s3://vehicle-videos-$AWS_ACCOUNT --region $AWS_REGION
```

---

## Step 3 — Deploy with App Runner

```bash
aws apprunner create-service \
  --service-name vehicletrack-backend \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "'$ECR'/vehicletrack/backend:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": {
        "Port": "8000",
        "RuntimeEnvironmentVariables": {
          "CV_SERVICE_URL": "http://cv-service:8001"
        }
      }
    }
  }' \
  --instance-configuration '{"Cpu": "2 vCPU", "Memory": "4 GB"}' \
  --region $AWS_REGION
```

---

## Option B — Use Amazon Rekognition Video

```python
import boto3, time

rekognition = boto3.client("rekognition", region_name="eu-west-2")
s3 = boto3.client("s3", region_name="eu-west-2")

VEHICLE_LABELS = {"Car", "Truck", "Bus", "Motorcycle", "Vehicle"}

def start_vehicle_detection(s3_bucket: str, s3_key: str) -> str:
    response = rekognition.start_label_detection(
        Video={"S3Object": {"Bucket": s3_bucket, "Name": s3_key}},
        MinConfidence=60
    )
    return response["JobId"]

def get_vehicle_counts(job_id: str) -> dict:
    while True:
        response = rekognition.get_label_detection(JobId=job_id)
        if response["JobStatus"] in ["SUCCEEDED", "FAILED"]:
            break
        time.sleep(5)
    counts = {}
    for label in response.get("Labels", []):
        name = label["Label"]["Name"]
        if name in VEHICLE_LABELS:
            counts[name] = counts.get(name, 0) + 1
    return {"vehicle_counts": counts, "total": sum(counts.values())}
```

---

## Estimated Monthly Cost

| Service                    | Tier              | Est. Cost          |
|----------------------------|-------------------|--------------------|
| App Runner (backend)       | 2 vCPU / 4 GB     | ~$30–40/month      |
| App Runner (cv-service)    | 2 vCPU / 4 GB     | ~$30–40/month      |
| ECR + S3 + CloudFront      | Standard          | ~$3–7/month        |
| Rekognition Video          | Pay per minute    | ~$0.10/min         |
| **Total (Option A)**       |                   | **~$63–87/month**  |
| **Total (Option B)**       |                   | **~$33–47/month**  |

For exact estimates → https://calculator.aws

---

## Teardown

```bash
aws ecr delete-repository --repository-name vehicletrack/backend --force
aws ecr delete-repository --repository-name vehicletrack/cv-service --force
aws s3 rm s3://vehicle-videos-$AWS_ACCOUNT --recursive
aws s3 rb s3://vehicle-videos-$AWS_ACCOUNT
```
