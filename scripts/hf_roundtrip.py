import os, duckdb, datasets

con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())

before = con.sql("SELECT MAX(snapshot_id) FROM ducklake_snapshots('lake')").fetchone()[0]

ds = datasets.load_dataset("ariG23498/coco2017", split="validation", streaming=True)
extra = []
for i, ex in enumerate(ds):
    if i >= 50:
        break
    extra.append({"image_id": int(ex.get("image_id", i)),
                  "n_objects": len(ex["objects"].get("bbox", []))})
import pandas as pd
con.register("extra_df", pd.DataFrame(extra))
con.execute("CREATE OR REPLACE TABLE raw.coco_imagestats AS SELECT * FROM extra_df")
con.execute("CALL ducklake_flush_inlined_data('lake')")
after = con.sql("SELECT MAX(snapshot_id) FROM ducklake_snapshots('lake')").fetchone()[0]
print(f"incremental ingest: snapshot {before} -> {after}, raw.coco_imagestats rows: {len(extra)}")

gold_df = con.sql("SELECT * FROM gold.coco_train").df()
print(f"gold.coco_train rows to push: {len(gold_df)}")

d = datasets.Dataset.from_pandas(gold_df)
d.push_to_hub("johnromanazzi/lakehouse-coco-gold", private=False, token=os.environ["HF_TOKEN"])
print("pushed: https://huggingface.co/datasets/johnromanazzi/lakehouse-coco-gold")
