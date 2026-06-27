# AI Lakehouse

DuckLake over a self-hosted RustFS S3 store. COCO and VisDrone ingested into raw,
silver, and gold layers, with a gold table published to the Hugging Face Hub.

## Prerequisites

Docker Desktop running, VisDrone2019-VID-val.zip in the project root, and a Hugging
Face write token.

## Setup

```bash
echo "HF_TOKEN=hf_xxx" > .env
docker compose up -d
```

Create the bucket:

```bash
docker compose exec -T lab python - <<'PY'
import boto3
boto3.client("s3", endpoint_url="http://rustfs:9000",
    aws_access_key_id="rustfsadmin", aws_secret_access_key="rustfsadmin"
).create_bucket(Bucket="lakehouse")
PY
```

## Build

```bash
./rebuild.sh
```

## Demos

```bash
docker compose exec -T -w /workspace lab python scripts/version_demo.py
docker compose exec -T -w /workspace lab python scripts/fragment_query.py
docker compose exec -T -w /workspace lab python scripts/hf_roundtrip.py
```

## Layout

sql/ holds 00_attach.sql, 20_silver.sql, 30_gold.sql. scripts/ holds the ingestion,
demo, and round-trip scripts. rebuild.sh rebuilds the whole lakehouse.

## Published dataset

https://huggingface.co/datasets/johnromanazzi/lakehouse-coco-gold
