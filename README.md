# Why Olist's Customer Reviews Dropped in Early 2018

**A root-cause analysis in SQL (DuckDB) on Olist's public dataset of real, anonymized orders from a Brazilian e-commerce marketplace (96,203 delivered orders).**

## Ringkasan untuk HR dan pembaca non-IT

**Masalahnya.** Rating pelanggan sebuah marketplace di Brasil turun dari 4,25 ke 3,85. Apa penyebabnya, dan apa yang harus diperbaiki lebih dulu?

**Yang saya kerjakan.** Menganalisis 96.203 order dengan SQL (DuckDB), memecah penurunan rating ke faktor-faktornya (dekomposisi Shapley), lalu menelusuri keterlambatan sampai ke kurir dan wilayah.

**Hasilnya.** Naiknya order yang telat (4,2% ke 18,8%) menjelaskan 63% penurunan rating. Penyebab utamanya waktu transit kurir yang melambat, terutama di tiga negara bagian yang memegang 59% tambahan order telat. Rekomendasi: pantau transit mingguan per wilayah, buat janji waktu kirim dinamis, dan perbaiki tiga jalur itu lebih dulu.

**Gunanya di perusahaan.** Ini pekerjaan harian data analyst: ketika KPI turun (penjualan, NPS, kredit macet), cari penyebabnya dengan SQL, ukur porsi tiap penyebab, dan beri rekomendasi yang bisa langsung dikerjakan.

**Kemampuan yang terbukti.** SQL (CTE, window function) · analisis akar masalah KPI · dekomposisi metrik · rekomendasi bisnis.

## The question

Olist's average review score held near 4.25 out of 5 through mid-2017. For orders placed in February and March 2018 it fell to 3.85, and March 2018 was the worst month in the data (3.81). Reviews feed seller ratings and marketplace trust, so operations needs to know: **what broke, where, and what should be fixed first?**

## The answer in four lines

1. **Most of the drop lines up with more late deliveries.** The share of orders delivered after the promised date jumped from 4.2% to 18.8%. In that period a late order was rated 2.2 on average and an on-time one 4.2, so the extra late orders account for **63%** of the review decline.
2. **Carrier transit slowed, but the promise did not change.** Median time from carrier pickup to delivery rose from 7.1 to 10.6 days (the 90th percentile from 15 to 28 days). Meanwhile, the delivery time promised at checkout stayed at 22.7 days. Sellers handed parcels over late a little more often (7.5% → 10.3% of orders). Even if every one of those extra delays had turned into a late delivery, it would cover at most 19% of the rise in late orders.
3. **Three states took most of the hit.** Rio de Janeiro (late rate 5% → 36%), São Paulo and Minas Gerais hold **59%** of the extra late orders nationwide.
4. **Padding the promise is not enough on its own.** Adding 7 days to every promised date would cut late orders to 9.4%. The implied average review would only recover to about 4.03, still below the 4.25 baseline. The durable fix is faster delivery in the affected lanes.

When transit time returned to normal (6.1 days in April–July 2018), the late rate fell back to 4.9% and reviews recovered to 4.2–4.3.

## Evidence

### 1. Reviews dropped when late deliveries spiked

![Monthly review vs late rate](reports/figures/01_review_vs_late.png)

Two dips stand out. November 2017 is Black Friday volume, and there sellers were the bottleneck (seller late-handover rate 12.9%). The February–March 2018 dip is larger and has a different cause, examined below.

### 2. Most of the drop is "more orders arrived late"

![Decomposition](reports/figures/02_review_drop_decomposition.png)

Average review = share late × review of late orders + share on time × review of on-time orders. I split the −0.41 change between the baseline (May–Oct 2017) and the drop (Feb–Mar 2018) with a midpoint (Shapley) decomposition, so the three parts add up exactly:

| Driver | Effect | Share |
|---|---:|---:|
| More orders arrived late (mix) | −0.26 | 63% |
| On-time orders rated slightly lower (4.31 → 4.21) | −0.09 | 22% |
| Late orders rated even lower (2.78 → 2.22) | −0.06 | 16% |

Late orders also got later: the median delay of a late order grew from 5.6 to 7.0 days, which fits their lower scores.

### 3. The delay came mostly from carrier transit, not from sellers or promises

![Delay source](reports/figures/03_delay_source.png)

| Period | Late rate | Median transit | 90th pct transit | Median promise | Orders with late seller handover |
|---|---:|---:|---:|---:|---:|
| Baseline (May–Oct 2017) | 4.2% | 7.1 days | 15.1 days | 22.7 days | 7.5% |
| Drop (Feb–Mar 2018) | 18.8% | 10.6 days | 27.7 days | 22.7 days | 10.3% |
| Recovery (Apr–Jul 2018) | 4.9% | 6.1 days | 15.2 days | 22.6 days | 7.0% |

