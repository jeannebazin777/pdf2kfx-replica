# PDF → KFX Print Replica (write on sideloaded PDFs with the Kindle Scribe stylus)

Convert any PDF into a **KFX Print Replica** that the Kindle Scribe renders
full‑page and lets you **write on with the stylus** — sideloaded over USB,
**no “Send to Kindle” and no Kindle Create** required. Works in batch.

The output is a genuine Print Replica (`yj_textbook` + `yj_pdf_support`), the
original PDF embedded as a shared resource, one page per section,
`cde_content_type = PDOC` (this is what enables the pen layer). Ink persists and
the zoom is correct — verified on a real Kindle Scribe.

> Not affiliated with Amazon. Uses the community **KFX Output** calibre plugin
> for the final KPF → KFX step.

---

## Requirements

- **calibre** (tested on 9.2.1) with the **KFX Output** plugin (by *jhowell*)
  installed — it performs the KPF → KFX conversion and must be present.
- macOS / Windows / Linux. Everything else runs on calibre’s bundled Python
  (podofo, Pillow, kfxlib), so there are no extra dependencies to install.

---

## Install & use

### Option A — calibre plugin (batch, adds a KFX format in your library)

1. calibre → **Preferences → Plugins → Load plugin from file** →
   `releases/PDF_to_Replica_KFX.zip`.
2. Restart calibre. Add the **PDF → KFX Replica** button to a toolbar if it
   isn’t already there (Preferences → Toolbars & menus → The main toolbar).
3. Select one or more **PDF** books → click the button (or `Ctrl+Shift+R`).
   A **KFX** format is added to each book, titled from its metadata.

> **Sideload the resulting `.kfx` yourself over USB** (drop it in the Scribe’s
> `documents/` folder). Do **not** use calibre’s *Send to device* — it sends the
> PDF format, not the KFX, and you’d be back to a read‑only PDF.

### Option B — standalone GUI (outside calibre, doesn’t touch your library)

Double‑click **`PDF2KFX.command`** (macOS), or run:

```bash
/Applications/calibre.app/Contents/MacOS/calibre-debug pdf2kfx_gui.py
```

Add PDFs → **Convert**. A `.kfx` is written next to each PDF (or a folder you
choose), with a progress bar. Sideload them over USB.

### Option C — command line

```bash
/Applications/calibre.app/Contents/MacOS/calibre-debug pdf2kfx.py -- input.pdf output.kfx --title "My Title"
```

(On Windows/Linux, `calibre-debug` lives next to the `calibre` binary.)

---

## How it works

`kpf_generator_replica.py::generate_kpf_from_pdf` builds a Kindle‑Create‑shaped
**KPF** that embeds the raw PDF (resource format `$565`) with one
`external_resource` per page, using the *replica* page geometry (two inline
section structs, container dimensions in centipoints, leaf at 100 %). Then
`calibre-debug -r "KFX Output" -- -d` converts it to a single‑file KFX; the `-d`
flag makes it a Personal Document (**PDOC**), which is what turns on the stylus
layer.

Two non‑obvious things that must be exactly right (both cost a lot of debugging):

- The KPF’s `kindle_title_metadata` must **not** contain
  `ASIN` / `asset_id` / `cde_content_type` / `content_id`. If it does, KFX Output
  treats the KPF as already‑final (`is_kpf_prepub = False`), **skips position‑map
  generation** (`$264/$265/$389/$419`), and the Scribe falls back to showing a
  plain read‑only PDF (PDF icon, no cover, no pen). Those fields — and PDOC — are
  added *after* prepub processing, by the conversion (`-d`).
- The page geometry must be the *replica* model, not the image/comic
  fixed‑layout one. The comic geometry renders zoomed and the ink doesn’t stick.

---

## Repository layout

```
kpf_generator_replica.py     the KPF generator (PDF resource, replica geometry)
pdf2kfx.py                   CLI: PDF -> KFX
pdf2kfx_gui.py               standalone Qt GUI (progress bar)
PDF2KFX.command              macOS double-click launcher for the GUI
calibre_plugin/              plugin source (build with build.sh)
releases/PDF_to_Replica_KFX.zip   prebuilt, installable calibre plugin
tools/                       dump/inspect utilities used while reverse-engineering
docs/mobileread_post.txt     forum announcement (BBCode)
```

Rebuild the plugin zip after editing `calibre_plugin/`:

```bash
./build.sh
```

---

## Credits & license

- KPF generation started from **HankunYu**’s pure‑Python KPF generator.
- The KPF → KFX step is **jhowell**’s calibre **KFX Output** plugin (a runtime
  dependency, not bundled).

This project (the PDF‑resource Print Replica generation and batch tooling) is
released under the MIT License — see `LICENSE`. Respect the licenses of the
upstream projects it builds on.
