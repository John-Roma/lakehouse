-- ── COCO gold: one row per image, dominant category + box count + split
CREATE OR REPLACE TABLE gold.coco_train AS
WITH per_img AS (
    SELECT image_uri,
           COUNT(*)                              AS n_objects,
           MODE(category)                        AS top_category,
           SUM(CASE WHEN size_bucket='large' THEN 1 ELSE 0 END) AS n_large
    FROM silver.coco_annotations
    GROUP BY image_uri
)
SELECT *,
       CASE WHEN abs(hash(image_uri)) % 10 < 8 THEN 'train' ELSE 'val' END AS split
FROM per_img;

-- ── VisDrone gold: fragment-level training table, busy flag + split
CREATE OR REPLACE TABLE gold.visdrone_train AS
SELECT clip_uri, fragment_id, start_frame, end_frame, n_frames,
       n_objects, objs_per_frame,
       objs_per_frame > 50 AS is_busy,
       CASE WHEN abs(hash(clip_uri || fragment_id::VARCHAR)) % 10 < 8
            THEN 'train' ELSE 'val' END AS split
FROM silver.visdrone_fragments;
