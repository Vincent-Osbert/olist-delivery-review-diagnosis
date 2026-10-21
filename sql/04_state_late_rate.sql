-- =============================================================================
-- 04  Which customer states were hit hardest?
--
-- Business question  Was the slowdown national or concentrated? Where should
--                    operations act first?
-- Output grain       one row per customer state with >= 100 orders in the drop
--                    period, sorted by extra late orders (volume x rate change)
-- Techniques         FILTER aggregates, derived metric, window SUM OVER ()
-- =============================================================================
WITH by_state AS (
    SELECT customer_state,
           count(*) FILTER (WHERE period = 'baseline')                     AS base_orders,
           count(*) FILTER (WHERE period = 'drop')                         AS drop_orders,
           avg(CAST(is_late AS DOUBLE)) FILTER (WHERE period = 'baseline') AS base_late_rate,
           avg(CAST(is_late AS DOUBLE)) FILTER (WHERE period = 'drop')     AS drop_late_rate,
           median(transit_days) FILTER (WHERE period = 'baseline')         AS base_median_transit,
           median(transit_days) FILTER (WHERE period = 'drop')             AS drop_median_transit,
           median(promised_days) FILTER (WHERE period = 'drop')            AS drop_median_promised
    FROM order_facts
    GROUP BY customer_state
)
SELECT *,
       drop_late_rate - base_late_rate                              AS late_rate_change,
       drop_orders * (drop_late_rate - base_late_rate)              AS extra_late_orders,
       drop_orders * (drop_late_rate - base_late_rate)
           / sum(drop_orders * (drop_late_rate - base_late_rate)) OVER () AS share_of_extra_late
FROM by_state
WHERE drop_orders >= 100
ORDER BY extra_late_orders DESC
