-- =============================================================================
-- 05  What if Olist had padded the delivery promise during the slowdown?
--
-- Business question  If the estimated delivery date shown at checkout had been
--                    k days later in Feb-Mar 2018, how many orders would still
--                    have been late, and what average review would that imply?
-- Assumptions (stated, not proven)
--   * Actual delivery dates do not change; only the promise moves.
--   * An order's review follows its late / on-time status, using the drop-period
--     average of each group. A longer promise may also lower conversion, which
--     this data cannot measure, so the result is an upper bound on the benefit.
-- Output grain       one row per buffer size k = 0..10 days
-- Techniques         range() series, CROSS JOIN, scalar CTE
-- =============================================================================
WITH drop_orders AS (
    SELECT days_vs_estimate, promised_days
    FROM order_facts
    WHERE period = 'drop'
),
group_reviews AS (
    SELECT avg(review_score) FILTER (WHERE is_late)     AS r_late,
           avg(review_score) FILTER (WHERE NOT is_late) AS r_on_time
    FROM order_facts
    WHERE period = 'drop'
),
simulated AS (
    SELECT b.range AS buffer_days,
           avg(CASE WHEN d.days_vs_estimate > b.range THEN 1.0 ELSE 0.0 END) AS late_rate,
           median(d.promised_days) + b.range                                  AS median_promised_days
    FROM range(0, 11) AS b
    CROSS JOIN drop_orders AS d
    GROUP BY b.range
)
SELECT s.buffer_days,
       s.late_rate,
       s.median_promised_days,
       s.late_rate * g.r_late + (1 - s.late_rate) * g.r_on_time AS implied_avg_review
FROM simulated AS s
CROSS JOIN group_reviews AS g
ORDER BY s.buffer_days
