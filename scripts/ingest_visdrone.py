import io, zipfile, boto3, duckdb, pandas as pd

ZIP = "VisDrone2019-VID-val.zip"
ROOT = "VisDrone2019-VID-val"
SEQS = ["uav0000086_00000_v", "uav0000117_02622_v"]  # 2 sequences for speed
FRAG = 30  # frames per fragment

s3 = boto3.client("s3", endpoint_url="http://rustfs:9000",
                  aws_access_key_id="rustfsadmin", aws_secret_access_key="rustfsadmin")

zf = zipfile.ZipFile(ZIP)
names = zf.namelist()

frag_rows, ann_rows = [], []

for seq in SEQS:
    clip_uri = f"s3://lakehouse/assets/visdrone/{seq}"

    ann_path = f"{ROOT}/annotations/{seq}.txt"
    ann_by_frame = {}
    for line in zf.read(ann_path).decode().splitlines():
        p = line.split(",")
        if len(p) < 8:
            continue
        fr = int(p[0]); cat = int(p[7])
        bbox = [float(p[2]), float(p[3]), float(p[4]), float(p[5])]
        ann_rows.append({"clip_uri": clip_uri, "frame": fr, "category": cat, "bbox": bbox})
        ann_by_frame[fr] = ann_by_frame.get(fr, 0) + 1

    frames = sorted(n for n in names
                    if n.startswith(f"{ROOT}/sequences/{seq}/") and n.endswith(".jpg"))
    frame_nums = [int(n.rsplit("/", 1)[1][:-4]) for n in frames]

    for i in range(0, len(frames), FRAG):
        chunk = frames[i:i+FRAG]
        nums = frame_nums[i:i+FRAG]
        fid = i // FRAG
        for n_path, fn in zip(chunk, nums):
            s3.put_object(Bucket="lakehouse",
                          Key=f"assets/visdrone/{seq}/frame_{fn:07d}.jpg",
                          Body=zf.read(n_path))
        n_obj = sum(ann_by_frame.get(fn, 0) for fn in nums)
        frag_rows.append({
            "clip_uri": clip_uri, "fragment_id": fid,
            "start_frame": nums[0], "end_frame": nums[-1],
            "n_frames": len(nums), "n_objects": n_obj,
        })

print(f"sequences: {len(SEQS)} | fragments: {len(frag_rows)} | annotation rows: {len(ann_rows)}")

con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())
con.register("frag_df", pd.DataFrame(frag_rows))
con.register("ann_df", pd.DataFrame(ann_rows))
con.execute("CREATE OR REPLACE TABLE raw.visdrone_fragments AS SELECT * FROM frag_df")
con.execute("CREATE OR REPLACE TABLE raw.visdrone_annotations AS SELECT * FROM ann_df")
con.execute("CALL ducklake_flush_inlined_data('lake')")

print(con.sql("SELECT clip_uri, COUNT(*) AS n_frags, SUM(n_objects) AS total_objs "
              "FROM raw.visdrone_fragments GROUP BY clip_uri"))
print(con.sql("SELECT COUNT(*) AS ann_rows FROM raw.visdrone_annotations"))

import os; os._exit(0)
