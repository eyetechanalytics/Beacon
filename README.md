# Beacon

Beacon is a free, accessibility-first keyboard shortcut reference for Windows, built with AutoHotkey v2. Press one hotkey to open categorized shortcut guides, or another to see the shortcuts for the app or website you are using right now. Guides are written to read well with screen readers.

**Version:** 4.7
**Languages:** English and Spanish
**Platform:** Windows 10 and 11
**Website:** https://eyetechanalytics.com/beacon/

## Hotkeys

- **Windows + Shift + H:** open the Beacon menu
- **Windows + Shift + K:** show shortcuts for the focused app or website
- **Backtick + 1 / Backtick + 2:** legacy equivalents of the two hotkeys above

## What is in 4.7

- **Spanish.** Menus, windows, messages and every guide are available in Spanish. Beacon can follow the Windows display language or use the language chosen in Settings. The Spanish text has not yet been reviewed by a native speaker.
- **Downloadable languages.** Settings has a "Get more languages" button, so languages added later do not need a new version of Beacon.
- **Settings in tabs**, with a "Check for updates now" button.
- **Safer updates.** An update replaces the copy you are running and keeps your settings and downloaded languages. If it cannot be installed, the version you had starts again.
- **GPL version 2.** Beacon is now free software under the GNU General Public License, version 2.

## Coverage

Over 100 guides: JAWS, NVDA, Narrator, ZoomText, Fusion, Windows Magnifier, Voice Access, Dragon, Read&Write, Kurzweil, SuperNova; Microsoft 365 desktop and web apps; Google Workspace; LibreOffice; browsers; Windows built-in apps; and common communication, media and creative tools.

## Install

- **Program:** download `Beacon.exe` and run it. The executable is code-signed by EyeTech Analytics LLC.
- **Script:** install [AutoHotkey v2](https://www.autohotkey.com/), download `Beacon.zip`, extract it, and run `Beacon.ahk`. The script needs `Beacon.ahk`, `content.ahk`, `i18n.ahk` and `lang_es.ahk` in the same folder.

## Building and translating

- `tools/Compile-Beacon.ps1` compiles `Beacon.ahk` to `Beacon.exe` with Ahk2Exe.
- Translations live in `lang/<code>/` as JSON keyed by the English text. `python tools/build_lang.py build` turns them into `lang_<code>.ahk` (built in) and a downloadable pack.
- `python tools/build_nvda_addon.py` generates the NVDA add-on's data from the same source.

## NVDA add-on

Beacon is also available as an add-on for the NVDA screen reader, with the same guides in English and Spanish. Press NVDA+Alt+B for the focused app or NVDA+Alt+H for the menu of all guides. Download [beacon-0.1.0.nvda-addon](https://github.com/eyetechanalytics/Beacon/raw/main/nvda-addon/dist/beacon-0.1.0.nvda-addon) and open it while NVDA is running; the source is in [nvda-addon](nvda-addon/).

## License

Copyright (C) 2026 EyeTech Analytics LLC.

Beacon is free software, released under the GNU General Public License, version 2. See [LICENSE](LICENSE). It comes with no warranty.

Beacon 4.6 and earlier were first published here under the MIT License. From December 2026, Beacon and the Beacon NVDA add-on are licensed under GPL version 2.

## Contact

beacon@eyetechanalytics.com
