# MigraLytics website

Static one-page site for the MigraLytics app: features, privacy, price, and a section showing how to analyse the app's CSV export in Python and R.

No build tools, no third-party requests: fonts (Atkinson Hyperlegible Next and Mono, SIL OFL) are served from `assets/fonts/`. Host the folder as-is (GitHub Pages works).

## Layout

| Path | What |
|------|------|
| `index.html` | The built English page. Don't edit by hand. |
| `src/index.template.html` | The page source with `{{PLACEHOLDERS}}`. |
| `de.html`, `src/index.de.template.html` | German version. Same structure as the English template; change both together. |
| `impressum.html`, `src/impressum.template.html` | Legal notice. Name, address and email are set at the top of `tools/build.py`. |
| `examples/analysis.py`, `examples/analysis.R` | The example scripts shown on the page. |
| `sample/` | Invented one-year export in the app's real CSV format, plus a zip for download. |
| `tools/make_sample_data.py` | Generates `sample/*.csv`. |
| `tools/build.py` | Runs both example scripts on the sample, puts their code and real output into the page, encodes the year calendar and zips the sample. |

## Build

Needs Python 3 with pandas, and R with readr, dplyr, lubridate and tidyr.

```bash
python3 tools/make_sample_data.py   # only if the sample should change
python3 tools/build.py
```

If the app's export columns change (`src/utils/csv.ts` and `src/services/storage.ts` in the app repo), update the header lists in `tools/make_sample_data.py` and rebuild.
