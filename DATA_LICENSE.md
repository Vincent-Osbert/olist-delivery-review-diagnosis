# Data licence and attribution

This project analyses the **Brazilian E-Commerce Public Dataset by Olist**.

| Item | Value |
|---|---|
| Source | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce |
| Owner | Olist (Kaggle owner `olistbr`) |
| Licence | Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0), https://creativecommons.org/licenses/by-nc-sa/4.0/ |
| Version used | Kaggle dataset version 2, last updated 2021-10-01, downloaded 2026-10-21 |

What this means for the repository:

- The raw CSV files are **not** committed. `scripts/download_data.ps1` downloads them from Kaggle, and the loader checks the SHA-256 of each file before building the database.
- The aggregated results in `reports/` are derived from the dataset. They are shared for non-commercial, educational use, with attribution to Olist, under the same CC BY-NC-SA 4.0 terms.
- The MIT licence in `LICENSE` applies only to the code and original documentation written for this project.

Olist states on the Kaggle page that the data is real commercial data that has been anonymised, and that references to companies and partners in review text were replaced with names of Game of Thrones great houses.
