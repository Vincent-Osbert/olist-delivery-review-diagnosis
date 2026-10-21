-- =============================================================================
-- 01  Monthly satisfaction and delivery KPIs
--
-- Business question  When did customer satisfaction drop, and did delivery
--                    performance move with it?
-- Output grain       one row per purchase month
-- Techniques         GROUP BY, FILTER aggregates, MEDIAN
-- =============================================================================
SELECT purchase_month,
       count(*)                                                    AS delivered_orders,
       count(review_score)                                         AS reviewed_orders,
       avg(review_score)                                           AS avg_review,
       avg(review_score) FILTER (WHERE NOT is_late)                AS avg_review_on_time,
       avg(review_score) FILTER (WHERE is_late)                    AS avg_review_late,
       avg(CASE WHEN review_score <= 2 THEN 1.0 ELSE 0.0 END)
           FILTER (WHERE review_score IS NOT NULL)                 AS low_review_share,
       avg(CAST(is_late AS DOUBLE))                                AS late_rate,
       avg(CAST(seller_late AS DOUBLE))                            AS seller_late_rate,
       median(transit_days)                                        AS median_transit_days,
       median(promised_days)                                       AS median_promised_days
FROM order_facts
GROUP BY purchase_month
ORDER BY purchase_month
