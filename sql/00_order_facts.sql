-- =============================================================================
-- 00  order_facts: one row per delivered order, shared by every analysis query
--
-- Grain     one delivered order with a customer delivery date
-- Window    purchases 2017-01-01 .. 2018-08-31 (steady volume; 2016 and
--           Sep-Oct 2018 hold too few orders)
-- Columns
--   is_late           delivered after the estimated date shown at checkout
--   seller_late       seller handed the parcel to the carrier after the latest
--                     shipping_limit_date of the order's items
--   promised_days     purchase -> estimated delivery date
--   transit_days      carrier pickup -> delivery to the customer
--   days_vs_estimate  delivery - estimated date in days (> 0 = late)
--   review_score      latest review of the order (547 orders have two reviews)
--   period            baseline = May-Oct 2017, drop = Feb-Mar 2018,
--                     recovery = Apr-Jul 2018, other = remaining months
-- =============================================================================
CREATE OR REPLACE TEMP VIEW order_facts AS
WITH latest_review AS (
    SELECT order_id, review_score
    FROM (
        SELECT order_id,
               review_score,
               row_number() OVER (
                   PARTITION BY order_id
                   ORDER BY review_answer_timestamp DESC, review_creation_date DESC, review_id DESC
               ) AS rn
        FROM order_reviews
    )
    WHERE rn = 1
),
item_limits AS (
    SELECT order_id, max(shipping_limit_date) AS shipping_limit
    FROM order_items
    GROUP BY order_id
)
SELECT o.order_id,
       c.customer_unique_id,
       c.customer_state,
       o.order_purchase_timestamp                                         AS purchased_at,
       CAST(date_trunc('month', o.order_purchase_timestamp) AS DATE)      AS purchase_month,
       CASE
           WHEN o.order_purchase_timestamp >= TIMESTAMP '2017-05-01'
            AND o.order_purchase_timestamp <  TIMESTAMP '2017-11-01' THEN 'baseline'
           WHEN o.order_purchase_timestamp >= TIMESTAMP '2018-02-01'
            AND o.order_purchase_timestamp <  TIMESTAMP '2018-04-01' THEN 'drop'
           WHEN o.order_purchase_timestamp >= TIMESTAMP '2018-04-01'
            AND o.order_purchase_timestamp <  TIMESTAMP '2018-08-01' THEN 'recovery'
           ELSE 'other'
       END                                                                AS period,
       o.order_delivered_customer_date > o.order_estimated_delivery_date  AS is_late,
       o.order_delivered_carrier_date  > il.shipping_limit                AS seller_late,
       date_diff('second', o.order_purchase_timestamp, o.order_estimated_delivery_date) / 86400.0
                                                                          AS promised_days,
       date_diff('second', o.order_delivered_carrier_date, o.order_delivered_customer_date) / 86400.0
                                                                          AS transit_days,
       date_diff('second', o.order_estimated_delivery_date, o.order_delivered_customer_date) / 86400.0
                                                                          AS days_vs_estimate,
       lr.review_score
FROM orders AS o
JOIN customers AS c          ON c.customer_id = o.customer_id
LEFT JOIN item_limits AS il  ON il.order_id = o.order_id
LEFT JOIN latest_review AS lr ON lr.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_purchase_timestamp >= TIMESTAMP '2017-01-01'
  AND o.order_purchase_timestamp <  TIMESTAMP '2018-09-01'
