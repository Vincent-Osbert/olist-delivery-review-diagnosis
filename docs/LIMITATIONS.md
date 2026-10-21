# Limitations

1. **Observational data.** The decomposition shows how much of the review change lines up with more late orders. It does not prove that a late delivery causes a low review, although late orders score lower than on-time orders in every one of the 20 months (by 0.8 to 2.4 points).
2. **No carrier field.** Olist does not say which carrier handled an order, so "carrier slowdown" means longer pickup-to-delivery time. The data cannot say why carriers slowed in February–March 2018 or which carrier was responsible.
3. **The promise simulation is an upper bound.** It holds actual delivery dates fixed and assumes reviews follow late/on-time status. Customers may convert less or rate differently when shown a longer promise; neither effect is in the data.
4. **Review score is ordinal.** Averages treat 1–5 as evenly spaced. The low-review share (1–2 stars) in `01_monthly_satisfaction.csv` moves the same way: 10% in the baseline, 19–21% in the drop.
5. **Repeat purchases are rare.** Only 895 customers in the cohort had a late first order. An effect smaller than about 2 percentage points cannot be ruled out.
6. **No revenue link.** The data has no conversion or traffic, so the cost of lower reviews in lost sales cannot be estimated here.
7. **Anonymized sample.** Olist published a sample of its orders, not the full history, and replaced store names in review text.
