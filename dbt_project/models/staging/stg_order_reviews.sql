WITH dedup_review_id AS (
    SELECT
        TRIM(review_id) AS review_id,
        TRIM(order_id) AS order_id,
        CAST(TRIM(review_score) AS INTEGER) AS review_score,
        NULLIF(TRIM(review_comment), '') AS review_comment,
        TRY_CAST(REPLACE(NULLIF(TRIM(review_created_ts), ''), '/', '-') AS TIMESTAMP) AS review_created_ts
    FROM {{ source('raw', 'raw_order_reviews') }}
    WHERE review_id IS NOT NULL
      AND order_id IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY TRIM(review_id)
        ORDER BY TRY_CAST(REPLACE(NULLIF(TRIM(review_created_ts), ''), '/', '-') AS TIMESTAMP) DESC NULLS LAST
    ) = 1
)
-- Keep latest review per order_id to guarantee 1:1 join with fact_orders
SELECT
    review_id,
    order_id,
    review_score,
    review_comment,
    review_created_ts
FROM dedup_review_id
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY review_created_ts DESC NULLS LAST, review_id DESC
) = 1
