# Zenodo metadata: gsod_rain_loss_v1

Fill these fields in the Zenodo upload form (https://zenodo.org/uploads/new). Values are ready to paste.

## Files
- `gsod_rain_loss_v1.zip` (24.9 MB; paper PDF and LaTeX, code, results, mask, intermediate scan files, README)
- Optional, for preview on the record page: `paper.pdf` (from `paper/paper.pdf`)

## Basic information
- **Digital Object Identifier:** choose "No" (let Zenodo assign one) and click **Get a DOI now!** to reserve it before publishing (see the checklist in `eartharxiv_submission.md`).
- **Resource type:** Dataset
- **Title:** Rain days that GSOD and GHCN-Daily record as zero: prevalence, validation against independent gauges, and the role of BUFR-encoded SYNOP reports (data, code and paper)
- **Publication date:** the day you publish (YYYY-MM-DD)
- **Creators:** upload `creators.json`, or enter by hand: Type *Person*; Family name `Gómez Osorio`; Given names `Marcos Elías`; Affiliation `Investigador independiente`. No role. Add the ORCID iD here once you have it (step 0 of the checklist).
- **Description** (paste as plain text; the editor accepts it as is):

> Data, code and LaTeX sources for the preprint "Rain days that GSOD and GHCN-Daily record as zero: prevalence, validation against independent gauges, and the role of BUFR-encoded SYNOP reports". The deposit contains the analysis code (Python standard library), every result table and figure the paper cites, the intermediate scan files from which the tables, figures and mask are rebuilt in about one minute without downloading anything (the Ogimet comparison and the automation check need downloads), and a per-station-year mask (results/rain/mask/station_year_mask.csv, 37,407 rows) that flags GSOD station-years whose rain days are recorded as zero or missing. README.md gives the exact commands and data sources. Raw NOAA and national-service downloads are not redistributed. Values derived from ECA&D series are for non-commercial research and education only, as the ECA&D data policy requires; we acknowledge the data providers in the ECA&D project (Klein Tank et al., 2002, https://doi.org/10.1002/joc.773).
>
> Abstract of the paper:
>
> The Global Surface Summary of the Day (GSOD) holds open daily precipitation records for about 7,000 stations a year, and GHCN-Daily takes from it the values of stations that have no other source. This study tests every GSOD station with 300 or more daily records in 2019, 2023 and 2024 against the station's own hourly reports, counting the days on which the station reports rain at two or more clock hours (or moderate or heavy rain) and GSOD has no wet value on that day or the next. The share of tested stations that lose 30 % or more of those rain days rose from 3.2 % (167 of 5,233; 95 % interval 2.7–3.7) in 2019 to 5.3 % in 2023 and 6.4 % (333 of 5,201; 5.8–7.1) in 2024, and outside the US from 2.4 % to 6.2 %, while a control of US stations with hourly automatic gauges stayed at 1.4–1.7 %. Stations whose precipitation record disappears altogether, as at most Swedish stations after 2019, are not counted. Where an independent gauge or national record exists within 10 km, it confirms the loss at 36 of 47 checked stations and contradicts it at one; at the 36, GSOD holds a median of 24 % of the gauge's annual total. GHCN-Daily shows the same loss at 70–81 % of the affected stations for which it has values: it keeps as valid zeros the GSOD zeros derived from a single 24-hour group, and its US airport values come from the same hourly reports. The raw hourly records point to three mechanisms. SYNOP records that NOAA's Integrated Surface Database (ISD) decodes from BUFR carry 6 usable precipitation amounts per 100 records, against 59 for alphanumeric reports, so stations lose their rain when their alphanumeric SYNOP stops arriving; a change dated between April and September 2022, seen across countries at once, left most BUFR-derived amounts without an accumulation period; and some stations transmit zero or contradictory amounts. From 2019 to 2024 the affected stations outside the US rose from 91 to 234, and those whose lost days are mainly BUFR-derived records without a usable amount from 6 to 113. A per-station-year mask of 37,407 rows is released so that users can exclude affected years.

- **Licences:** Creative Commons Attribution 4.0 International (`cc-by-4.0`) for the data, results, figures and text; add **MIT** (`mit`) as a second licence for the code (`src/`, all `.py` files). Both texts are in the zip (`LICENSE-DATA`, `LICENSE-CODE`).
- **Copyright:** © 2026 Marcos Elías Gómez Osorio

## Recommended information
- **Keywords:** GSOD; GHCN-Daily; precipitation; false zeros; data quality; SYNOP; BUFR; TAC-to-BUFR migration; Integrated Surface Database; rain gauges; station data; quality control
- **Languages:** English
- **Dates:** Collected, 2026-12-08/2026-12-10 (downloads of GSOD, GHCN-Daily, ISD, ECA&D, ECCC, DMC, SMN/CONAGUA, IDEAM, Ogimet)
- **Version:** v1
- **Publisher:** Zenodo

## Related works (Related identifiers)
| Relation | Identifier | Scheme | Resource type |
|---|---|---|---|
| Is supplement to | `10.31223/X5XXXX` (EarthArXiv DOI; add it after the preprint is posted) | DOI | Publication / Preprint |
| Is derived from | `https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ncdc:C00516` (GSOD) | URL | Dataset |
| Is derived from | `10.7289/V5D21VHZ` (GHCN-Daily, Version 3) | DOI | Dataset |
| Is derived from | `https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database` (ISD) | URL | Dataset |
| Is derived from | `https://www.ecad.eu` (ECA&D) | URL | Dataset |

Checked at the source pages on 10 December 2026:
- GSOD has no DOI. The NCEI landing page above (record `gov.noaa.ncdc:C00516`, "Global Surface Summary of the Day - GSOD") is the dataset's own page.
- `10.7289/V5D21VHZ` resolves to NCEI record `gov.noaa.ncdc:C00861`, "Global Historical Climatology Network - Daily (GHCN-Daily), Version 3" (Menne et al., 2012, NOAA National Climatic Data Center). NCEI asks that publications cite this dataset and Menne et al. (2012, https://doi.org/10.1175/JTECH-D-11-00103.1); the paper cites both.
- ISD has no DOI. Its older NCEI metadata record (`gov.noaa.ncdc:C00532`) is marked "Version Superseded" without a successor, so the NCEI product page is used.
- ECA&D has no dataset DOI; its data policy asks for the acknowledgement and the Klein Tank et al. (2002) citation, which the paper, the README and the description above carry.

## Software (optional section)
- **Programming language:** Python
- **Development status:** Inactive (frozen with the paper)

## Placeholders still to fill
- In the zip, `README.md` and `paper/paper.tex` carry `10.5281/zenodo.XXXXXXX` (this deposit), and `README.md` carries `10.31223/XXXXXXX` (EarthArXiv). Replace the Zenodo one with the reserved DOI before publishing (checklist step 2), or leave it: the Zenodo record page shows the DOI anyway.
