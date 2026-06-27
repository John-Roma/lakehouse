import duckdb
con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())
print(con.sql("""
    SELECT image_uri, n_objects, top_category
    FROM gold.coco_train
    ORDER BY n_objects DESC
    LIMIT 10
"""))
