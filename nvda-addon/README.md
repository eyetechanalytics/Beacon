# Beacon keyboard shortcut guides for NVDA

An NVDA add-on with the same guides as Beacon for Windows: more than 100 keyboard shortcut references for Windows, Microsoft Office, browsers, web apps, media players and assistive technology, shown in a document you read with NVDA's normal reading commands.

**Version:** 0.1.0 (first public test version)
**Requires:** NVDA 2024.1 or later. Tested with NVDA 2026.3.1.
**Languages:** English and Spanish. The add-on follows NVDA's language.
**Download:** [beacon-0.1.0.nvda-addon](https://github.com/eyetechanalytics/Beacon/raw/nvda-addon-v0.1.0/nvda-addon/dist/beacon-0.1.0.nvda-addon)

## Commands

- **NVDA+Alt+B:** show the shortcuts for the application that has focus. In Word, Excel, Outlook, PowerPoint, LibreOffice and web browsers, the guide ends with the NVDA commands that are useful there.
- **NVDA+Alt+H:** open a menu of every guide.

The same menu is in the NVDA menu under Tools, Beacon shortcut guides. Both commands can be changed in NVDA's Input Gestures dialog, in the Beacon category.

## Reading a guide

A guide opens as a browse-mode document. Press H to move between sections, the arrow keys to read one shortcut per line, NVDA+Control+F to search, and Escape to close.

## Install

Download the `.nvda-addon` file from the link above and open it while NVDA is running, then confirm the installation and restart NVDA.

## Source layout

- `addon/` is the add-on itself. `addon/globalPlugins/beacon/data/*.json` and `detect.py` are generated files.
- `tools/build_nvda_addon.py` generates them from Beacon's own guide text, menus and app-detection rules, so the add-on and Beacon for Windows stay in step. It reads the Beacon 4.7 source and translation files, which will be added to this repository when Beacon 4.7 is released.

## Spanish

The Spanish guides have not yet been reviewed by a native speaker. Letter shortcuts for Word, Excel and PowerPoint were checked in the Spanish version of Microsoft 365; other guides show the keys of the English version and say so in their title line. Corrections are welcome at beacon@eyetechanalytics.com.

## License

Copyright (C) 2026 EyeTech Analytics LLC. Released under the GNU General Public License, version 2. See `addon/COPYING.txt`.