The promise is the estimated date shown at checkout. It did not adapt when transit times grew, so on-time delivery collapsed. The data has no carrier field, so "carrier transit" means the time between carrier pickup and delivery; it cannot say which carrier slowed down or why.

### 4. Where to act first

![States](reports/figures/04_state_extra_late.png)

"Extra late orders" = orders in Feb–Mar 2018 × (late rate then − late rate in the baseline), as a share of the net total over all states. Rio de Janeiro alone accounts for 28%. Its median transit doubled, from 8.0 to 16.1 days.

### 5. What a padded promise would and would not buy

![Promise buffer](reports/figures/05_promise_buffer.png)

This simulation keeps the actual delivery dates and moves only the promised date. It assumes each order's review follows its late/on-time status. A longer promise probably also lowers conversion at checkout, which this data cannot measure, so treat these numbers as the most a buffer could achieve.

### 6. Did late first deliveries cost repeat customers?

Of customers whose first order arrived on time, 3.37% bought again within a year, against 2.46% after a late first order. The difference is 0.9 points, with a 95% confidence interval of −0.1 to +2.0 points, based on only 895 late first orders. **The data does not show a clear repeat-purchase effect.** Repeat buying on Olist is low for every customer (about 3%), so the measurable cost of late deliveries is the review score, not lost repeat customers.

## Recommendations

1. **Watch carrier transit time weekly, per state.** It is visible as soon as parcels arrive, before the reviews for those orders are written. When a state's median transit rises well above its recent norm, flag the lane.
2. **Make the promised date dynamic.** Update the checkout estimate for a flagged state from the latest transit times rather than a fixed rule. The simulation shows this helps, but alone it recovers less than half of the lost review points.
3. **Review the delivery lanes into Rio de Janeiro, São Paulo and Minas Gerais first** (carrier contracts, backup carriers, hub capacity). These three states hold 59% of the extra late orders, so this is where delivery work pays off most.
4. **Do not move retention budget because of this incident.** There is no clear evidence that late deliveries reduced repeat purchases. Spend the effort on delivery reliability instead.

## Data

- **Source:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) on Kaggle: real, anonymized commercial orders from 2016–2018, published by Olist. License CC BY-NC-SA 4.0.
- **Scope:** delivered orders with a delivery date, purchased January 2017 – August 2018 (96,203 orders). 2016 and September–October 2018 hold too few orders to analyse.
- **Integrity checks:** the loader verifies each raw file's SHA-256 and the published row counts of all 9 tables before building the database (`reports/data_quality.json`).

## SQL techniques used

CTEs, window functions (`ROW_NUMBER`, `SUM() OVER ()`), `FILTER` aggregates, `MEDIAN`/`QUANTILE_CONT`, self-joins across periods, a generated series for the what-if simulation, and a shared temp view (`sql/00_order_facts.sql`). Each query file starts with its business question, definitions and assumptions.

| File | Question |
|---|---|
| `sql/01_monthly_satisfaction.sql` | When did reviews drop, and did delivery move with them? |
| `sql/02_review_drop_decomposition.sql` | How much of the drop comes from more late orders? |
| `sql/03_delay_source.sql` | Seller, carrier, or promise? |
| `sql/04_state_late_rate.sql` | Which states were hit hardest? |
| `sql/05_promise_buffer_simulation.sql` | What would a padded promise have changed? |
| `sql/06_repeat_after_first_order.sql` | Do late first deliveries reduce repeat purchases? |

## How I worked

I built this project with an AI coding assistant (Claude Code), which wrote most of the code and prose under my direction. I chose the dataset and the business question. A separate AI review pass then challenged the claims, and the fixes are visible in the commit history. Every design decision and the reason for it is in [docs/DECISIONS.md](docs/DECISIONS.md), and every number in this README can be regenerated from the raw data with the commands below.

## How to run

```powershell
py -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File scripts/download_data.ps1   # ~45 MB, no Kaggle login needed
py run_analysis.py      # builds data/olist.duckdb, runs every query, writes reports/
py -m pytest -q         # 15 tests: hand-checked SQL logic on a tiny dataset + checks on the real data
```

Every number in this README comes from `reports/key_metrics.json` (each metric with its definition and source file) or from the query results in `reports/results/`.

## Project structure

```
sql/        one file per business question (00 = shared order-level view)
src/        loader + data quality, query runner, metrics, charts
reports/    results/*.csv, figures/*.png, key_metrics.json, data_quality.json
tests/      synthetic dataset with hand-derived answers, plus real-data checks
docs/       DECISIONS.md, LIMITATIONS.md
```

See [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for what this analysis cannot prove.
