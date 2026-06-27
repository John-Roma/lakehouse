import duckdb
con = duckdb.connect()
con.execute(open("sql/00_attach.sql").read())

def cur():
    return con.sql("SELECT MAX(snapshot_id) FROM ducklake_snapshots('lake')").fetchone()[0]

base = cur()
print("start snapshot:", base)

# good count before
good = con.sql("SELECT COUNT(*) FROM gold.visdrone_train").fetchone()[0]
print("rows before bad transform:", good)

# bad transform: wipe most rows
con.execute("DELETE FROM gold.visdrone_train WHERE fragment_id > 2")
con.execute("CALL ducklake_flush_inlined_data('lake')")
bad_snap = cur()
bad = con.sql("SELECT COUNT(*) FROM gold.visdrone_train").fetchone()[0]
print("rows after bad transform:", bad, "at snapshot", bad_snap)

# time travel: read the pre-damage version
tt = con.sql(f"SELECT COUNT(*) FROM gold.visdrone_train AT (VERSION => {base})").fetchone()[0]
print(f"time travel to v{base} sees:", tt, "rows")

# snapshot comparison
print(con.sql(f"""
    SELECT {base} AS ver, COUNT(*) AS rows FROM gold.visdrone_train AT (VERSION => {base})
    UNION ALL
    SELECT {bad_snap}, COUNT(*) FROM gold.visdrone_train AT (VERSION => {bad_snap})
"""))

# rollback: restore from the good snapshot
con.execute(f"""
    INSERT INTO gold.visdrone_train
    SELECT * FROM gold.visdrone_train AT (VERSION => {base})
    WHERE fragment_id > 2
""")
con.execute("CALL ducklake_flush_inlined_data('lake')")
restored = con.sql("SELECT COUNT(*) FROM gold.visdrone_train").fetchone()[0]
print("rows after rollback:", restored, "at snapshot", cur())
