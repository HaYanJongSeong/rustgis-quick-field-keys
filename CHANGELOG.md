# Changes

## 0.1.0 — 2026-11-17

First published release, official-SDK supported scope.

- Navigates a designated vector layer with first/previous/next/last, zoom, and a restored previous
  selection and view.
- Typed presets in nine slots, applied by command and number shortcut, with NULL support and a
  unique identity field that guards against a changed row.
- SQL filter with a single `↻` refresh, intersecting "selected only" instead of replacing the
  selection.
- Inline attribute editing with per-field plugin locks, displayed-column chooser, and idempotent
  source state checks.
- Feature Undo for this plugin's own edit groups only, capped at 4,000 UTF-8 bytes and cleared by
  Save, a target change or a navigation rebuild.
- Save writes the designated layer's original SHP/GeoJSON source immediately, without a
  confirmation dialog; it is not project Save.
- Refuses layers over 10,000 features rather than degrading.

Known limits at release: no trailing per-column lock icon (separate checkboxes are interim), no
QGIS-style expression editor, no user acceptance testing, and no verification on Linux, macOS, the
web app or RustGIS versions other than 0.7.0. See `README.md` and `AGENTS.md`.
