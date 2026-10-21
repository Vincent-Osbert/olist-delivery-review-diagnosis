-- =============================================================================
-- 02  How much of the review drop comes from more late orders?
--
-- Business question  Average review fell from the baseline (May-Oct 2017) to
--                    Feb-Mar 2018. Did more orders arrive late (mix), or did
--                    customers rate the same kind of order worse (within)?
-- Method             avg_review = p_late * r_late + (1 - p_late) * r_on_time.
--                    Midpoint (Shapley) split of the change:
--                      mix_effect            = (p1 - p0) * mean(gap0, gap1),
--                                              gap = r_late - r_on_time
--                      on_time_within_effect = (1 - mean(p0, p1)) * (r_on1 - r_on0)
--                      late_within_effect    = mean(p0, p1) * (r_late1 - r_late0)
--                    The three parts add up exactly to total_change.
-- Population         reviewed delivered orders
-- Techniques         CTE, FILTER aggregates, self-join of two periods
-- =============================================================================
WITH per_period AS (
    SELECT period,
           count(*)                                         AS reviewed_orders,
           avg(CAST(is_late AS DOUBLE))                     AS p_late,
           avg(review_score) FILTER (WHERE is_late)         AS r_late,
           avg(review_score) FILTER (WHERE NOT is_late)     AS r_on_time,
           avg(review_score)                                AS avg_review
    FROM order_facts
    WHERE review_score IS NOT NULL
      AND period IN ('baseline', 'drop')
    GROUP BY period
),
pair AS (
    SELECT b.reviewed_orders AS base_orders, d.reviewed_orders AS drop_orders,
           b.p_late AS p0, d.p_late AS p1,
           b.r_late AS rl0, d.r_late AS rl1,
           b.r_on_time AS ro0, d.r_on_time AS ro1,
           b.avg_review AS avg0, d.avg_review AS avg1
    FROM per_period AS b
    JOIN per_period AS d ON b.period = 'baseline' AND d.period = 'drop'
)
SELECT *,
       avg1 - avg0                                 AS total_change,
       (p1 - p0) * ((rl0 - ro0) + (rl1 - ro1)) / 2 AS mix_effect,
       (1 - (p0 + p1) / 2) * (ro1 - ro0)           AS on_time_within_effect,
       ((p0 + p1) / 2) * (rl1 - rl0)               AS late_within_effect
FROM pair
