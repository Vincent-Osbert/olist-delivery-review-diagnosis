-- =============================================================================
-- 06  Do late first deliveries stop customers from coming back?
--
-- Business question  Beyond ratings, does a late first delivery cost Olist
--                    repeat customers?
-- Definitions
--   first order   a customer's earliest delivered order (customer_unique_id)
--   repeat_365d   another delivered order 1..365 days after the first one
--                 (same-day orders are split baskets, not loyalty)
--   cohort        first orders purchased before 2017-09-01, so every customer
--                 has a full 365-day follow-up window inside the data
-- Output grain    one row per first-order delivery status
-- Techniques      ROW_NUMBER, LEFT JOIN on customer history, BOOL_OR
-- =============================================================================
WITH ranked AS (
    SELECT customer_unique_id,
           purchased_at,
           is_late,
           row_number() OVER (PARTITION BY customer_unique_id ORDER BY purchased_at, order_id) AS order_rank
    FROM order_facts
),
first_orders AS (
    SELECT customer_unique_id, purchased_at AS first_purchase, is_late AS first_late
    FROM ranked
    WHERE order_rank = 1
      AND purchased_at < TIMESTAMP '2017-09-01'
),
repeats AS (
    SELECT f.customer_unique_id,
           coalesce(bool_or(date_diff('day', CAST(f.first_purchase AS DATE), CAST(o.purchased_at AS DATE))
                            BETWEEN 1 AND 365), false) AS repeat_365d
    FROM first_orders AS f
    LEFT JOIN order_facts AS o
           ON o.customer_unique_id = f.customer_unique_id
          AND o.purchased_at > f.first_purchase
    GROUP BY f.customer_unique_id
)
SELECT f.first_late,
       count(*)                                           AS customers,
       count(*) FILTER (WHERE r.repeat_365d)              AS repeat_customers,
       avg(CASE WHEN r.repeat_365d THEN 1.0 ELSE 0.0 END) AS repeat_rate
FROM first_orders AS f
JOIN repeats AS r USING (customer_unique_id)
GROUP BY f.first_late
ORDER BY f.first_late
