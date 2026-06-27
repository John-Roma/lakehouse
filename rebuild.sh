#!/usr/bin/env bash
set -euo pipefail

echo "[1/7] install packages"
docker compose exec -T lab pip install -q \
  duckdb datasets huggingface_hub boto3 Pillow pytz pandas

echo "[2/7] wipe bucket + stale catalog"
docker compose exec -T -w /workspace lab python - <<'PY'
import boto3, os
s3 = boto3.client("s3", endpoint_url="http://rustfs:9000",
                  aws_access_key_id="rustfsadmin", aws_secret_access_key="rustfsadmin")
try:
    objs = s3.list_objects_v2(Bucket="lakehouse").get("Contents", [])
    while objs:
        s3.delete_objects(Bucket="lakehouse",
                          Delete={"Objects": [{"Key": o["Key"]} for o in objs]})
        objs = s3.list_objects_v2(Bucket="lakehouse").get("Contents", [])
    s3.delete_bucket(Bucket="lakehouse")
except Exception as e:
    print("bucket wipe note:", e)
for f in ("metadata.ducklake", "metadata.ducklake.wal"):
    if os.path.exists(f):
        os.remove(f)
print("wiped")
PY

echo "[3/7] recreate bucket"
docker compose exec -T -w /workspace lab python - <<'PY'
import boto3
s3 = boto3.client("s3", endpoint_url="http://rustfs:9000",
                  aws_access_key_id="rustfsadmin", aws_secret_access_key="rustfsadmin")
s3.create_bucket(Bucket="lakehouse")
print("bucket ready")
PY

echo "[4/7] attach + schemas"
docker compose exec -T -w /workspace lab python - <<'PY'
import duckdb
con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())
print("attached")
PY

echo "[5/7] raw ingest: COCO"
docker compose exec -T -w /workspace lab python scripts/ingest_coco.py

echo "[6/7] raw ingest: VisDrone"
docker compose exec -T -w /workspace lab python scripts/ingest_visdrone.py

echo "[7/7] silver + gold"
docker compose exec -T -w /workspace lab python - <<'PY'
import duckdb
con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())
con.execute(open("sql/20_silver.sql").read())
con.execute(open("sql/30_gold.sql").read())
con.execute("CALL ducklake_flush_inlined_data('lake')")
print(con.sql("SELECT table_schema, table_name FROM information_schema.tables "
              "WHERE table_schema IN ('raw','silver','gold') ORDER BY 1,2"))
PY

echo "rebuild complete"
