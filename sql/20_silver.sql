-- ── COCO raw → silver: dedup, type, derive area
CREATE OR REPLACE TABLE silver.coco_annotations AS
SELECT DISTINCT
    image_uri,
    image_id,
    category,
    bbox,
    bbox[3] * bbox[4] AS area          -- w*h, COCO bbox = [x,y,w,h]
FROM raw.coco_annotations
WHERE bbox[3] > 0 AND bbox[4] > 0;      -- drop degenerate boxes

-- ── VisDrone raw → silver: fragment index, typed
CREATE OR REPLACE TABLE silver.visdrone_fragments AS
SELECT
    clip_uri,
    fragment_id,
    start_frame,
    end_frame,
    n_frames,
    n_objects,
    n_objects::DOUBLE / n_frames AS objs_per_frame
FROM raw.visdrone_fragments;

-- ── VisDrone per-frame annotations, deduped
CREATE OR REPLACE TABLE silver.visdrone_annotations AS
SELECT DISTINCT clip_uri, frame, category, bbox
FROM raw.visdrone_annotations
WHERE bbox[3] > 0 AND bbox[4] > 0;

ALTER TABLE silver.coco_annotations ADD COLUMN size_bucket VARCHAR;
UPDATE silver.coco_annotations
SET size_bucket = CASE WHEN area < 1024 THEN 'small'
                       WHEN area < 9216 THEN 'medium'
                       ELSE 'large' END;
