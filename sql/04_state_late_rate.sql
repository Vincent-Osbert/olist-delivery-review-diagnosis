-- =============================================================================
-- 04  Which customer states were hit hardest?
--
-- Business question  Was the slowdown national or concentrated? Where should
--                    operations act first?
-- Definitions
--   extra_late_orders    drop-period orders x (drop late rate - baseline late rate)
--   share_of_extra_late  extra_late_orders / sum over ALL states (net of states
--                        that improved), so small states stay in the denominator
-- Output grain       one row per customer state with >= 100 orders in the drop
--                    period, sorted by extra late orders
-- Techniques         FILTER aggregates, window SUM OVER () before filtering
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
),
scored AS (
    SELECT *,
           drop_late_rate - base_late_rate                              AS late_rate_change,
           drop_orders * (drop_late_rate - base_late_rate)              AS extra_late_orders,
           sum(drop_orders * (drop_late_rate - base_late_rate)) OVER () AS all_states_extra_late
    FROM by_state
    WHERE base_late_rate IS NOT NULL
      AND drop_late_rate IS NOT NULL
)
SELECT * EXCLUDE (all_states_extra_late),
       extra_late_orders / all_states_extra_late AS share_of_extra_late
FROM scored
WHERE drop_orders >= 100
ORDER BY extra_late_orders DESC
