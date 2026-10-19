# Changelog

## 1.0.1 — 2026-10-19

Fixes from the pre-submission code audit. The scoring function
`compute_recommendation()` and its point values are unchanged.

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
   `recommendation.previous_price`. New `PUT /services/{id}` edits name and
   price (price > 0 and > HPP).
4. **Calendar and timezone.** National holidays now come from the `holidays`
   package (Idul Fitri, Idul Adha, Maulid, etc., any year), and "today" is
   computed in `Asia/Jakarta` instead of server UTC.

Database: run `alembic upgrade head` (migrations `c1a0e5f2d901`,
`d4b7a9c3e012`).
