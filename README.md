# LocalReviews

## Data wrangling script
This repo now includes a normalization script that prepares the raw TSV export for low-code tools.

### Run
```bash
python scripts/wrangle_reviews.py
```

### Outputs
- `data/processed/reviews_normalized.csv` (cleaned app-ready table)
- `data/processed/wrangling_report.json` (quick data quality summary)

## Implementation guidance
See `IMPLEMENTATION_PLAN.md` for the app/tool recommendation and deployment flow.
