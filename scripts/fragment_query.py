import duckdb, boto3
con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())

# time travel by timestamp
ts = con.sql("SELECT snapshot_time FROM ducklake_snapshots('lake') WHERE snapshot_id = 16").fetchone()[0]
print("snapshot 16 timestamp:", ts)
n = con.sql(f"SELECT COUNT(*) FROM gold.visdrone_train AT (TIMESTAMP => TIMESTAMP '{ts}')").fetchone()[0]
print("time travel by timestamp sees:", n, "rows")

# fragment query: pick busy fragments
busy = con.sql("""
    SELECT clip_uri, fragment_id, start_frame, end_frame, n_objects
    FROM gold.visdrone_train
    WHERE objs_per_frame > 50
    ORDER BY n_objects DESC
""").fetchall()
print(f"\nselected {len(busy)} busy fragments")

# materialise ONLY those fragments' frames from RustFS
s3 = boto3.client("s3", endpoint_url="http://rustfs:9000",
                  aws_access_key_id="rustfsadmin", aws_secret_access_key="rustfsadmin")
fetched = 0
for clip_uri, fid, sf, ef, nobj in busy[:3]:
    seq = clip_uri.rsplit("/", 1)[1]
    for fn in range(sf, ef + 1):
        key = f"assets/visdrone/{seq}/frame_{fn:07d}.jpg"
        s3.get_object(Bucket="lakehouse", Key=key)
        fetched += 1
    print(f"  {seq} frag {fid}: fetched frames {sf}-{ef} ({nobj} objects)")
print(f"\nmaterialised {fetched} frames - only from selected fragments, not whole clips")
