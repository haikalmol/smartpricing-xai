# Changelog

## 1.0.2 — 2026-10-21

Deployment fix only. No change to the recommendation engine or the database.

- **Render startup crash fixed.** The v1.0.1 deploy crashed at import with
  `No module named 'psycopg'` because the `DATABASE_URL` set on Render used
  the `postgresql+psycopg://` scheme while only `psycopg2-binary` is
  installed. `app/database.py` now maps every `postgres://`,
  `postgresql://` and `postgresql+<driver>://` URL to
  `postgresql+psycopg2://`.

## 1.0.1 — 2026-10-19

Fixes from the pre-submission code audit. The scoring function
`compute_recommendation()` and its point values are unchanged; re-running
`ai/scripts/paper2_v2/engine_analysis.py` reproduces the paper's
`engine_results.json` exactly.

1. **HPP floor holds at approval time.** Updating a service's HPP expires its
   pending recommendations (new `expired` status). `/recommendations/current`
   replaces a pending suggestion that is below the current HPP, and
   `/respond` refuses approval (409) if `suggested_price < HPP`. The "Aman"
   box only shows when the suggestion is at or above HPP.
2. **External API failures degrade gracefully.** If OpenWeather or Geoapify
   fails, a neutral 0-point signal is used and the rationale says
   "data cuaca / kepadatan lokasi belum tersedia". Registration succeeds with
   empty coordinates when geocoding fails.
3. **"Setuju" applies the price.** Approving sets the service's listed price
   to the suggested price in the same transaction; the old price is stored in
   `recommendation.previous_price`.
4. **Calendar and timezone.** National holidays now come from the `holidays`
   package (Idul Fitri, Idul Adha, Maulid, etc., any year), and "today" is
   computed in `Asia/Jakarta` instead of server UTC.
5. **No price ratchet.** New `service.normal_price` (the owner's regular
   price) is the base every recommendation discounts from. Approval changes
   only `listed_price` (the price customers currently see), so repeated
   approvals no longer compound the price down toward HPP.
6. **Service editing.** New `PUT /services/{id}` (owner-only) edits name,
   normal price and listed price; omitted fields are unchanged. A price must
   be `>= HPP` (equality allowed), and a name-only edit is never rejected.
   Changing the normal price expires pending recommendations.
7. **"Ubah layanan" form.** The service detail screen shows "Harga normal"
   and "Harga saat ini" separately and lets the owner edit the name and
   normal price.
8. **Paper reproducibility and release housekeeping.** Paper 2 v2 analysis
   scripts and outputs in `ai/scripts/paper2_v2/`, README section
   "Reproducing the paper analyses", MIT `LICENSE`, and `.gitignore`
   coverage for `.env*`, `*.rar` and `.claude/`.

Database: run `alembic upgrade head` (migrations `c1a0e5f2d901`,
`d4b7a9c3e012`, `e7c2f1a8b345`).
