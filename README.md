# Rain days that GSOD and GHCN-Daily record as zero: data, code and paper (v1)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25078665.svg)](https://doi.org/10.5281/zenodo.25078665)

[Paper (PDF)](paper/paper.pdf) · Submission and Zenodo notes: [`publication/`](publication/)

**Autor:** Marcos Elías Gómez Osorio (investigador independiente, Barranquilla, Colombia; Ingeniería de Sistemas)

Companion repository of the preprint *Rain days that GSOD and GHCN-Daily record as zero: prevalence, validation
against independent gauges, and the role of BUFR-encoded SYNOP reports* (December 2026).
Preprint DOI (EarthArXiv): `10.31223/XXXXXXX` · Zenodo: [`10.5281/zenodo.25078665`](https://doi.org/10.5281/zenodo.25078665). EarthArXiv DOI pending.

It holds the paper (PDF and LaTeX sources), the analysis code, every result table and figure the paper
cites, the per-station-year mask of affected GSOD records (37,407 rows), and the intermediate scan files
from which the tables, figures and mask are rebuilt in about one minute without downloading anything
(the Ogimet comparison and the automation check need downloads, see below).

## Contents

| Path | What it is |
|---|---|
| `paper/paper.pdf`, `paper/paper.tex`, `paper/refs.bib`, `paper/figs/` | The paper, its sources and figures (`station_examples.py` draws Figure 1) |
| `src/rain/` | All analysis code (Python standard library; matplotlib for figures) |
| `results/rain/step1/` | Step 1: 2023 sample against hourly reports, 2016–2024 extension, US control, IDEAM check |
| `results/rain/step2/` | Step 2: independent-gauge validation and the all-station scan of 2019, 2023, 2024; figures |
| `results/rain/step3/` | Step 3: field census of the raw hourly records, causes of the lost days, Ogimet comparison; figure |
| `results/rain/mask/station_year_mask.csv` | **The mask**: one row per GSOD station-year, with flag, severity and cause class |
| `data/processed/rain/days/` | Per-day GSOD / GHCN-Daily / hourly-report comparison for the step-1 stations (station_year.csv) |
| `data/processed/rain/step2/` | `scan_<year>.jsonl` (all-station scan), `gauge_pairs.jsonl` (gauge comparisons), run logs |
| `data/processed/rain/step3/` | `stations.jsonl`, `scan_<year>.jsonl` (raw-record field census), scan lists, run logs |
| `docs/plan_lluvia_gsod.md` | The study plan and continue rules (Spanish), referenced by the step READMEs |
| `requirements.txt` | Python environment |

Each `results/rain/<step>/README.md` explains the method, every column, and the full commands of that step.
Paper tables and figures name their source file and key in the caption.

## Rebuild the tables, figures and mask (no download, about 1 minute)

Requires Python ≥ 3.10 and, for figures only, matplotlib (tested with Python 3.13.3, matplotlib 3.11.0).
From the repository root:

```bash
cd src/rain
python summarize.py          # step 1 -> results/rain/step1/{station_year,station_onset,confirmed_stations}.csv, summary.json
python summarize_step2.py    # step 2 -> results/rain/step2/{scan_station_year,prevalence,gauge_pairs,gauge_validation,...}.csv, summary.json
python summarize_step3.py    # step 3 -> results/rain/step3/*.csv (except ogimet_*, automation_at_onset), summary.json
python build_mask.py         # mask   -> results/rain/mask/station_year_mask.csv, summary.json
cd ../..
python results/rain/step2/figures/make_figures.py   # prevalence_by_year, map_affected_2023, chile_gsod_vs_dmc_totals
python results/rain/step3/figures/make_figures.py   # onset_examples
python paper/figs/station_examples.py               # Figure 1 (paper/figs/station_examples.*)
cp results/rain/step2/figures/*.pdf results/rain/step3/figures/*.pdf paper/figs/
cd paper && tectonic paper.tex                      # or: pdflatex paper; bibtex paper; pdflatex paper; pdflatex paper
```

Run in this order: each summarizer reads the outputs of the one before. On the deposited files this
reproduces byte for byte every CSV and JSON these commands write, and the figures pixel for pixel (only
the embedded timestamps of the PDF and SVG files and the internal element ids of the SVG files change).
The other files in `results/rain/` (the step-1 GSOD summary, sample and extension lists, the IDEAM check,
`station_year_counts.jsonl`, the Ogimet and automation tables) come from the download steps below.

Which paper element comes from where:

| Paper element | File (key) | Built by |
|---|---|---|
| Figure 1 (station examples) | `paper/figs/station_examples.pdf` | `paper/figs/station_examples.py` |
| Prevalence by year, US control (text, prevalence figure) | `results/rain/step2/prevalence.csv`, `summary.json` | `summarize_step2.py`, `step2/figures/make_figures.py` |
| Map of affected stations 2023 | `results/rain/step2/figures/map_affected_2023.pdf` | `step2/figures/make_figures.py` |
| Gauge validation (36 of 47 confirmed), Chile figure | `results/rain/step2/gauge_validation.csv`, `gauge_pairs.csv` | `summarize_step2.py` (via `summarize_gauges.py`) |
| GHCN-Daily inheritance (70–81 %) | `results/rain/step2/summary.json`, `downstream_within_station.csv` | `summarize_step2.py` |
| BUFR vs alphanumeric amounts, 2022 change, causes table | `results/rain/step3/summary.json` (`main_cause_of_affected_non_us`), `bufr_decoding_by_month.csv`, `cause_by_year.csv` | `summarize_step3.py` |
| Onset examples figure | `results/rain/step3/figures/onset_examples.pdf` | `step3/figures/make_figures.py` |
| Ogimet comparison | `results/rain/step3/ogimet_summary.csv`, `ogimet_days.csv` | `ogimet.py` (needs downloads, see below) |
| Automation at onset | `results/rain/step3/automation_at_onset.csv` | `automation.py` (needs downloads, see below) |
| Mask (37,407 rows) | `results/rain/mask/station_year_mask.csv`, `summary.json` | `build_mask.py` |

## Rebuild from the raw sources (downloads, about 20–40 minutes per scanned year)

The intermediate files above were produced by the scanners from public downloads, cached under
`data/raw/rain/` (not redistributed here; about 3 GB plus the 1.5 GB ECA&D archive). Full commands, from `src/rain/`:

```bash
# GSOD 2023 archive (download 2023.tar.gz from the GSOD archive URL below first)
python gsod_scan_2023.py 2023.tar.gz ../../results/rain/step1/gsod_2023_station_summary.csv
python sample.py; python run_step1.py sample 2023; python summarize.py
python run_step1.py extend 2016-2024 ../../results/rain/step1/extend_list.csv; python summarize.py
python ideam.py 2023
# place ECA_nonblend_rr.zip at data/raw/rain/ecad/ first (manual download, 1.5 GB)
python run_step2_scan.py 2023 2019 2024; python validate_gauges.py; python summarize_step2.py
python run_step3.py stations 2016-2024; python make_scan_lists.py
python run_step3.py scan 2023 2024 2022 2021 2020 2019 --list ../../data/processed/rain/step3/scan_list.csv
python run_step3.py scan 2023 2024 --list ../../data/processed/rain/step3/scan_list_norecord.csv
python summarize_step3.py; python ogimet.py; python automation.py; python build_mask.py
```

`run_step2_scan.py` also writes parsed caches `data/processed/rain/step2/{gsod,ghcn}_<year>.pkl`
(about 750 MB); they are not included because they are pure re-encodings of the raw NOAA archives and are
rebuilt automatically. Because NOAA revises its archives, a rerun on later copies may give slightly
different counts.

## Data sources (all public, no key)

| Source | Address | Downloaded |
|---|---|---|
| NOAA NCEI GSOD, yearly archives and per-station files | `https://www.ncei.noaa.gov/data/global-summary-of-the-day/archive/<year>.tar.gz`, `.../access/<year>/<station>.csv` | 8–9 Dec 2026 |
| NOAA NCEI GHCN-Daily, by year and by station | `https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/<year>.csv.gz`, `.../by_station/<id>.csv.gz` | 9 Dec 2026 |
| NOAA Integrated Surface Database (global-hourly CSV) | `https://noaa-global-hourly-pds.s3.amazonaws.com/<year>/<station>.csv` | 9 Dec 2026 |
| NOAA ISD raw (compact format) | `https://noaa-isd-pds.s3.amazonaws.com/data/<year>/<usaf>-<wban>-<year>.gz` | 10 Dec 2026 |
| ECA&D non-blended daily precipitation | `https://knmi-ecad-assets-prd.s3.amazonaws.com/download/ECA_nonblend_rr.zip` | 9 Dec 2026 |
| ECCC daily climate data (Canada) | `https://api.weather.gc.ca/collections/climate-daily` | 9 Dec 2026 |
| DMC Chile, annual daily-rainfall tables | `https://climatologia.meteochile.gob.cl/application/anual/aguaCaidaAnual/<code>/<year>` | 9 Dec 2026 |
| SMN/CONAGUA daily climatological data (Mexico) | `https://smn.conagua.gob.mx/tools/RESOURCES/Normales_Climatologicas/Diarios/<state>/dia<id>.txt` | 9 Dec 2026 |
| IDEAM telemetry (Colombia, via datos.gov.co) | `https://www.datos.gov.co/resource/s54a-sgyg.json` | 9 Dec 2026 |
| Ogimet SYNOP archive | `https://www.ogimet.com/cgi-bin/getsynop?block=<wmo>&begin=...&end=...` (one request every 40 s) | 10 Dec 2026 |

Third-party data keep their providers' terms. The deposit holds no raw download. It holds counts, flags
and annual totals derived from the sources above, per-day GSOD and GHCN-Daily values for the 908 step-1
station-years (`data/processed/rain/days/`), and per-day Ogimet SYNOP amounts for 16 station-months
(`results/rain/step3/ogimet_days.csv`). ECA&D data are for non-commercial research and education only
(ECA&D data policy), and the ECA&D-derived annual totals in the gauge comparison stay under that condition.
We acknowledge the data providers in the ECA&D project (Klein Tank et al., 2002,
https://doi.org/10.1002/joc.773); data and metadata are available at https://www.ecad.eu.
The GHCN-Daily dataset is cited as Menne et al. (2012), https://doi.org/10.7289/V5D21VHZ.

## Environment

Python 3.13.3 on Windows 11; standard library only for all analysis code; matplotlib 3.11.0 for figures;
tectonic (or any TeX Live with natbib, tabularx, xurl, fancyhdr) for the paper. See `requirements.txt`.

## Licence

- Code (`src/`, `*.py` anywhere): MIT, see `LICENSE-CODE`.
- Data, results, mask, figures and text (everything else): CC BY 4.0, see `LICENSE-DATA`.

## Citation

Gómez Osorio, Marcos Elías (2026). *Rain days that GSOD and GHCN-Daily record as zero: prevalence,
validation against independent gauges, and the role of BUFR-encoded SYNOP reports (data, code and paper)*
(version v1) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25078665
