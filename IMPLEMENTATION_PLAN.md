# Recommended Tooling for LocalReviews

## Recommendation
Use **Glide** as the front-end app, with **Google Sheets** as your storage layer.

### Why Glide (for your constraints)
- Better UI/UX than Looker for browsing and filtering records.
- Works well with a Google Sheet backend.
- Supports search, filters, detail views, and forms for new submissions.
- Can be shared as a public app/link for a small audience.
- Fast setup with little to no code.

## Proposed Architecture
- **Source of truth**: Google Sheet (one normalized table for reviews).
- **Public app**: Glide app connected to that sheet.
- **Submission path**: Glide form (or Google Form feeding the same sheet).
- **Optional moderation**: `status` column (`pending`, `approved`, `rejected`) with app views filtered to `approved`.

## Data Wrangling Plan (before connecting Glide)
Your current dataset has mixed formatting and free-text values. Normalize into a clean tabular structure:

### 1) Core columns to keep
- `review_id` (generated)
- `restaurant_name`
- `city`
- `state`
- `review_date`
- `reviewer`
- `sandwich_type`
- `price_usd`
- `overall_score_numeric` (0-10)
- `overall_score_label` (e.g., Good, Outstanding)
- `value_score`
- `bread_type`
- `condiments`
- `beef_rareness`
- `packaging`
- `comments`
- `photo_ref`
- `status`
- `created_at`

### 2) Normalize inconsistent values
- Standardize city/state capitalization and spacing.
- Parse dates to ISO (`YYYY-MM-DD`) where possible.
- Convert currency text to numeric decimal in `price_usd`.
- Keep numeric score and label score in separate fields.
- Split multi-review rows into one row per review when needed.
- Trim whitespace and remove blank lines.

### 3) Add controlled vocab columns for filtering
- `cuisine` or `style` (if needed later)
- `price_band` (`$`, `$$`, `$$$`)
- `is_three_way` (boolean)
- `beef_size_class` (`junior`, `regular`, `super`, `unknown`)

### 4) Preserve raw details safely
- Keep original long notes in `comments`.
- If parsing fails for a field, preserve original text in a backup raw column (`raw_price`, `raw_date`, etc.) until cleanup is complete.

## Glide App Setup (high level)
1. Create a new Glide app from the cleaned Google Sheet.
2. Build tabs:
   - **All Reviews** (search + filter)
   - **Top Rated** (sorted by score/value)
   - **Add Review** (form)
3. Add filters:
   - city, price band, score threshold, reviewer, sandwich type.
4. Add moderation:
   - show only `status = approved` in public lists.
5. Add a simple “How ratings work” static page.

## Free-tier/limits note
If Glide free-tier limits become restrictive, migrate the exact same cleaned table to:
- Softr + Airtable, or
- Baserow + public page
without major schema changes.

## Decision Summary
For your goals (few users, free, easy, no required accounts for visitors),
**Glide + Google Sheets** is the best first implementation.
