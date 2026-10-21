# Decisions

| Decision | Why | Alternative rejected |
|---|---|---|
| Baseline = May–Oct 2017 purchases | Six stable months before the Black Friday spike, with enough volume (23,373 orders). | Jan–Apr 2017: lower volume and a smaller marketplace. |
| Drop = Feb–Mar 2018 purchases | The two lowest-review months that share one cause (carrier transit). November 2017 has a different cause (seller handover), so it is kept separate. | One "bad months" bucket would mix two different problems. |
| Period by purchase date, not delivery date | The promise is set at purchase, so purchase date ties each order to the promise it was given. | Delivery date shifts late orders into later months and blurs the timing. |
| Latest review per order | 547 orders have two reviews; the latest one is the customer's final opinion. | Averaging both counts those orders twice. |
| Late = delivered after the estimated date | This is what the customer was promised at checkout. | A fixed "more than N days" rule ignores the promise. |
| Seller late = carrier pickup after the latest item shipping limit | The shipping limit is the seller's own deadline. Orders with several sellers use the latest limit (1,278 orders). | Per-item attribution needs item-level pickup dates, which the data does not have. |
| Midpoint (Shapley) decomposition | The parts add up exactly to the total change and do not depend on which period is the reference. | A one-sided split changes the shares depending on the reference period. |
| Repeat = another delivered order 1–365 days later, first orders before Sep 2017 | Every customer gets a full year to come back. Same-day orders are split baskets, not loyalty. | Counting all later orders favours early customers. |
| Normal-approximation CI for the repeat difference | Large groups (20,508 and 895), and the conclusion is about whether 0 lies inside the interval. | A bootstrap gives the same conclusion at more cost. |
