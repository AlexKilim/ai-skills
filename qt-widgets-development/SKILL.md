---
name: qt-widgets-development
description: Build or extend Qt 6 Widgets desktop interfaces using AlexKilim's shared widgets, Fusion palette and icons. Apply instrument-display rules when the screen presents measurements, equipment state or commands.
---

For a Qt Widgets project, inspect the existing theme and component usage. Shared widgets come from two libraries, chosen by weight:

- light, Qt-only widgets, the theme and icons: the [qt-widgets catalog](https://github.com/AlexKilim/qt-widgets), CMake target `akwidgets::widgets`;
- heavy widgets (QCustomPlot under GPL, `PlotWidget`, `PlotMarkers`): `sasha/qt-widgets-ext` on the local Gitea, target `akext::widgets`, headers `<akext/...>`.

Consult each library's gallery before implementing a matching component. Take shared widget code from these two libraries; a new shared widget goes into the one matching its weight. Link each library at a pinned revision. A project that uses both declares akwidgets first, so its revision wins. Until a new revision is pushed, build against the local clone with `FETCHCONTENT_SOURCE_DIR_AKWIDGETS` or `FETCHCONTENT_SOURCE_DIR_QT_WIDGETS_EXT`. Reuse `StatusChip` for compact labeled status fields. For a new app without an established theme, call `akwidgets::theme::apply()` after constructing QApplication and before creating widgets or plots. Let widgets inherit the application palette.

Choose colors by role. Give each color-coded state a visible cue that distinguishes it, such as a label, a different shape, or a slash across a blocked antenna. Supplement the visible cue with an accessible name or description for assistive technology. Use the existing gallery artwork for issue severity, recording, connectivity, antenna, satellites and Ethernet. Keep protocol decoding, thresholds and device-specific state descriptions in the consuming application. Red Tx and green Rx describe radio direction; select severity separately.

When adding or changing screens or controls, apply [gui-development](../gui-development/SKILL.md) for layout clarity, tooltips, and state-dependent actions.

For live measurements, distinguish zero, missing, stale and last measured values. Derive the freshness limit from the relevant data stream; unrelated traffic cannot refresh it. Keep command acceptance distinct from confirmation by fresh equipment state. On reconnect, clear pending actions and activity baselines. Verify the states relevant to the change, including loss and recovery of data, using an offscreen interaction test where practical.

Verify visible changes with the application's built-in dump mode. `--dump <dir>` runs offscreen, grabs the named windows with `QWidget::grab`, writes plot data as text and exits. `--settings <ini>` reads `QSettings` in `IniFormat` from that file instead of the registry. Ship the offscreen platform plugin with the bundle. Compare before and after dumps made from the same inputs and settings with the project's comparison script. If the mode is missing, propose adding it to the application rather than writing a one-off screenshot driver.

Use the existing project's preferences when extending a screen. A candidate for changing a shared library or these instructions goes through user confirmation before editing or publication.
