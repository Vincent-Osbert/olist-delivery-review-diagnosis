-- =============================================================================
-- 03  Where did the delay come from: seller, carrier, or the promise?
--
-- Business question  Late deliveries jumped in Feb-Mar 2018. Did sellers ship
--                    late, did carriers take longer, or did Olist promise
--                    shorter delivery times?
-- Readings
--   seller_late_share_of_late  late orders whose seller missed the handover limit
--   median / p90 transit_days  carrier pickup -> customer
--   median_promised_days       delivery time promised at checkout
-- Output grain       one row per period
-- Techniques         FILTER aggregates, MEDIAN, QUANTILE_CONT
-- =============================================================================
SELECT period,
       count(*)                                                AS delivered_orders,
       avg(CAST(is_late AS DOUBLE))                            AS late_rate,
       avg(CAST(seller_late AS DOUBLE))                        AS seller_late_rate,
       avg(CAST(seller_late AS DOUBLE)) FILTER (WHERE is_late) AS seller_late_share_of_late,
       median(transit_days)                                    AS median_transit_days,
       quantile_cont(transit_days, 0.9)                        AS p90_transit_days,
       median(promised_days)                                   AS median_promised_days,
       median(days_vs_estimate) FILTER (WHERE is_late)         AS median_days_late
FROM order_facts
WHERE period <> 'other'
GROUP BY period
ORDER BY CASE period WHEN 'baseline' THEN 1 WHEN 'drop' THEN 2 ELSE 3 END
