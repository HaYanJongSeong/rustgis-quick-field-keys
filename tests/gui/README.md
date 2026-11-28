# GUI verification

The automated tests (`tests/*.py`) run the plugin through `rustgis-cli` and cover host behaviour.
They cannot see the panel. This folder holds the read-only observation helper used for the visual
checks, so a new session does not have to re-invent it.

## What is here

`observe.ps1` walks the UI Automation tree of a running RustGIS window and prints JSON: every
control's name, type, automation id, enabled state, off-screen flag and on-screen bounds. It does
not click, type, resize or save anything.

```powershell
pwsh -NoProfile -File tests/gui/observe.ps1                 # any RustGIS main window
pwsh -NoProfile -File tests/gui/observe.ps1 -ProcessId 1234 # one specific window
```

It exits 1 with `{"error":"no RustGIS window found"}` when the app is not running, rather than
printing an empty success.

## Preconditions

- RustGIS 0.7.0 desktop on Windows, with this plugin enabled and its panel opened.
- One vector layer prepared in the panel. `tests/fixtures/columns-properties.geojson` gives the
  `note`, `rank`, `status` and `uid` property names the suites expect; build a real layer with
  those fields if you need the same shape.
- Nothing else is verified for you: this is an observation tool, not a test.

## What a release check must establish

Run this and read the output, or look at the screen, and confirm each item. Anything you did not
observe stays unclaimed.

1. Panel order: designating the layer, then filter and selection scope, then navigation, then
   zoom, then editing, then attributes.
2. The refresh button labelled `↻` is the only way to apply a filter. No long "apply filter /
   reload" control exists.
3. No simple field/operator/value condition dialog is reachable from the panel or the ribbon. The
   QGIS-style expression editor is not implemented and must not be simulated by that dialog.
4. Column visibility is chosen from the eye-icon chooser, and hiding a column leaves its value,
   preset and lock untouched.
5. Save writes the designated layer's original file immediately, with no confirmation dialog, and
   is distinct from project Save. Check the file on disk afterwards, not just the status text.
6. Feature Undo restores the value changed by the plugin, and is disabled after Save.
7. Light and dark themes at 1280×800 and 1440×900: no clipped labels, no overlapping panes, the
   lock checkboxes and the closing save note reachable by scrolling.
8. Keyboard: Tab and Shift+Tab move focus, Enter activates, and focus is visible on the focused
   control.

Record what you saw, at which size and theme, and which build hash. A screenshot alone proves only
what is visible in it.

## History

These checks were done on the 0.1.0 build (`f9cb5610…`) on Windows with RustGIS 0.7.0, using an
earlier throwaway version of this helper that was not kept. The helper here is the same idea in a
smaller, read-only form; it has been syntax-checked and its "no window" path exercised, but it has
not yet been used for a full release pass. Do not describe it as having done so.
