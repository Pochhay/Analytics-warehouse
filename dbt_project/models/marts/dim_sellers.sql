WITH seller_items AS (
    SELECT
        oi.seller_id,
        COUNT(*) AS total_line_items,
        COUNT(DISTINCT CASE WHEN oi.is_delivered THEN oi.order_id END) AS delivered_orders,
        ROUND(SUM(CASE WHEN oi.is_delivered THEN oi.item_revenue_usd + oi.freight_usd ELSE 0 END), 2) AS total_revenue_usd
    FROM {{ ref('int_order_items_enriched') }} oi
    GROUP BY oi.seller_id
),
seller_online_orders AS (
    SELECT DISTINCT
        oi.seller_id,
        oi.order_id
    FROM {{ ref('int_order_items_enriched') }} oi
    WHERE oi.is_delivered
      AND oi.channel = 'Online Delivery'
),
seller_sla AS (
    SELECT
        so.seller_id,
        COUNT(DISTINCT so.order_id) AS online_delivered_orders,
        SUM(CASE WHEN o.days_late > 0 THEN 1 ELSE 0 END) AS late_shipment_count,
        ROUND(
            100.0 * SUM(CASE WHEN o.days_late > 0 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0),
            2
        ) AS late_shipment_rate_pct,
        ROUND(AVG(CASE WHEN o.days_late > 0 THEN CAST(o.days_late AS DOUBLE) ELSE 0.0 END), 2) AS avg_days_late,
        ROUND(AVG(CAST(o.review_score AS DOUBLE)), 2) AS avg_review_score,
        ROUND(
            100.0 * SUM(CASE WHEN o.review_score = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(o.review_score), 0),
            2
        ) AS one_star_rate_pct
    FROM seller_online_orders so
    INNER JOIN {{ ref('int_orders_enriched') }} o
        ON so.order_id = o.order_id
    GROUP BY so.seller_id
)
SELECT
    s.seller_id,
    s.seller_name,
    s.branch_id,
    s.branch_city,
    s.seller_province,
    s.seller_type,
    s.sla_target_days,
    COALESCE(si.total_line_items, 0) AS total_line_items,
    COALESCE(si.delivered_orders, 0) AS delivered_orders,
    COALESCE(si.total_revenue_usd, 0.0) AS total_revenue_usd,
    COALESCE(sl.online_delivered_orders, 0) AS online_delivered_orders,
    COALESCE(sl.late_shipment_count, 0) AS late_shipment_count,
    COALESCE(sl.late_shipment_rate_pct, 0.0) AS late_shipment_rate_pct,
    COALESCE(sl.avg_days_late, 0.0) AS avg_days_late,
    sl.avg_review_score,
    COALESCE(sl.one_star_rate_pct, 0.0) AS one_star_rate_pct
FROM {{ ref('stg_sellers') }} s
LEFT JOIN seller_items si
    ON s.seller_id = si.seller_id
LEFT JOIN seller_sla sl
    ON s.seller_id = sl.seller_id
ORDER BY s.seller_id
