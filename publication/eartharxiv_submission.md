# EarthArXiv submission: GSOD rain-loss preprint

Submit at https://eartharxiv.org/repository/submit/start/ (log in first). The requirements below follow EarthArXiv's Moderation Policy and Terms of Use, version 2.9 (13 October 2025), read on 10 December 2026 at https://eartharxiv.github.io/moderation.html.

## Fields
- **Title:** Rain days that GSOD and GHCN-Daily record as zero: prevalence, validation against independent gauges, and the role of BUFR-encoded SYNOP reports
- **Authors:** Marcos Elías Gómez Osorio. Affiliation: Investigador independiente, Barranquilla, Colombia. Email: marcoseliasgom@gmail.com (corresponding author). ORCID: https://orcid.org/0009-0004-7032-290X
- **Abstract** (plain text, paste as is):

> The Global Surface Summary of the Day (GSOD) holds open daily precipitation records for about 7,000 stations a year, and GHCN-Daily takes from it the values of stations that have no other source. This study tests every GSOD station with 300 or more daily records in 2019, 2023 and 2024 against the station's own hourly reports, counting the days on which the station reports rain at two or more clock hours (or moderate or heavy rain) and GSOD has no wet value on that day or the next. The share of tested stations that lose 30 % or more of those rain days rose from 3.2 % (167 of 5,233; 95 % interval 2.7–3.7) in 2019 to 5.3 % in 2023 and 6.4 % (333 of 5,201; 5.8–7.1) in 2024, and outside the US from 2.4 % to 6.2 %, while a control of US stations with hourly automatic gauges stayed at 1.4–1.7 %. Stations whose precipitation record disappears altogether, as at most Swedish stations after 2019, are not counted. Where an independent gauge or national record exists within 10 km, it confirms the loss at 36 of 47 checked stations and contradicts it at one; at the 36, GSOD holds a median of 24 % of the gauge's annual total. GHCN-Daily shows the same loss at 70–81 % of the affected stations for which it has values: it keeps as valid zeros the GSOD zeros derived from a single 24-hour group, and its US airport values come from the same hourly reports. The raw hourly records point to three mechanisms. SYNOP records that NOAA's Integrated Surface Database (ISD) decodes from BUFR carry 6 usable precipitation amounts per 100 records, against 59 for alphanumeric reports, so stations lose their rain when their alphanumeric SYNOP stops arriving; a change dated between April and September 2022, seen across countries at once, left most BUFR-derived amounts without an accumulation period; and some stations transmit zero or contradictory amounts. From 2019 to 2024 the affected stations outside the US rose from 91 to 234, and those whose lost days are mainly BUFR-derived records without a usable amount from 6 to 113. A per-station-year mask of 37,407 rows is released so that users can exclude affected years.

- **Keywords:** GSOD, GHCN-Daily, precipitation, false zeros, data quality, SYNOP, BUFR, TAC-to-BUFR migration, Integrated Surface Database, rain gauges, station data, quality control
- **Subject areas** (EarthArXiv subject list, checked on 10 December 2026):
  - Physical Sciences and Mathematics › Oceanography and Atmospheric Sciences and Meteorology › Meteorology
  - Physical Sciences and Mathematics › Oceanography and Atmospheric Sciences and Meteorology › Climate
  - Physical Sciences and Mathematics › Earth Sciences › Hydrology
  - Optional fourth: Physical Sciences and Mathematics › Environmental Sciences › Environmental Monitoring
- **Licence:** CC BY 4.0
- **File:** `paper/paper.pdf`, one PDF only (EarthArXiv does not take supplementary PDFs).
- **Link to external material:** `https://doi.org/10.5281/zenodo.25078665` (the Zenodo deposit with data and code; GitHub: https://github.com/marcosgo-research/gsod-missing-rain-days)
- **Competing interests:** none. **Funding:** none (if the form asks).
- **Peer review status:** non-peer-reviewed preprint, not submitted to a journal. Every page of the PDF carries the header "Non-peer-reviewed preprint submitted to EarthArXiv" (option 2 of the policy), so tick the box that confirms the statement or cover sheet.

## Checklist (in this order)

> Status 2026-12-10: steps 0–3 done. Zenodo was published through the GitHub integration (concept DOI `10.5281/zenodo.25078665`, all versions); the ORCID URL and the DOI are in `paper/paper.tex` and the recompiled `paper/paper.pdf`. Step 4 done on 2026-12-11 (submission #16625). Next: step 5, after moderation.

0. [x] **ORCID (needed before submitting).** The policy requires the full URL of the submitter's ORCID record on a cover sheet or at the top of the first page; the ORCID record must list education and current or recent work affiliations, and its email must match the email of the EarthArXiv account. Create or complete the ORCID record, then give the iD to the agent: it adds the URL under the author block of `paper/paper.tex`, adds the iD to `creators.json` and the Zenodo creators, recompiles the paper and rebuilds the zip.
1. [x] **Zenodo: create the draft.** New upload, attach `gsod_rain_loss_v1.zip`, upload `creators.json` as creators (or type them as in `zenodo_metadata.md`), fill the remaining fields from `zenodo_metadata.md`, and click **Get a DOI now!** to reserve the DOI. Save the draft; do not publish yet.
2. [x] **Put the Zenodo DOI in the paper.** Replace `10.5281/zenodo.XXXXXXX` in `paper/paper.tex` (Data and code availability) and in the zip's `README.md`, recompile, and rebuild the zip. The agent can do this with the DOI. Replace the file in the Zenodo draft if the zip changed.
3. [x] **Publish on Zenodo.** Check the record page: title, creator `Gómez Osorio, Marcos Elías`, licences CC BY 4.0 and MIT, version v1.
4. [x] **Submit to EarthArXiv** (submitted 2026-12-11, EarthArXiv submission #16625, status: under consideration; author affiliation in the form: "Student, Investigador independiente") with the fields above and the recompiled `paper.pdf`. Before sending, confirm the basic requirements: Earth science scope, English, title, abstract, author names and affiliations in the PDF, every author in the metadata, at least one keyword, a correspondence email, the ORCID URL on the first page, and the non-peer-reviewed statement.
5. [ ] **After moderation** (EarthArXiv usually moderates within one week) EarthArXiv assigns a DOI of the form `10.31223/X5....`. Add it on Zenodo as *Is supplement to* (Edit, Related works; editing metadata does not need a new version). Optionally update the EarthArXiv placeholder in the zip README in a later version.
6. [ ] Keep a copy of the published record URLs next to this file.

## Not included / intentionally left out
- Raw downloads (`data/raw/rain/`, about 3 GB plus the 1.5 GB ECA&D archive): third-party data, downloadable again with the scripts.
- `data/processed/rain/step2/{gsod,ghcn}_<year>.pkl` (about 750 MB): parsed caches of the raw NOAA archives, rebuilt by `run_step2_scan.py`.
- Everything from the unrelated Hugging Face Hub study in the same repository.
