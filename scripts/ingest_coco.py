import io, boto3, duckdb, pandas as pd, datasets

N = 200
s3 = boto3.client("s3", endpoint_url="http://rustfs:9000",
                  aws_access_key_id="rustfsadmin", aws_secret_access_key="rustfsadmin")

probe = next(iter(datasets.load_dataset("ariG23498/coco2017", split="validation", streaming=True)))
print("objects keys:", list(probe["objects"].keys()))

def cats_of(objs):
    for k in ("categories", "label", "category", "category_id"):
        if k in objs: return objs[k]
    return []

rows, seen = [], 0
for ex in datasets.load_dataset("ariG23498/coco2017", split="validation", streaming=True):
    if seen >= N: break
    fid = ex.get("image_id", seen)
    fname = f"{int(fid):012d}.jpg"
    uri = f"s3://lakehouse/assets/coco/{fname}"
    buf = io.BytesIO(); ex["image"].convert("RGB").save(buf, format="JPEG")
    s3.put_object(Bucket="lakehouse", Key=f"assets/coco/{fname}", Body=buf.getvalue())
    objs = ex["objects"]
    for bbox, cat in zip(objs.get("bbox", []), cats_of(objs)):
        rows.append({"image_uri": uri, "image_id": int(fid),
                     "category": int(cat), "bbox": [float(x) for x in bbox]})
    seen += 1

print(f"ingested {seen} images, {len(rows)} annotation rows")

con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())
con.register("rows_df", pd.DataFrame(rows))
con.execute("CREATE OR REPLACE TABLE raw.coco_annotations AS SELECT * FROM rows_df")
con.execute("CALL ducklake_flush_inlined_data('lake')")
print(con.sql("SELECT COUNT(*) AS n_rows, COUNT(DISTINCT image_uri) AS n_images FROM raw.coco_annotations"))

import os; os._exit(0)
